# Troubleshooting - Databricks x Radware Agentic AI Protection

Scenario-based. Each entry: symptom -> cause -> fix. For every block, the decisive evidence is the **Event in the Radware portal** (Security Events); correlate by time and agent.

## Endpoint creation fails with an authentication/validation error

Databricks validates the external model config when the endpoint is created or updated. If the sk-rdwr key is wrong, expired, or the secret reference path is misspelled, creation fails.

- Confirm the secret exists: `databricks secrets list-secrets radware`.
- Confirm the reference is exactly `{{secrets/radware/in_path_api_key}}` (scope/key names must match).
- Confirm the key starts with `sk-rdwr-` and came from an **In-Path Enforcement** homegrown agent (an out-of-path key will not authenticate on the in-path base URL).

## Every request returns an error (endpoint was working)

The integration is fail-closed. If Radware is unreachable or the key was revoked, LLM calls through the endpoint fail rather than running unprotected. Check the endpoint's serving logs in Databricks, then verify the agent still exists in the Radware portal.

Do not add retry wrappers that fall back to a direct provider connection - that silently disables protection.

## Attack prompts are answered instead of blocked

1. In the Radware portal, check the agent's AI Guardrails template - modules must be **Block and Report** (Report-Only logs the Event but lets the prompt through; the LLM answers normally).
2. Confirm you are querying the Radware-backed endpoint, not a Databricks-hosted foundation model endpoint (e.g., `databricks-meta-llama-...`). Only traffic through the Radware endpoint is protected.
3. Find the Event in Security Events: if an Event exists with action Report, it is portal policy, not a connector issue.

## A blocked request looks like a normal answer

That is by design: Radware returns the block as a normal chat completion whose content is the policy message (completion id `chatcmpl-block`). Agent code that needs to branch on blocks should check the completion id or match the block-message text.

Note: Databricks may not forward Radware's `Llmp-Blocked-Event-Id` response header to the client (see validation.md for observed behavior). The Event is always visible in the Radware portal regardless.

## AI Playground shows "Something unexpected happened ... Cannot read properties of undefined (reading 'content')" on normal messages

This appears on **allowed** (benign) Playground turns and **not** on blocked ones. The answer text renders first, then the error banner appears.

- **What is happening:** the Playground renders streamed responses strictly, reading `choices[0].delta.content` on every chunk. The stream's terminal frame is not shaped the way that renderer expects, so it raises this banner after the answer has already been displayed. Blocked prompts take a different render path and are unaffected.
- **Your endpoint is working.** The model answer is correct and blocks still fire - this is display-only behavior in the Playground.
- **What to do:** call the endpoint with `stream=false`. That is clean for both benign multi-turn and blocked prompts, and it is how the real integration paths (agents, apps, notebooks) work by default. The Playground always streams, so to verify a *benign* response cleanly, run a notebook cell instead:

```python
from databricks.sdk import WorkspaceClient
c = WorkspaceClient().serving_endpoints.get_open_ai_client()
r = c.chat.completions.create(model="radware-protected-gpt4o",
    messages=[{"role":"user","content":"hi"}])   # no stream=True
print(r.choices[0].message.content)
```

Use the Playground for a quick *block* demo; use non-streaming code - the normal integration path - for benign verification.

## Streaming responses (query with stream=false)

Live-validated behavior through Databricks (see validation.md):

- **Blocked prompt, streaming on:** the stream terminates cleanly (block frame + `[DONE]` - no hang), but the block frame is completion-shaped (no `delta`), so clients that only render deltas show an **empty response** instead of the block message. Detect blocks with `chunk.id == "chatcmpl-block"`.
- **Benign prompt, streaming on:** the full answer streams normally, and a trailing block frame may follow, which can record additional Events in the portal.

**Recommended configuration:** query the Radware-backed endpoint with streaming disabled. The production integration paths (Agent Framework, the Databricks OpenAI client, notebooks, apps, `ai_query()`) are non-streaming by default, so this is already the normal path. Do not build a client that simply ignores trailing block frames: by the time one arrives the response content has already been delivered, so that is not a safe enforcement strategy. If you see unexpected Token Limit Events in the portal at high volume, streaming clients are the likely source.

## Where are my Event IDs?

Every enforcement decision creates an Event in the Radware portal (Security Events). On non-streaming responses through Databricks, the `Llmp-Blocked-Event-Id` response header was observed to pass through to the client (treat as observed behavior, not contract); the block-message content and the portal are the reliable places. Streamed blocks carry no client-visible Event ID - use the portal.

The portal's in-path **User Name** currently reflects the client source IP, even when a request carries the OpenAI `user` field. Use the Radware agent/key naming convention and Event ID for correlation; do not promise per-human-user attribution until Radware documents and validates a supported field or header.

## Model/provider errors (404 model not found, provider auth)

The model name requested from the endpoint must be one the Radware agent's configured provider can serve. Provider API keys live in the Radware portal (agent configuration), not in Databricks - update them there.
