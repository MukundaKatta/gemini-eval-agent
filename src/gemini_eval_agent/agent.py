"""ADK Gemini agent wired to the Arize Phoenix MCP server (stub by default,
real tenant via env vars). The agent is an LLM evaluation auditor: it takes
a project name and a question about its quality, queries Phoenix for traces
and experiment data, then returns a verdict with cited trace IDs."""

from __future__ import annotations

import os
import sys
from typing import Any


try:
    from google.adk.agents import LlmAgent
    from google.adk.tools.mcp_tool import McpToolset
    from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
    from mcp import StdioServerParameters
    _ADK_AVAILABLE = True
except ImportError:  # pragma: no cover
    _ADK_AVAILABLE = False


SYSTEM_PROMPT = """\
You are an LLM-evaluation auditor. The user asks about the quality, cost,
or behavior of a project running in Arize Phoenix, and you produce a
verdict backed by specific traces, evaluation scores, and experiments.

Workflow:
1. If the user mentions a project by name, call `list_projects` first to
   resolve it to an ID.
2. Call `list_traces` to see recent activity. Look for quality_score
   anomalies, high-latency outliers, or spend spikes.
3. For interesting traces, call `get_trace_detail` to read span trees and
   evaluator scores.
4. If the user asks about an A/B comparison, call `list_experiments`.
5. If they want a verdict, call `run_evaluation` with the right evaluator
   (hallucination, relevance, toxicity, helpfulness).

Answer format:
- One-line verdict (PASS / FAIL / NEEDS REVIEW).
- 3-5 bullets of evidence with specific trace IDs, scores, or experiment IDs.
- One concrete next step for the team.
"""


def _phoenix_toolset(stub: bool = True) -> Any:
    if not _ADK_AVAILABLE:
        raise ImportError("Install google-adk and mcp: pip install google-adk mcp")

    if stub:
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "gemini_eval_agent.mcp_stub"],
            env={**os.environ, "PYTHONUNBUFFERED": "1"},
        )
    else:
        # Real Arize Phoenix MCP server via npx
        params = StdioServerParameters(
            command="npx",
            args=["-y", "@arizeai/phoenix-mcp@latest",
                  "--baseUrl", os.environ["PHOENIX_BASE_URL"],
                  "--apiKey", os.environ["PHOENIX_API_KEY"]],
            env={**os.environ},
        )
    return McpToolset(connection_params=StdioConnectionParams(server_params=params))


def build_agent(model: str = "gemini-2.5-flash", stub: bool = True) -> Any:
    if not _ADK_AVAILABLE:
        return None
    return LlmAgent(
        model=model,
        name="gemini_eval_agent",
        instruction=SYSTEM_PROMPT,
        tools=[_phoenix_toolset(stub=stub)],
    )
