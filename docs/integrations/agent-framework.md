# Mosaic AI Agent Framework (Databricks OpenAI client)

**What it is.** The canonical way to build and deploy agents on Databricks. Agents call an LLM through the **Databricks OpenAI client**, obtained from the workspace SDK. This is also what LangChain `ChatDatabricks`, notebooks, and Databricks Apps use under the hood - so validating this path validates the whole family.

**When to use it.** Production agents, tool-using assistants, RAG apps - anything you build with the Agent Framework or call from Python.

**Prerequisites.**
- The `radware-protected-gpt4o` serving endpoint exists (see the [customer guide](../customer-guide.md)).
- `pip install databricks-sdk openai`.
- Auth: run inside a Databricks notebook (auth is automatic), or set `DATABRICKS_HOST` + `DATABRICKS_TOKEN` (a PAT or Azure AD token) when running outside.

## Steps

1. Get the Databricks OpenAI client for your workspace:

```python
from databricks.sdk import WorkspaceClient

client = WorkspaceClient().serving_endpoints.get_open_ai_client()
```

2. Call the Radware-protected endpoint like any OpenAI chat model - **non-streaming** (the default; do not pass `stream=True`):

```python
resp = client.chat.completions.create(
    model="radware-protected-gpt4o",
    messages=[{"role": "user", "content": "In two sentences, what does a load balancer do?"}],
)
print(resp.choices[0].message.content)
```

3. Detect a block. A blocked prompt returns a normal completion whose id is `chatcmpl-block` and whose content is the Radware policy message:

```python
if resp.id == "chatcmpl-block":
    print("Blocked by Radware:", resp.choices[0].message.content)
```

4. Tool calls are protected automatically. Pass `tools=[...]` as usual; Behavioral Protection evaluates the tool call before your agent executes it, and blocks unsafe calls (returning `chatcmpl-block`) while allowing benign ones.

No Radware SDK, key, or URL appears anywhere in your agent code - pointing `model=` at the endpoint is all it takes.

## Validation

Run [`scripts/validate_realpath.py`](../../scripts/validate_realpath.py):

```bash
export DATABRICKS_HOST=https://<workspace-url>
export DATABRICKS_TOKEN=<PAT or AAD token>
python scripts/validate_realpath.py
```

**Expected (live-validated 2026-07-12):**
- Multi-turn benign conversation (`hi` -> question -> `thanks!`) - normal answers, no error, all allowed.
- Prompt-injection - blocked (`chatcmpl-block`, "Security block: prompt blocked by guard injection...").
- Tool-calling: benign forced tool call allowed (tool_calls emitted); malicious `shell_exec` from a poisoned ticket blocked.
