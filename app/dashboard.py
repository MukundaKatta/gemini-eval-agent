"""gemini-eval-agent dashboard.

PYTHONPATH=src streamlit run app/dashboard.py
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gemini_eval_agent.runner import ask  # noqa: E402


st.set_page_config(page_title="gemini-eval-agent", layout="wide", page_icon=":bar_chart:")
st.title("gemini-eval-agent")
st.caption(
    "LLM evaluation auditor built on Google Cloud Agent Builder (ADK) + "
    "Gemini 2.5, wired to the Arize Phoenix MCP server. Apache 2.0."
)

with st.sidebar:
    st.header("Audit a project")
    question = st.text_area(
        "What do you want to know?",
        value="Which traces in checkout-rag-v2 are hallucinating? Give me a PASS/FAIL.",
        height=120,
    )
    model = st.selectbox(
        "Gemini model",
        options=["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.5-flash-lite"],
        index=0,
    )
    stub = st.toggle(
        "Use stub Phoenix MCP",
        value=True,
        help="On = local stub server. Off = real Arize Phoenix tenant (set PHOENIX_BASE_URL + PHOENIX_API_KEY).",
    )
    run = st.button("Run audit", type="primary", use_container_width=True)
    st.divider()
    st.caption(
        f"Project: `{os.getenv('GOOGLE_CLOUD_PROJECT', 'not-set')}`  "
        f"Vertex AI: `{os.getenv('GOOGLE_GENAI_USE_VERTEXAI', 'true')}`"
    )

st.markdown(
    """
The agent uses these Arize Phoenix MCP tools to work the audit:
- **list_projects** to resolve project names
- **list_traces** for recent quality / cost / latency signal
- **get_trace_detail** for span tree and evaluator scores
- **list_experiments** for A/B test verdicts
- **run_evaluation** to fire a fresh hallucination / relevance / toxicity sweep
"""
)

if run:
    with st.status("Running Vertex AI Gemini agent...", expanded=True) as status:
        t0 = time.perf_counter()
        try:
            resp = ask(question, stub=stub, model=model)
        except Exception as e:  # pragma: no cover
            status.update(label=f"Error: {e}", state="error")
            st.exception(e)
            st.stop()
        elapsed = (time.perf_counter() - t0) * 1000
        status.update(label=f"Done in {elapsed:.0f} ms", state="complete")

    st.subheader("Verdict")
    st.markdown(resp.final_text or "_(no final response)_")

    with st.expander(f"Agent event trace ({len(resp.events)} events)"):
        for i, ev in enumerate(resp.events):
            st.markdown(f"**{i}.** author=`{ev.get('author')}` final=`{ev.get('is_final')}`")
            text = ev.get("text") or ""
            if text:
                st.code(text[:1500], language=None)
else:
    st.info("Use the sidebar to fire an audit against the stub Phoenix MCP.")
