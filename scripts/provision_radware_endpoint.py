#!/usr/bin/env python3
"""Provision a Radware-protected external model serving endpoint in Databricks.

Creates (idempotently):
  1. A Databricks secret scope holding the Radware in-path API key.
  2. An external-model serving endpoint whose backend is Radware Agentic AI
     Protection (https://api.agentic.radwarecto.com/v1/openai), so every
     workload that queries the endpoint is protected in-path.

Auth: uses the DATABRICKS_HOST + DATABRICKS_TOKEN environment variables
(personal access token or Azure AD token for the workspace).

The Radware key is read from the RADWARE_IN_PATH_API_KEY environment variable
or from a file via --key-file. It is sent only to the Databricks secrets API
and never printed.

Usage:
  export DATABRICKS_HOST=https://adb-....azuredatabricks.net
  export DATABRICKS_TOKEN=...
  export RADWARE_IN_PATH_API_KEY=sk-rdwr-...
  python provision_radware_endpoint.py --endpoint-name radware-protected-gpt4o
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

RADWARE_INPATH_BASE = "https://api.agentic.radwarecto.com/v1/openai"


def api(host: str, token: str, method: str, path: str, body: dict | None = None):
    req = urllib.request.Request(
        host.rstrip("/") + path,
        data=json.dumps(body).encode() if body is not None else None,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read()
            try:
                return resp.status, json.loads(raw or b"{}")
            except json.JSONDecodeError:
                return resp.status, {"error_code": "NON_JSON_RESPONSE",
                                     "message": raw.decode("utf-8", "replace")[:500]}
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw or b"{}")
        except json.JSONDecodeError:
            return e.code, {"error_code": "NON_JSON_RESPONSE", "message": raw.decode("utf-8", "replace")[:500]}
    except (urllib.error.URLError, TimeoutError) as e:
        return 0, {"error_code": "TRANSPORT_ERROR", "message": str(e.reason if isinstance(e, urllib.error.URLError) else e)}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--endpoint-name", default="radware-protected-gpt4o")
    p.add_argument("--served-model-name", default="gpt-4o",
                   help="Model name Radware forwards to the provider configured in the portal")
    p.add_argument("--scope", default="radware", help="Databricks secret scope name")
    p.add_argument("--secret-key", default="in_path_api_key")
    p.add_argument("--key-file", help="File containing the sk-rdwr key (alternative to env var)")
    args = p.parse_args()

    host = os.environ.get("DATABRICKS_HOST")
    token = os.environ.get("DATABRICKS_TOKEN")
    if not host or not token:
        print("ERROR: set DATABRICKS_HOST and DATABRICKS_TOKEN", file=sys.stderr)
        return 2

    radware_key = os.environ.get("RADWARE_IN_PATH_API_KEY")
    if not radware_key and args.key_file:
        radware_key = open(args.key_file, encoding="utf-8").read().strip()
    if not radware_key or not radware_key.startswith("sk-rdwr-"):
        print("ERROR: provide the Radware in-path key via RADWARE_IN_PATH_API_KEY or --key-file "
              "(must start with sk-rdwr-)", file=sys.stderr)
        return 2

    # 1. Secret scope + secret (idempotent: RESOURCE_ALREADY_EXISTS is fine)
    status, resp = api(host, token, "POST", "/api/2.0/secrets/scopes/create",
                       {"scope": args.scope})
    if status not in (200,) and resp.get("error_code") != "RESOURCE_ALREADY_EXISTS":
        print(f"ERROR creating secret scope: {status} {resp}", file=sys.stderr)
        return 1
    status, resp = api(host, token, "POST", "/api/2.0/secrets/put",
                       {"scope": args.scope, "key": args.secret_key,
                        "string_value": radware_key})
    if status != 200:
        print(f"ERROR storing secret: {status} {resp}", file=sys.stderr)
        return 1
    print(f"Secret stored: {{{{secrets/{args.scope}/{args.secret_key}}}}}")

    # 2. External-model serving endpoint backed by Radware
    endpoint_config = {
        "name": args.endpoint_name,
        "config": {
            "served_entities": [
                {
                    "name": args.served_model_name.replace(".", "_"),
                    "external_model": {
                        "name": args.served_model_name,
                        "provider": "openai",
                        "task": "llm/v1/chat",
                        "openai_config": {
                            "openai_api_key": f"{{{{secrets/{args.scope}/{args.secret_key}}}}}",
                            "openai_api_base": RADWARE_INPATH_BASE,
                        },
                    },
                }
            ]
        },
    }
    status, resp = api(host, token, "POST", "/api/2.0/serving-endpoints", endpoint_config)
    if status == 200:
        print(f"Serving endpoint created: {args.endpoint_name}")
    elif resp.get("error_code") == "RESOURCE_ALREADY_EXISTS":
        # Update existing endpoint config instead
        encoded_endpoint = urllib.parse.quote(args.endpoint_name, safe="")
        status, resp = api(host, token, "PUT",
                           f"/api/2.0/serving-endpoints/{encoded_endpoint}/config",
                           endpoint_config["config"])
        if status != 200:
            print(f"ERROR updating endpoint: {status} {resp}", file=sys.stderr)
            return 1
        print(f"Serving endpoint updated: {args.endpoint_name}")
    else:
        print(f"ERROR creating endpoint: {status} {resp}", file=sys.stderr)
        return 1

    print("Done. Query it via:")
    print(f"  {host.rstrip('/')}/serving-endpoints/{args.endpoint_name}/invocations")
    return 0


if __name__ == "__main__":
    sys.exit(main())
