---
name: crewai-yaml-flow-architect
description: Generate declarative CrewAI YAML configurations (agents.yaml, tasks.yaml, flow_config.yaml) and minimal Python CrewAI Flow orchestration code where all agents strictly use custom OpenAI-compatible LLM endpoints. Use after n8n-workflow-parser produces workflow_ir.json.
---

# CrewAI YAML & Flow Architect Skill

## Objective
Transform `build/workflow_ir.json` into a clean, minimal, declarative CrewAI project with strict YAML separation and custom OpenAI-compatible LLM wiring.

## Target Generated Layout
```text
generated_crew/
├── pyproject.toml
├── .env.example
├── config/
│   ├── agents.yaml          # Agent roles, goals, backstories, llm_profile, max_retry_limit
│   ├── tasks.yaml           # Task descriptions, expected_output, agent, context, output_schema
│   └── flow_config.yaml     # Custom OpenAI endpoints, memory mode, HITL gates, retry policy
└── src/
    └── n8n_crew/
        ├── __init__.py
        ├── llm_factory.py   # Builds crewai.LLM with custom_openai=True & base_url
        ├── schemas.py       # Pydantic v2 models for structured outputs & FlowState
        ├── memory_store.py  # Multi-backend memory (postgres / mongo / redis / all)
        ├── hitl.py          # Human-in-the-loop pause/approve/resume controller
        ├── tools.py         # Minimal CrewAI @tool wrappers mapped from n8n tools
        ├── crew.py          # @CrewBase loader binding agents.yaml + tasks.yaml
        └── flow.py          # CrewAI Flow (@start, @listen, @router) with validation retries
```

## Rules for YAML & Minimal Python Code
1. **Custom OpenAI Endpoint Enforcement (`llm_factory.py` & `flow_config.yaml`)**:
   - Every agent in `agents.yaml` references an `llm_profile` (e.g., `default`) defined in `flow_config.yaml`.
   - `llm_factory.py` MUST instantiate `crewai.LLM`:
     ```python
     from crewai import LLM
     import os

     def build_custom_openai_llm(profile: dict) -> LLM:
         return LLM(
             model=os.getenv(profile["model_env"], profile["default_model"]),
             base_url=os.getenv(profile["base_url_env"], profile["default_base_url"]),
             api_key=os.getenv(profile["api_key_env"], "sk-local-placeholder"),
             custom_openai=True,
             temperature=profile.get("temperature", 0.2),
             max_tokens=profile.get("max_tokens", 4096),
         )
     ```
   - Never instantiate `ChatOpenAI` directly or omit `custom_openai=True` + `base_url`.
2. **Keep Python Glue Minimal**:
   - All prompt templates, agent personas, backstories, and task instructions live in `config/agents.yaml` and `config/tasks.yaml`.
   - `crew.py` uses `@CrewBase`, `@agent`, `@task`, and `@crew` decorators loading those YAML files directly.
   - `flow.py` manages typed `FlowState(BaseModel)`, invokes crews per stage, routes conditional branches via `@router`, enforces HITL gates, and runs validation-retry loops.
3. **Reference Templates**:
   - Consult `.agents/skills/crewai-yaml-flow-architect/references/yaml_templates.md` for exact YAML schemas before writing files.
