#!/usr/bin/env bash
set -euo pipefail

# Generic launcher to run OpenAI Codex CLI against non-OpenAI LLMs
# (AWS Bedrock via LiteLLM proxy, vLLM, Ollama, or any OpenAI-compatible endpoint)
# while respecting hard max_output_tokens limits (e.g., Bedrock 10,000-token cap).

PROFILE="${1:-bedrock}" # bedrock | bedrock_nova | local_vllm

export LITELLM_API_KEY="${LITELLM_API_KEY:-sk-litellm-local}"
export CUSTOM_OPENAI_API_KEY="${CUSTOM_OPENAI_API_KEY:-sk-local-placeholder}"

case "$PROFILE" in
  bedrock|bedrock_nova|local_vllm)
    echo "Starting OpenAI Codex CLI with profile '$PROFILE'..."
    exec codex --profile "$PROFILE"
    ;;
  *)
    echo "Usage: $0 [bedrock|bedrock_nova|local_vllm]"
    exit 1
    ;;
esac
