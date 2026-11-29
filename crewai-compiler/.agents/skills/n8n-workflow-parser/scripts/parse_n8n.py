#!/usr/bin/env python3
"""Deterministic n8n workflow JSON -> CrewAI Intermediate Representation (IR) parser."""
import argparse
import json
import re
from pathlib import Path
from typing import Any


AGENT_TYPES = {
    "@n8n/n8n-nodes-langchain.agent",
    "@n8n/n8n-nodes-langchain.chainLlm",
    "@n8n/n8n-nodes-langchain.chainRetrievalQa",
}

MEMORY_TYPE_MAP = {
    "@n8n/n8n-nodes-langchain.memoryPostgresChat": "postgres",
    "@n8n/n8n-nodes-langchain.memoryMongoDbChat": "mongo",
    "@n8n/n8n-nodes-langchain.memoryRedisChat": "redis",
    "@n8n/n8n-nodes-langchain.memoryBufferWindow": "default",
}

HITL_TYPES = {
    "n8n-nodes-base.wait",
    "n8n-nodes-base.form",
}


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def translate_expr(val: Any) -> Any:
    if not isinstance(val, str):
        return val
    val = re.sub(r"=\{\{\s*\$json\.([a-zA-Z0-9_.]+)\s*\}\}", r"{\1}", val)
    def _repl(match: re.Match) -> str:
        node_slug = slugify(match.group(1))
        field = match.group(2).replace(".", "_")
        return f"{{{node_slug}_{field}}}"
    val = re.sub(
        r"=\{\{\s*\$\(['"]([^'"]+)['"]\)\.(?:item|first\(\))\.json\.([a-zA-Z0-9_.]+)\s*\}\}",
        _repl,
        val,
    )
    return val


def is_hitl_node(node: dict[str, Any]) -> bool:
    ntype = node.get("type", "")
    params = node.get("parameters", {})
    if ntype in HITL_TYPES:
        resume = params.get("resume", "webhook")
        if ntype == "n8n-nodes-base.form" or resume in {"webhook", "form"}:
            return True
    if params.get("operation") == "sendAndWait":
        return True
    if "hitl" in [t.lower() for t in node.get("tags", [])]:
        return True
    return False


def parse_workflow(raw: dict[str, Any]) -> dict[str, Any]:
    nodes = raw.get("nodes", [])
    connections = raw.get("connections", {})
    by_name = {n["name"]: n for n in nodes}

    sub_inputs: dict[str, dict[str, list[str]]] = {n["name"]: {} for n in nodes}
    main_edges: list[dict[str, Any]] = []

    for src_name, port_map in connections.items():
        for port_type, branches in port_map.items():
            for branch_idx, targets in enumerate(branches):
                for target in targets:
                    tgt_name = target["node"]
                    if port_type == "main":
                        main_edges.append({
                            "from": slugify(src_name),
                            "to": slugify(tgt_name),
                            "branch": branch_idx,
                        })
                    else:
                        sub_inputs.setdefault(tgt_name, {}).setdefault(port_type, []).append(src_name)

    agents = []
    tools = []
    memory_backends = set()
    hitl_checkpoints = []
    routers = []
    triggers = []

    for node in nodes:
        name = node["name"]
        nid = slugify(name)
        ntype = node.get("type", "")
        params = node.get("parameters", {})

        if "Trigger" in ntype or ntype.endswith("webhook"):
            triggers.append({"id": nid, "name": name, "type": ntype})

        if ntype in MEMORY_TYPE_MAP:
            memory_backends.add(MEMORY_TYPE_MAP[ntype])

        if is_hitl_node(node):
            hitl_checkpoints.append({
                "id": nid,
                "name": name,
                "type": ntype,
                "prompt": translate_expr(params.get("message") or params.get("formTitle") or f"Approve step: {name}"),
            })

        if ntype in {"n8n-nodes-base.if", "n8n-nodes-base.switch"}:
            routers.append({
                "id": nid,
                "name": name,
                "type": ntype,
                "conditions": params.get("conditions") or params.get("rules") or {},
            })

        if ntype in AGENT_TYPES:
            attached = sub_inputs.get(name, {})
            attached_tools = [slugify(t) for t in attached.get("ai_tool", [])]
            attached_mem = [
                MEMORY_TYPE_MAP.get(by_name[m]["type"], "default")
                for m in attached.get("ai_memory", [])
                if m in by_name
            ]
            memory_backends.update(attached_mem)
            options = params.get("options", {})
            agents.append({
                "id": nid,
                "name": name,
                "role": name,
                "system_message": translate_expr(options.get("systemMessage", f"You are {name}.")),
                "prompt_template": translate_expr(params.get("text", "{input}")),
                "max_iterations": options.get("maxIterations", 5),
                "tools": attached_tools,
                "memory": attached_mem or ["default"],
                "has_output_parser": bool(attached.get("ai_outputParser")),
            })
        elif "tool" in ntype.lower() or any(name in sub_inputs[other].get("ai_tool", []) for other in sub_inputs):
            tools.append({
                "id": nid,
                "name": name,
                "type": ntype,
                "description": params.get("description") or f"Execute {name} action",
                "parameters": {k: translate_expr(v) for k, v in params.items() if k in {"url", "method", "query", "code"}},
            })

    return {
        "workflow_name": slugify(raw.get("name", "converted_n8n_workflow")),
        "triggers": triggers,
        "agents": agents,
        "tools": tools,
        "memory_backends_detected": sorted(memory_backends) or ["default"],
        "hitl_checkpoints": hitl_checkpoints,
        "routers": routers,
        "edges": main_edges,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input_json", help="Path to n8n workflow JSON")
    parser.add_argument("-o", "--output", default="build/workflow_ir.json")
    args = parser.parse_args()

    raw = json.loads(Path(args.input_json).read_text(encoding="utf-8"))
    ir = parse_workflow(raw)
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(ir, indent=2), encoding="utf-8")
    print(f"Wrote IR with {len(ir['agents'])} agents, {len(ir['hitl_checkpoints'])} HITL gates -> {out_path}")


if __name__ == "__main__":
    main()
