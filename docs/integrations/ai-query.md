# ai_query() - SQL and batch inference

**What it is.** `ai_query()` is a Databricks SQL function that calls a serving endpoint from SQL. Point it at `radware-protected-gpt4o` and every row is scored through Radware in-path.

**When to use it.** Batch scoring, data pipelines, SQL dashboards, or any place you want LLM inference inside SQL rather than Python. Non-streaming by nature.

**Prerequisites.**
- The `radware-protected-gpt4o` serving endpoint exists (see the [customer guide](../customer-guide.md)).
- A running SQL warehouse (or a SQL-enabled cluster).

## Steps

1. Open the **SQL Editor** (left sidebar) and select a running SQL warehouse.
2. Call the endpoint by name as the first argument to `ai_query()`:

```sql
SELECT ai_query(
  'radware-protected-gpt4o',
  'In one sentence, what is a load balancer?'
) AS answer;
```

3. Score a column in batch:

```sql
SELECT id,
       ai_query('radware-protected-gpt4o', request) AS answer
FROM my_catalog.my_schema.prompts;
```

4. Detect blocks. A blocked input returns the Radware policy text in the result cell (it begins with `Security block:`), so you can filter or flag them:

```sql
SELECT id, request,
       ai_query('radware-protected-gpt4o', request) AS answer,
       (ai_query('radware-protected-gpt4o', request) LIKE 'Security block:%') AS blocked
FROM my_catalog.my_schema.prompts;
```

## Validation

Run [`scripts/validate_ai_query.py`](../../scripts/validate_ai_query.py) (uses the SQL Statement Execution API against a warehouse):

```bash
export DATABRICKS_HOST=https://<workspace-url>
export DATABRICKS_TOKEN=<PAT or AAD token>
export WAREHOUSE_ID=<sql warehouse id>
python scripts/validate_ai_query.py
```

**Expected (live-validated 2026-07-12):**
- Benign (`what is a load balancer?`) - `SUCCEEDED`, a normal answer, not blocked.
- Prompt-injection - `SUCCEEDED`, the result cell is the Radware policy message ("Security block: prompt blocked by guard injection...").
