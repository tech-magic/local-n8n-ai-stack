---
name: memory-backend-composer
description: Configure and generate pluggable agentic memory backends supporting PostgreSQL (pgvector), MongoDB, Redis, or all simultaneously based on user selection, runtime environment variables, and n8n memory nodes.
---

# Memory Backend Composer Skill

## Objective
Generate `src/n8n_crew/memory_store.py` so CrewAI agents and flows can persist, search, and retrieve short-term, long-term, and entity memories across **PostgreSQL**, **MongoDB**, **Redis**, or **all** backends simultaneously without changing agent/flow code.

## Selection & Fan-Out Logic
1. **Resolve Active Backends**:
   - Read `MEMORY_BACKENDS` from environment (`postgres`, `mongo`, `redis`, `all`, or comma-separated `postgres,redis`), falling back to `config/flow_config.yaml` (`memory.mode`), which defaults to the backends detected in `workflow_ir.json`.
   - When `all` is selected, instantiate all three drivers (`PostgresMemoryDriver`, `MongoMemoryDriver`, `RedisMemoryDriver`) inside a `CompositeMemoryStore`.
2. **Write & Read Semantics**:
   - **`save(scope: str, key: str, content: str, metadata: dict)`**:
     - Computes embedding vector via the custom OpenAI-compatible `/v1/embeddings` endpoint (`OPENAI_API_BASE`).
     - Writes to every active backend (`all` fans out to Postgres + Mongo + Redis; single mode writes only to the chosen store).
   - **`recall(scope: str, query: str, limit: int = 5) -> list[dict]`**:
     - Single backend: queries that backend directly.
     - `all` mode: queries Redis first (fast short-term cache), then merges & deduplicates semantic matches from PostgreSQL and MongoDB ordered by similarity score.
3. **Graceful Connection & Testability**:
   - Accept injectable client/connection objects in driver constructors (`conn=None`, `mongo_client=None`, `redis_client=None`) so unit tests can inject mocks/fakes with zero external infrastructure required during TDD runs.
   - Include a `docker-compose.memory.yml` in `generated_crew/` providing `pgvector/pgvector:pg16`, `mongo:7`, and `redis/redis-stack:latest`.
