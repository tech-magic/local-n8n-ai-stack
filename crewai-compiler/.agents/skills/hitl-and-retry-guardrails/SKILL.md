---
name: hitl-and-retry-guardrails
description: Implement Human-in-the-Loop (HITL) approval gates when detected in n8n workflows and wrap CrewAI Flow execution steps with Pydantic validation-driven retry loops.
---

# HITL & Validation-Retry Guardrails Skill

## Objective
Ensure generated CrewAI Flows faithfully reproduce n8n Human-in-the-Loop pauses and automatically recover from malformed LLM outputs or tool failures using validation-driven retries.

## Part A: Human-in-the-Loop (`src/n8n_crew/hitl.py`)
1. **Conditional Activation**:
   - Inspect `workflow_ir.json["hitl_checkpoints"]`.
   - If empty, omit HITL gating from the Flow graph (keep the Flow non-blocking).
   - If non-empty, insert a `@router` + `@listen` HITL checkpoint node at the exact edge position where the n8n `Wait` / `Form` / `sendAndWait` node appeared.
2. **Execution Modes (`HITL_MODE`)**:
   - `cli` (default interactive): Prompts the operator via `input()` with the serialized state payload, allowing `approve`, `reject`, or `edit:<json_patch>`.
   - `webhook`: Persists checkpoint state to the active `MultiBackendMemoryStore` under `/hitl/{flow_id}/{checkpoint_id}` with status `PENDING_APPROVAL` and raises `HumanApprovalRequired(flow_id, checkpoint_id)` so an external API can resume the Flow via `flow.resume_checkpoint(...)`.
   - `callback`: Accepts an injected `approval_handler: Callable[[HitlRequest], HitlDecision]` for deterministic automated testing.
3. **CrewAI Task Integration**:
   - Set `human_input=True` on tasks mapped directly to interactive HITL review steps when running in `cli` mode.

## Part B: Validation-Driven Retry on Error (`src/n8n_crew/flow.py` & `schemas.py`)
1. **Pydantic Output Enforcement**:
   - Every task output is parsed into a strict Pydantic v2 `BaseModel` (`output_pydantic=...`) plus custom `@field_validator` / `@model_validator` invariants.
2. **Error-Feedback Retry Loop**:
   - Wrap each Flow stage execution in `run_with_validation_retry(step_fn, validator_fn, max_attempts, backoff_seconds)`:
     ```python
     def run_with_validation_retry(step_fn, validator_fn, max_attempts=3, backoff_seconds=1.0):
         feedback = ""
         last_err = None
         for attempt in range(1, max_attempts + 1):
             try:
                 raw_result = step_fn(validation_feedback=feedback)
                 return validator_fn(raw_result)
             except (ValidationError, ValueError, RuntimeError) as exc:
                 last_err = exc
                 feedback = f"Attempt {attempt}/{max_attempts} failed validation: {exc}. Fix all schema/constraint errors."
                 if attempt < max_attempts:
                     time.sleep(backoff_seconds * (2 ** (attempt - 1)))
         raise MaxRetriesExceededError(f"Failed after {max_attempts} attempts: {last_err}") from last_err
     ```
