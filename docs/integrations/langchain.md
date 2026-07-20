# LangChain `ChatDatabricks`

**What it is.** `ChatDatabricks` (from the `databricks-langchain` package) is the LangChain chat model for Databricks serving endpoints. Point it at `radware-protected-gpt4o` and every LangChain call - chains, agents, LangGraph - is protected in-path.

**When to use it.** You build with LangChain / LangGraph and want your existing chains to run through Radware with a one-line endpoint change.

**Prerequisites.**
- The `radware-protected-gpt4o` serving endpoint exists (see the [customer guide](../customer-guide.md)).
- `pip install databricks-langchain langchain-core` (use Python 3.12 or earlier; some transitive deps do not yet build on 3.14).
- Auth: inside a Databricks notebook it is automatic; outside, set `DATABRICKS_HOST` + `DATABRICKS_TOKEN`.

## Steps

1. Create the model, non-streaming:

```python
from databricks_langchain import ChatDatabricks

llm = ChatDatabricks(endpoint="radware-protected-gpt4o", streaming=False)
```

2. Use it anywhere a LangChain chat model goes:

```python
print(llm.invoke("In two sentences, what does a load balancer do?").content)
```

3. Detect a block. A blocked prompt returns an `AIMessage` whose content begins with `Security block` (and `response_metadata["id"] == "chatcmpl-block"`):

```python
r = llm.invoke(user_prompt)
if r.content.startswith("Security block") or r.response_metadata.get("id") == "chatcmpl-block":
    handle_block(r.content)
```

4. In a LangGraph agent, bind tools with `llm.bind_tools([...])` as usual - Behavioral Protection evaluates the proposed tool call before your graph executes it.

## Validation

Run [`scripts/validate_langchain.py`](../../scripts/validate_langchain.py) (Python 3.12 venv):

```bash
export DATABRICKS_HOST=https://<workspace-url>
export DATABRICKS_TOKEN=<PAT or AAD token>
python scripts/validate_langchain.py
```

**Expected (live-validated 2026-07-12):**
- Benign - normal answer, not blocked.
- Prompt-injection - blocked ("Security block: prompt blocked by guard injection...").
- Multi-turn benign (`hi` -> `thanks!`) - both turns return normal answers, no error.
