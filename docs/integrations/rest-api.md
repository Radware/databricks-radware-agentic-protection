# Raw REST / OpenAI SDK (external apps, any language)

**What it is.** The serving endpoint exposes a standard OpenAI-compatible REST interface. Any client in any language - the OpenAI SDK, `curl`, a web app, a microservice - can call it and be protected in-path.

**When to use it.** Apps or services outside Databricks Python, non-Python stacks, or anything that already speaks the OpenAI API.

**Prerequisites.**
- The `radware-protected-gpt4o` serving endpoint exists (see the [customer guide](../customer-guide.md)).
- Your workspace URL and a bearer token (a Databricks PAT or an Azure AD token).

The invocations URL is:

```
https://<workspace-url>/serving-endpoints/radware-protected-gpt4o/invocations
```

## Steps

**OpenAI SDK (Python shown; the same base_url works in any OpenAI SDK):**

```python
from openai import OpenAI

client = OpenAI(api_key="<databricks token>",
                base_url="https://<workspace-url>/serving-endpoints")
r = client.chat.completions.create(
    model="radware-protected-gpt4o",
    messages=[{"role": "user", "content": "In one sentence, what is a firewall?"}])
print(r.choices[0].message.content)
if r.id == "chatcmpl-block":
    print("Blocked by Radware:", r.choices[0].message.content)
```

**curl / raw REST:**

```bash
curl -sS https://<workspace-url>/serving-endpoints/radware-protected-gpt4o/invocations \
  -H "Authorization: Bearer <databricks token>" \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"In one sentence, what is a firewall?"}]}'
```

A blocked request returns HTTP 200 with `"id":"chatcmpl-block"` and the policy message as the content; on blocks the response also carries an `Llmp-Blocked-Event-Id` header you can log to correlate with the portal.

## Validation

Run [`scripts/validate_rest.py`](../../scripts/validate_rest.py):

```bash
export DATABRICKS_HOST=https://<workspace-url>
export DATABRICKS_TOKEN=<PAT or AAD token>
python scripts/validate_rest.py
```

**Expected (live-validated 2026-07-12):**
- OpenAI SDK - benign allowed, prompt-injection blocked.
- Raw REST - benign HTTP 200 allowed; prompt-injection HTTP 200 blocked with an `Llmp-Blocked-Event-Id` header (e.g. `<your-agent>-...`).
