# Google Cloud Rapid Agent Hackathon — Arize partner track submission

Devpost: https://rapid-agent.devpost.com
Deadline: 2026-06-11 14:00 PDT
Track: **Arize**

This is the third submission from Mukunda Katta to this hackathon under
the "unique and substantially different" multi-submission rule (rule 7B).

- `ragvitals` (different submitter): RAG drift agent
- `gemini-ops-agent`: production-incident investigator on Dynatrace MCP
- `gemini-eval-agent` (this entry): LLM-evaluation auditor on Arize Phoenix MCP

Different MCP server, different partner, different agent goal.

## Rule compliance

| Rule | How we meet it |
|---|---|
| Powered by Gemini | gemini-2.5-flash via Vertex AI |
| Powered by Google Cloud Agent Builder | `google.adk.agents.LlmAgent` (ADK) |
| Integrates a Partner's MCP server | Tool surface matches `@arizeai/phoenix-mcp`; stub for demos, real tenant via env vars |
| Newly created during Contest Period | Repo init 2026-05-17, within May 5 – Jun 11 window |
| Original creation, not extension | Standalone repo, not a fork of any prior project |
| OSI license at repo root | Apache 2.0, full license text |
| Runs on web | Streamlit dashboard, deployable to Cloud Run |

## Elevator pitch
A Gemini agent that audits LLM projects via Arize Phoenix MCP and returns
a PASS/FAIL verdict with cited trace IDs and evaluator scores.

## Description
gemini-eval-agent treats every "is this LLM working correctly?" question
as an audit job. You ask "is checkout-rag-v2 hallucinating?" or "show me
the slowest traces in support-bot-prod" and the agent works the case
using the Arize Phoenix MCP tools: `list_projects`, `list_traces`,
`get_trace_detail`, `list_experiments`, `list_datasets`, `run_evaluation`.

The output is a structured verdict that an ML team can act on: a one-line
PASS/FAIL/NEEDS REVIEW, 3-5 evidence bullets with specific trace IDs and
evaluator scores, and one concrete next step. The agent is built on
Google Cloud Agent Development Kit and runs Gemini 2.5 on Vertex AI.

A stub Phoenix server ships in the repo so reviewers can demo without a
Phoenix tenant; flip one flag and the same agent code targets a real one
via the official npm package.

## Built with
python, gemini, gemini-2-5, vertex-ai, google-cloud-agent-builder,
agent-development-kit, mcp, model-context-protocol, arize, arize-phoenix,
phoenix-mcp, streamlit, google-cloud-run, apache-2

## Try it out
- Code repo: https://github.com/MukundaKatta/gemini-eval-agent
- Live demo (Cloud Run): https://gemini-eval-agent-1029931682737.us-central1.run.app
- Demo video (YouTube unlisted): https://youtu.be/3q9SFoMsAhE
