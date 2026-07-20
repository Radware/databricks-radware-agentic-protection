# Changelog

## [Unreleased]

### Added
- Initial connector: Databricks protected via external-model serving endpoint pointed at Radware in-path (CONFIG connector, in-path only).
- `scripts/provision_radware_endpoint.py` - one-shot provisioning (secret scope + endpoint).
- `scripts/validate_live.py` - live validation harness mirroring the Homegrown Agent Validation Suite v7 in-path matrix.
- Docs: platform analysis (mode decision), customer guide, troubleshooting.
- Unit tests for provisioning/invocation contracts, transport failures, URL encoding, verdict classification, and Event ID extraction.
- Radware-branded customer guide (`docs/Databricks-Radware-Integration-Guide.docx` + PDF), built by OOXML template-copy from the canonical Agentic AI Demo Guide v2.0 (Radware header/footer/typography preserved). Detailed 10-page beginner-friendly step-by-step with 7 real Databricks web-console screenshots (`docs/screenshots/`), a "How Your Teams Use This Endpoint" section (Agent Framework / SDK / notebooks / apps vs. the Playground test console), and customer-safe streaming guidance.
- `scripts/validate_realpath.py` - validates the production agent-consumption path (Databricks OpenAI client from databricks-sdk): multi-turn benign conversation, blocked prompt, and tool-calling flow.
- Per-option integration coverage (2026-07-12): `docs/integrations/` with a full step-by-step guide + live validation per surface - AI Playground, Mosaic AI Agent Framework, LangChain `ChatDatabricks`, notebooks & apps, `ai_query()` (SQL), and raw REST/OpenAI SDK. Coverage matrix in `docs/integrations/README.md` and `docs/validation.md`; validators `scripts/validate_langchain.py`, `validate_ai_query.py`, `validate_rest.py`. Integration-options table added to the branded guide.

### Changed
- Re-validated the full live matrix on 2026-07-11: 14 PASS, 1 PASS_WITH_LIMITATION, 1 RADWARE_PORTAL_REVIEW, 0 connector failures.
- Validation requests now carry an explicit non-secret OpenAI `user` value for portal identity testing.
- Hardened helper scripts for URL-safe endpoint names and deterministic non-JSON/transport errors.
- Updated streaming guidance: the Radware-backed endpoint is documented for non-streaming operation.
- Marked the new Unity AI Gateway MCP Service `ON CALL` policy surface as a future out-of-path discovery candidate, not a supported mode.
- Documented the AI Playground streaming-display behavior on benign turns ("Cannot read properties of undefined (reading 'content')") and added a streaming terminal-frame check to the validation harness, a troubleshooting entry, and guidance to verify benign answers from a notebook (`stream=false`).
