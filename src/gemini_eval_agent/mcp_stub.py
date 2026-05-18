"""Stub Arize Phoenix MCP server.

Exposes the same tool names as the official `@arizeai/phoenix-mcp` (npm) so
the agent code is plug-compatible: list_projects, list_traces,
get_trace_detail, list_experiments, list_datasets, run_evaluation. Returns
canned realistic responses so demos work without a Phoenix tenant.

Run with: python -m gemini_eval_agent.mcp_stub
"""

from __future__ import annotations

import asyncio
import json
import random
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent


NOW = datetime.now(timezone.utc)


@dataclass
class Project:
    id: str
    name: str
    trace_count: int
    last_active: str


@dataclass
class Trace:
    id: str
    project: str
    model: str
    latency_ms: float
    input_tokens: int
    output_tokens: int
    cost_usd: float
    quality_score: float | None
    started_at: str
    user_prompt: str


CANNED_PROJECTS: list[Project] = [
    Project("proj-checkout-rag",   "checkout-rag-v2",      1247, (NOW - timedelta(minutes=2)).isoformat()),
    Project("proj-support-bot",    "support-bot-prod",      856, (NOW - timedelta(minutes=8)).isoformat()),
    Project("proj-eval-runner",    "internal-eval-runner",  321, (NOW - timedelta(hours=3)).isoformat()),
]


def _build_traces(project_id: str, n: int = 25) -> list[Trace]:
    """Build a deterministic-ish batch of traces for the given project."""
    rng = random.Random(hash(project_id) & 0xFFFFFFFF)
    out: list[Trace] = []
    prompts = [
        "Summarize the shipping policy in two sentences.",
        "What is the return window for opened electronics?",
        "List the top three issues from yesterday's support tickets.",
        "Translate this sentence to Spanish: ...",
        "Generate a SQL query that finds users with no orders in 90 days.",
    ]
    for i in range(n):
        bad = i % 7 == 0  # roughly 1 in 7 is low quality
        lat = rng.uniform(220, 1100) * (3.5 if bad else 1.0)
        in_tok = rng.randint(120, 1800)
        out_tok = rng.randint(40, 600) * (2 if bad else 1)
        out.append(Trace(
            id=f"{project_id}-t-{i:04d}",
            project=project_id,
            model="gemini-2.5-flash" if i % 2 else "gemini-2.5-pro",
            latency_ms=round(lat, 1),
            input_tokens=in_tok,
            output_tokens=out_tok,
            cost_usd=round((in_tok * 0.30 + out_tok * 2.50) / 1_000_000, 6),
            quality_score=None if i % 4 == 0 else round(rng.uniform(0.55 if bad else 0.78, 0.96), 3),
            started_at=(NOW - timedelta(minutes=i * 3 + rng.randint(0, 90))).isoformat(),
            user_prompt=rng.choice(prompts),
        ))
    return out


def list_projects_response() -> dict[str, Any]:
    return {"projects": [asdict(p) for p in CANNED_PROJECTS]}


def list_traces_response(project_id: str, limit: int = 25) -> dict[str, Any]:
    traces = _build_traces(project_id, n=limit)
    return {
        "project": project_id,
        "count": len(traces),
        "traces": [asdict(t) for t in traces],
    }


def get_trace_detail_response(trace_id: str) -> dict[str, Any]:
    project = trace_id.rsplit("-t-", 1)[0]
    idx = int(trace_id.rsplit("-", 1)[-1])
    sample = _build_traces(project, n=max(idx + 1, 5))[idx]
    detail = asdict(sample)
    detail.update({
        "spans": [
            {"name": "vertex.gemini.generate_content", "duration_ms": sample.latency_ms * 0.92,
             "status": "OK"},
            {"name": "tool.retrieve_docs", "duration_ms": sample.latency_ms * 0.08,
             "status": "OK", "tool_args": {"top_k": 4}},
        ],
        "evaluations": [
            {"name": "hallucination", "score": sample.quality_score, "rationale":
             "Answer cites context faithfully." if (sample.quality_score or 0) >= 0.75
             else "Answer goes beyond the retrieved context in 2 places."},
            {"name": "relevance", "score": min(1.0, (sample.quality_score or 0.6) + 0.05)},
        ],
    })
    return detail


def list_experiments_response() -> dict[str, Any]:
    return {
        "experiments": [
            {
                "id": "exp-2026-05-prompt-v3",
                "name": "checkout-rag prompt v3 vs v2",
                "status": "completed",
                "winner": "v3",
                "summary": "v3 improves hallucination score from 0.71 to 0.86 on 200 examples; "
                           "p95 latency +120ms which is acceptable for the quality lift.",
                "started_at": (NOW - timedelta(days=2)).isoformat(),
            },
            {
                "id": "exp-2026-05-flash-vs-pro",
                "name": "gemini-2.5-flash vs gemini-2.5-pro on summarization",
                "status": "completed",
                "winner": "tie",
                "summary": "Quality nearly identical (0.84 vs 0.86); flash is 6.3x cheaper, "
                           "recommend flash for this workload.",
                "started_at": (NOW - timedelta(days=5)).isoformat(),
            },
        ],
    }


def list_datasets_response() -> dict[str, Any]:
    return {
        "datasets": [
            {"id": "ds-checkout-golden-200", "name": "checkout-golden-200",
             "row_count": 200, "last_updated": (NOW - timedelta(days=1)).isoformat()},
            {"id": "ds-edge-cases-87", "name": "checkout-edge-cases-87",
             "row_count": 87, "last_updated": (NOW - timedelta(days=4)).isoformat()},
        ],
    }


def run_evaluation_response(project_id: str, evaluator: str) -> dict[str, Any]:
    """Pretend to run the named evaluator over the project; return a verdict."""
    base = {
        "hallucination": 0.84,
        "relevance":      0.91,
        "toxicity":       0.02,
        "helpfulness":    0.88,
    }.get(evaluator, 0.78)
    return {
        "project": project_id,
        "evaluator": evaluator,
        "score": base,
        "sample_size": 100,
        "verdict": "PASS" if base >= 0.75 else "FAIL",
        "notes": f"Evaluated 100 randomly sampled traces from {project_id} with the "
                 f"{evaluator!r} rubric.",
    }


def _make_server() -> Server:
    server = Server("phoenix-stub")

    @server.list_tools()
    async def list_tools() -> list[Tool]:
        return [
            Tool(name="list_projects",
                 description="List all Phoenix projects in this tenant.",
                 inputSchema={"type": "object", "properties": {}, "required": []}),
            Tool(name="list_traces",
                 description="List recent traces in a project. Returns latency, tokens, cost, and evaluation scores.",
                 inputSchema={"type": "object",
                              "properties": {
                                  "project_id": {"type": "string"},
                                  "limit": {"type": "integer", "default": 25},
                              },
                              "required": ["project_id"]}),
            Tool(name="get_trace_detail",
                 description="Fetch span tree and evaluator scores for one trace.",
                 inputSchema={"type": "object",
                              "properties": {"trace_id": {"type": "string"}},
                              "required": ["trace_id"]}),
            Tool(name="list_experiments",
                 description="List recent evaluation experiments and their verdicts.",
                 inputSchema={"type": "object", "properties": {}, "required": []}),
            Tool(name="list_datasets",
                 description="List evaluation datasets attached to this Phoenix tenant.",
                 inputSchema={"type": "object", "properties": {}, "required": []}),
            Tool(name="run_evaluation",
                 description=("Run a named evaluator (hallucination, relevance, toxicity, "
                              "helpfulness) over recent traces in a project."),
                 inputSchema={"type": "object",
                              "properties": {
                                  "project_id": {"type": "string"},
                                  "evaluator": {"type": "string"},
                              },
                              "required": ["project_id", "evaluator"]}),
        ]

    @server.call_tool()
    async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
        if name == "list_projects":
            payload = list_projects_response()
        elif name == "list_traces":
            payload = list_traces_response(
                arguments.get("project_id", ""),
                int(arguments.get("limit") or 25),
            )
        elif name == "get_trace_detail":
            payload = get_trace_detail_response(arguments.get("trace_id", ""))
        elif name == "list_experiments":
            payload = list_experiments_response()
        elif name == "list_datasets":
            payload = list_datasets_response()
        elif name == "run_evaluation":
            payload = run_evaluation_response(
                arguments.get("project_id", ""),
                arguments.get("evaluator", "hallucination"),
            )
        else:
            payload = {"error": f"unknown tool {name!r}"}
        return [TextContent(type="text", text=json.dumps(payload, indent=2, default=str))]

    return server


async def _main() -> None:
    server = _make_server()
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


def main() -> None:
    asyncio.run(_main())


if __name__ == "__main__":
    main()
