---
name: n8n-workflow-parser
description: Parse and normalize an exported n8n agentic workflow JSON file into a structured Intermediate Representation (IR) mapping triggers, LangChain/AI agents, sub-tools, memory nodes, conditional routers, and Human-in-the-Loop (HITL) wait nodes. Use whenever an n8n workflow JSON is provided for conversion to CrewAI.
---

# n8n Workflow Parser Skill

## Objective
Deterministically inspect an n8n workflow JSON file and emit a clean, validated `build/workflow_ir.json` artifact that downstream skills consume without re-parsing raw n8n node coordinates or UI metadata.

## Step-by-Step Procedure
1. **Run the deterministic parser script**:
   ```bash
   python3 .agents/skills/n8n-workflow-parser/scripts/parse_n8n.py <path_to_workflow.json> -o build/workflow_ir.json
   ```
2. **Inspect `build/workflow_ir.json`** and verify every node category:
   - **Triggers (`triggers`)**: `webhook`, `scheduleTrigger`, `manualTrigger`, `chatTrigger`, `formTrigger`.
   - **AI Agents & Chains (`agents`)**: `@n8n/n8n-nodes-langchain.agent`, `chainLlm`, `openAi`, `lmChatOpenAi`, `lmChatOllama`. Extract `systemMessage`, `promptType`, `text`, `maxIterations`, and connected `ai_languageModel`, `ai_tool`, `ai_memory`, and `ai_outputParser` sub-nodes.
   - **Tools (`tools`)**: `toolWorkflow`, `toolHttpRequest`, `toolCode`, `toolVectorStore`, or standard n8n action nodes (`httpRequest`, `postgres`, `slack`, `gmail`) connected to an Agent's `ai_tool` input port.
   - **Memory (`memory_nodes`)**: `memoryPostgresChat`, `memoryMongoDbChat`, `memoryRedisChat`, `memoryBufferWindow`.
   - **Routing & Loops (`routers`)**: `if`, `switch`, `merge`, `splitInBatches`. Preserve branch conditions and target node IDs.
   - **Human-in-the-Loop (`hitl_checkpoints`)**: `wait` (where `resume` is `webhook` or `form`), `form`, or Slack/Email/Teams nodes with `operation: "sendAndWait"`.
3. **Resolve n8n Expressions**:
   - Translate n8n expressions like `={{ $json.body.query }}` or `={{ $('NodeName').item.json.result }}` into typed Flow state field references (`{query}`, `{node_name_result}`).
