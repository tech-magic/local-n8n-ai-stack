---
name: tdd-build-and-verify
description: Enforce a strict Test-Driven Development (TDD) compile, lint, and pytest verification loop that iterates until the generated CrewAI YAML, custom OpenAI client, multi-backend memory, HITL gates, and validation retries build and pass 100% of tests.
---

# TDD Build & Verify Skill

## Objective
Guarantee that every generated CrewAI project compiles cleanly, passes static checks, and passes a comprehensive `pytest` suite covering all behavioral requirements before finishing.

## Mandatory TDD Execution Loop
Follow these phases strictly in order:

### Phase 1: Write Tests First (RED)
Create `generated_crew/tests/` BEFORE writing implementation files:
1. `tests/test_yaml_and_llm_config.py`:
   - Asserts `config/agents.yaml`, `config/tasks.yaml`, and `config/flow_config.yaml` exist, load cleanly, and map every agent/task in `workflow_ir.json`.
   - Asserts every created `crewai.LLM` instance has `custom_openai=True`, non-empty `base_url` matching `OPENAI_API_BASE`, and never defaults to unconfigured vendor endpoints.
2. `tests/test_memory_backends.py`:
   - Parametrized across `MEMORY_BACKENDS` in `["postgres", "mongo", "redis", "all"]`.
   - Verifies single-backend isolation (`postgres` only writes to Postgres, etc.) and `all` mode fan-out writes + deduplicated recall across all three stores using injected test doubles.
3. `tests/test_hitl_checkpoints.py`:
   - Verifies that when `workflow_ir.json` contains HITL checkpoints, the Flow pauses at the checkpoint, handles `approve`, `edit` (state mutation), and `reject` (routes to rejection/abort branch).
   - Verifies that when `workflow_ir.json` has NO HITL checkpoints, the Flow runs end-to-end without blocking.
4. `tests/test_validation_retry.py`:
   - Simulates an LLM returning invalid JSON / failing Pydantic validation on attempts 1 and 2, then returning valid output on attempt 3.
   - Asserts `validation_feedback` containing the exact Pydantic error message is injected into attempts 2 and 3, and succeeds on attempt 3.
   - Asserts `MaxRetriesExceededError` is raised when all attempts fail.
5. `tests/test_flow_e2e.py`:
   - Runs the compiled CrewAI `Flow.kickoff()` end-to-end against a mocked OpenAI-compatible HTTP endpoint, verifying final state output.

Run `pytest` now to confirm the tests fail (Red phase).

### Phase 2: Implement YAML & Minimal Python Modules (GREEN)
Write `config/*.yaml` and `src/n8n_crew/*.py` one file at a time (respecting output token limits).

### Phase 3: Compile, Lint & Iterate Until Green
Run the verification pipeline:
```bash
cd generated_crew
python3 -m py_compile src/n8n_crew/*.py tests/*.py
pytest -v --tb=short
```
- **If any test or compile check fails**:
  1. Read the exact traceback.
  2. Fix the root cause in YAML or Python source (never delete or weaken assertions to force a pass).
  3. Re-run `python3 -m py_compile` and `pytest -v --tb=short`.
  4. Repeat this loop until exit code is `0` with zero failures and zero errors.
