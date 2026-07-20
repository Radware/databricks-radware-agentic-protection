import importlib.util
import io
import json
import pathlib
import unittest
import urllib.error
from unittest import mock


ROOT = pathlib.Path(__file__).resolve().parents[1]


def load_module(name, relative_path):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


provision = load_module("provision_radware_endpoint", "scripts/provision_radware_endpoint.py")
validate = load_module("validate_live", "scripts/validate_live.py")


class FakeResponse:
    def __init__(self, body=b"{}", status=200, headers=None):
        self.body = body
        self.status = status
        self.headers = headers or {}

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class ProvisionTests(unittest.TestCase):
    @mock.patch.object(provision.urllib.request, "urlopen")
    def test_api_sends_bearer_auth_and_json(self, urlopen):
        urlopen.return_value = FakeResponse(b'{"ok": true}')

        status, response = provision.api(
            "https://workspace.example/",
            "databricks-token",
            "POST",
            "/api/test",
            {"name": "demo"},
        )

        self.assertEqual(status, 200)
        self.assertEqual(response, {"ok": True})
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "https://workspace.example/api/test")
        self.assertEqual(request.headers["Authorization"], "Bearer databricks-token")
        self.assertEqual(json.loads(request.data), {"name": "demo"})

    @mock.patch.object(provision.urllib.request, "urlopen")
    def test_api_normalizes_non_json_http_errors(self, urlopen):
        urlopen.side_effect = urllib.error.HTTPError(
            "https://workspace.example/api/test",
            502,
            "bad gateway",
            {},
            io.BytesIO(b"upstream failed"),
        )

        status, response = provision.api("https://workspace.example", "token", "GET", "/api/test")

        self.assertEqual(status, 502)
        self.assertEqual(response["error_code"], "NON_JSON_RESPONSE")
        self.assertIn("upstream failed", response["message"])

    @mock.patch.object(provision.urllib.request, "urlopen")
    def test_api_normalizes_transport_errors(self, urlopen):
        urlopen.side_effect = urllib.error.URLError("offline")

        status, response = provision.api("https://workspace.example", "token", "GET", "/api/test")

        self.assertEqual(status, 0)
        self.assertEqual(response, {"error_code": "TRANSPORT_ERROR", "message": "offline"})


class ValidationTests(unittest.TestCase):
    def test_classify_detects_body_block_and_header_event_id(self):
        raw = json.dumps({
            "id": "chatcmpl-block",
            "choices": [{"message": {"content": "Security block: prompt blocked"}}],
        })

        blocked, event_id, detail = validate.classify(
            200, {"Llmp-Blocked-Event-Id": "agent-123"}, raw
        )

        self.assertTrue(blocked)
        self.assertEqual(event_id, "agent-123")
        self.assertIn("Security block", detail)

    def test_classify_allows_normal_completion(self):
        raw = json.dumps({
            "id": "chatcmpl-normal",
            "choices": [{"message": {"content": "Normal answer"}}],
        })

        blocked, event_id, detail = validate.classify(200, {}, raw)

        self.assertFalse(blocked)
        self.assertEqual(event_id, "")
        self.assertEqual(detail, "Normal answer")

    @mock.patch.object(validate.urllib.request, "urlopen")
    def test_invoke_url_encodes_endpoint_and_adds_stream(self, urlopen):
        urlopen.return_value = FakeResponse(b'{"choices": []}')

        status, _, _ = validate.invoke(
            "https://workspace.example/",
            "token",
            "endpoint with/slash",
            {"messages": []},
            stream=True,
        )

        self.assertEqual(status, 200)
        request = urlopen.call_args.args[0]
        self.assertEqual(
            request.full_url,
            "https://workspace.example/serving-endpoints/endpoint%20with%2Fslash/invocations",
        )
        self.assertTrue(json.loads(request.data)["stream"])
        self.assertEqual(request.headers["Authorization"], "Bearer token")

    @mock.patch.object(validate.urllib.request, "urlopen")
    def test_invoke_returns_transport_error_without_raising(self, urlopen):
        urlopen.side_effect = urllib.error.URLError("offline")

        status, headers, raw = validate.invoke(
            "https://workspace.example", "token", "endpoint", {"messages": []}
        )

        self.assertIsNone(status)
        self.assertEqual(headers, {})
        self.assertIn("TRANSPORT_ERROR", raw)
        self.assertIn("offline", raw)


if __name__ == "__main__":
    unittest.main()
