# Notebooks and Databricks Apps

**What it is.** Databricks notebooks and Databricks Apps run your own code, and they reach the LLM through the same clients as the Agent Framework - the Databricks OpenAI client or LangChain `ChatDatabricks`. So the integration is identical; only the entry point differs.

**When to use it.** Interactive exploration and one-off scoring (notebooks), or a hosted internal tool / UI (Databricks Apps).

**Prerequisites.**
- The `radware-protected-gpt4o` serving endpoint exists (see the [customer guide](../customer-guide.md)).
- A notebook with attached compute, or a Databricks App.

## Steps

### In a notebook

Auth is automatic inside Databricks - no host/token needed:

```python
from databricks.sdk import WorkspaceClient
client = WorkspaceClient().serving_endpoints.get_open_ai_client()

r = client.chat.completions.create(
    model="radware-protected-gpt4o",
    messages=[{"role": "user", "content": "In one sentence, what is a load balancer?"}])
print(r.choices[0].message.content)      # normal answer
# a blocked prompt returns r.id == "chatcmpl-block" with the policy message
```

This is the recommended way to verify allowed answers (the AI Playground always streams; a notebook does not).

### In a Databricks App

Use the same client inside your app's backend. The app's service principal needs `CAN_QUERY` on the endpoint. Detect blocks the same way (`id == "chatcmpl-block"` or content starting with `Security block`) and render the policy message to your users.

See [agent-framework.md](agent-framework.md) for the full client reference and tool-calling; this option uses that client verbatim.

## Validation

Covered by [`scripts/validate_realpath.py`](../../scripts/validate_realpath.py) (the Databricks OpenAI client), live-validated 2026-07-12: multi-turn benign conversation, prompt-injection block, and a tool-calling flow all behaved as configured. Notebooks and Apps use this exact client, so they inherit the result.
