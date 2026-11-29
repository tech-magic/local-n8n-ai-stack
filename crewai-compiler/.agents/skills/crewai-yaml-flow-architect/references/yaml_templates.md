# Reference YAML Schemas for Generated CrewAI Flow

## `config/flow_config.yaml`
```yaml
llm_profiles:
  default:
    model_env: OPENAI_MODEL_NAME
    default_model: openai/gpt-4o-mini
    base_url_env: OPENAI_API_BASE
    default_base_url: http://localhost:4000/v1
    api_key_env: OPENAI_API_KEY
    temperature: 0.2
    max_tokens: 4096

memory:
  # Overridden at runtime by MEMORY_BACKENDS env var: postgres | mongo | redis | all
  mode: postgres
  embedding:
    model_env: EMBEDDING_MODEL_NAME
    default_model: text-embedding-3-small
    base_url_env: OPENAI_API_BASE
    default_base_url: http://localhost:4000/v1
    api_key_env: OPENAI_API_KEY
  postgres:
    dsn_env: POSTGRES_DSN
    table_name: crewai_agent_memory
  mongo:
    uri_env: MONGO_URI
    db_name: crewai_memory
    collection_name: agent_memories
  redis:
    url_env: REDIS_URL
    prefix: "crewai:mem:"
    ttl_seconds: 86400

retry_policy:
  max_attempts: 3
  backoff_seconds: 1.0
  backoff_multiplier: 2.0

hitl:
  enabled: true
  mode_env: HITL_MODE # cli | webhook | callback
  default_mode: cli
```

## `config/agents.yaml`
```yaml
research_agent:
  role: >
    Workflow Specialist
  goal: >
    Execute the assigned n8n stage accurately and return valid structured JSON.
  backstory: >
    Converted from n8n AI Agent node. Strictly adheres to output schemas and tool contracts.
  llm_profile: default
  max_retry_limit: 3
  allow_delegation: false
  verbose: true
```

## `config/tasks.yaml`
```yaml
execute_stage_task:
  description: >
    Process input payload: {input_payload}
    Previous validation feedback (if retrying): {validation_feedback}
  expected_output: >
    A valid JSON object conforming strictly to StageOutputSchema.
  agent: research_agent
  output_schema: StageOutputSchema
```
