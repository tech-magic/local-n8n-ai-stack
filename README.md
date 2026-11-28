# Local n8n AI Workflow Stack

A self-hosted Docker Compose stack for running **n8n** with isolated code execution sandboxes, external task runners, **LiteLLM** (pre-wired to **AWS Bedrock Nova Pro**), private **SearXNG** web search, **PostgreSQL 18**, and **Adminer**.

## Repository Details

* **Suggested GitHub Repo Name:** `local-n8n-ai-stack` (or `n8n-bedrock-sandbox-compose`)
* **Suggested GitHub Description:** `Self-hosted n8n Docker Compose stack with mTLS code sandboxes, external task runners, LiteLLM (AWS Bedrock Nova Pro), SearXNG, and PostgreSQL.`

---

## Architecture & Services

| Service | Container / Image | Port | Purpose |
| :--- | :--- | :--- | :--- |
| **n8n** | `n8nio/n8n` | `5678` | Core workflow automation engine & web UI (auto-imports LiteLLM credential on startup) |
| **runners** | `ghcr.io/n8n-io/runners` | *Internal* | External task runner executing JavaScript/Python **Code** nodes |
| **sandbox-certs** | `n8n-sandbox-service-api` | *Init* | Bootstraps mTLS certificates for `sandbox-api` and `sandbox-runner-1` |
| **sandbox-api** | `n8n-sandbox-service-api` | *Internal* | Control API for isolated AI Agent Code Interpreter sandboxes |
| **sandbox-runner-1** | `n8n-sandbox-service-runner-dind` | *Internal* | Privileged Docker-in-Docker runner executing ephemeral sandbox containers |
| **litellm** | `berriai/litellm:main-stable` | `4000` | Unified OpenAI-compatible LLM proxy routing `n8n-default` to AWS Bedrock Nova Pro |
| **searxng** | `searxng/searxng` | *Internal* | Private metasearch engine (`http://searxng:8080`) for n8n AI agents |
| **postgres** | `postgres:18` | `5432` | Primary database hosting `n8n_db`, `litellm_db`, and `litellm_cost_db` |
| **sql-inspector** | `adminer:5.4.2-standalone` | `8080` | Lightweight web database UI for inspecting PostgreSQL tables |

---

## Project Structure

```text
.
├── docker-compose.yml
├── .env.example
├── .env                          # Local secrets (gitignored — create from .env.example)
├── litellm-config.yaml           # LiteLLM model aliases & AWS Bedrock Nova Pro routing
├── searxng-settings.yml          # SearXNG search formats (HTML & JSON)
└── postgres-init/
    ├── 000_configure_hba.sh
    └── 001_create_multiple_postgresql_databases.sh
```

---

## Prerequisites

* **Docker Engine** (v24+) and **Docker Compose** (`docker compose` v2+)
* An **AWS IAM User** with `bedrock:InvokeModel` and `bedrock:InvokeModelWithResponseStream` permissions for `amazon.nova-pro-v1:0` (enabled in your target AWS region)
* `openssl` (optional, for generating random secret tokens)

---

## Quick Start

### 1. Clone the Repository & Prepare Environment Variables

```bash
git clone https://github.com/<your-username>/local-n8n-ai-stack.git
cd local-n8n-ai-stack
cp .env.example .env
```

### 2. Configure Secrets in `.env`

Open `.env` and replace all placeholder values (`change-me-...` and `your-aws-...`):

* **Generate random secrets** (run `openssl rand -hex 32` for each):
  * `N8N_RUNNERS_AUTH_TOKEN`
  * `SANDBOX_API_KEYS` and `N8N_SANDBOX_SERVICE_API_KEY` *(must share the exact same value)*
  * `SANDBOX_RUNNER_REGISTRATION_TOKEN` and `SANDBOX_API_RUNNER_REGISTRATION_TOKEN` *(must share the exact same value)*
  * `SANDBOX_RUNNER_API_KEYS`
  * `SEARXNG_SECRET`
  * `LITELLM_MASTER_KEY` (prefix with `sk-`, e.g., `sk-<random-hex>`)
  * `LITELLM_SALT_KEY` *(do not change once set, as LiteLLM uses it to encrypt DB keys)*
* **Database & Admin UI:**
  * Set `POSTGRES_PASSWORD` and `UI_PASSWORD` (avoid wrapping values in quotes).
  * Ensure `POSTGRES_DB=n8n_db` matches the database name created in `postgres-init/001_create_multiple_postgresql_databases.sh`.
* **AWS Bedrock Credentials:**
  * Set `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, and `AWS_REGION_NAME` (e.g., `us-east-1`).

### 3. Ensure Init Scripts Are Executable

```bash
chmod +x postgres-init/*.sh
```

### 4. Start the Stack

```bash
docker compose up -d
```

Verify that all services initialize cleanly (`sandbox-certs` exits with `0`, and `sandbox-api` and `postgres` report `healthy`):

```bash
docker compose ps
```

---

## Accessing Services

| Service | URL | Credentials |
| :--- | :--- | :--- |
| **n8n Editor** | `http://localhost:5678` | Create owner account on first visit |
| **LiteLLM Proxy & UI** | `http://localhost:4000/ui` | Username: `UI_USERNAME` / Password: `UI_PASSWORD` |
| **Adminer (DB UI)** | `http://localhost:8080` | System: `PostgreSQL`, Server: `postgres`, User/Pass from `.env` |

---

## Using AWS Nova Pro in n8n

On startup, `n8n` automatically imports an OpenAI-compatible credential named **`LiteLLM (n8n-default)`** pointing to `http://litellm:4000/v1`.

1. Open **n8n** (`http://localhost:5678`) and add an **AI Agent** or **Basic LLM Chain** node.
2. Attach an **OpenAI Chat Model** sub-node.
3. Select the **`LiteLLM (n8n-default)`** credential.
4. Set the **Model** field to `n8n-default` (or `aws-nova-pro`).

### Verify LiteLLM via `curl`

```bash
curl -X POST http://localhost:4000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_LITELLM_MASTER_KEY" \
  -d '{
    "model": "openai/n8n-default",
    "messages": [
      {"role": "user", "content": "Hello from n8n stack!"}
    ]
  }'
```

---

## Important Configuration Notes

* **Database Naming Alignment:** Ensure `POSTGRES_DB` in `.env` (`n8n_db`) matches the database created inside `postgres-init/001_create_multiple_postgresql_databases.sh` (`create_database_if_not_exists n8n_db`).
* **Fresh DB Initialization:** Scripts inside `./postgres-init` only execute when the `db-storage` Docker volume is created for the first time. If you modify `postgres-init` later, either create the database manually via `psql` or reset volumes with `docker compose down -v`.
* **Security:** Never expose ports `4000`, `5432`, or `8080` publicly on an internet-facing server without a reverse proxy and TLS. Keep `.env` out of version control.