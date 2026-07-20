# Databricks integration options

The Radware protection lives in one place - a Databricks **external-model serving endpoint** named `radware-protected-gpt4o` (see the [customer guide](../customer-guide.md) to create it). Any Databricks surface that queries that endpoint is protected in-path: prompts and responses pass through AI Guardrails, tool calls through Behavioral Protection, and every decision is logged in the Radware portal.

This folder has a full step-by-step guide for **each way a team can consume the endpoint**. Pick the one that matches how your workload runs. Every option below was live-validated on a real Azure Databricks workspace (see [validation.md](../validation.md)).

## Coverage matrix

| Option | How it connects | Streaming default | Validated | Guide |
|---|---|---|---|---|
| AI Playground | model picker in the Playground UI | streams (no toggle) | PASS (block demo); benign turns show a streaming display quirk | [playground.md](playground.md) |
| Mosaic AI Agent Framework | Databricks OpenAI client | non-streaming | PASS | [agent-framework.md](agent-framework.md) |
| LangChain `ChatDatabricks` | `databricks-langchain` | non-streaming | PASS | [langchain.md](langchain.md) |
| Notebooks & Databricks Apps | same client calls | non-streaming | PASS | [notebooks-and-apps.md](notebooks-and-apps.md) |
| `ai_query()` (SQL / batch) | SQL function over the endpoint | non-streaming | PASS | [ai-query.md](ai-query.md) |
| Raw REST / OpenAI SDK | `base_url` + bearer token | non-streaming | PASS | [rest-api.md](rest-api.md) |

## The one rule that spans all options

**Use the endpoint non-streaming.** That is already the default for the OpenAI client, LangChain, `ai_query()`, notebooks, apps, and REST - so most workloads need no change. The only surface that always streams is the AI Playground, which is a test console; use it for a quick block demo and verify normal answers from any of the code paths above.

## What "validated" means here

For each option we ran, live, a **benign** request (must return a normal answer) and a **blocked** request (must return the Radware policy message, id `chatcmpl-block`), plus a **tool-calling** flow where the surface supports tools (benign tool call allowed, poisoned-context tool call blocked). Results and dates are in [validation.md](../validation.md).
