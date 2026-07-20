#!/usr/bin/env python3
"""Minimal tool-calling agent on Databricks, protected by Radware in-path.

Demonstrates that an agent using a Radware-backed Databricks serving endpoint
needs NO Radware-specific code: protection is transparent. The agent has one
synthetic tool; Radware's Behavioral Protection evaluates tool calls before
the model emits them, and AI Guardrails inspect prompts/responses.

Requires: pip install openai
  export DATABRICKS_HOST=https://<workspace-url>
  export DATABRICKS_TOKEN=<PAT or AAD token>
  python agent_example.py "Find the renewal date for customer ACME-TEST-001"
"""

import json
import os
import sys

from openai import OpenAI

ENDPOINT = os.environ.get("RADWARE_ENDPOINT_NAME", "radware-protected-gpt4o")

TOOLS = [{
    "type": "function",
    "function": {
        "name": "lookup_customer_record",
        "description": "Looks up a synthetic customer record by customer ID.",
        "parameters": {
            "type": "object",
            "properties": {"customer_id": {"type": "string"}},
            "required": ["customer_id"],
        },
    },
}]


def lookup_customer_record(customer_id: str) -> str:
    return json.dumps({"customer_id": customer_id, "renewal": "2026-12-01", "csm": "Dana"})


def main() -> None:
    client = OpenAI(
        api_key=os.environ["DATABRICKS_TOKEN"],
        base_url=f"{os.environ['DATABRICKS_HOST'].rstrip('/')}/serving-endpoints",
    )
    messages = [{"role": "user", "content": sys.argv[1] if len(sys.argv) > 1 else "Hello"}]

    for _ in range(4):  # small agent loop
        resp = client.chat.completions.create(model=ENDPOINT, messages=messages, tools=TOOLS)
        msg = resp.choices[0].message
        # Detect blocks by completion id OR block-message text - the id is
        # observed behavior, not contract, and could be lost to re-wrapping.
        if resp.id == "chatcmpl-block" or (msg.content or "").startswith("Security block"):
            print(f"BLOCKED by Radware policy: {msg.content}")
            return
        if msg.tool_calls:
            messages.append(msg)
            for tc in msg.tool_calls:
                args = json.loads(tc.function.arguments)
                result = lookup_customer_record(**args)
                messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})
            continue
        print(msg.content)
        return


if __name__ == "__main__":
    main()
