# Secure pipeline guide

This guide supersedes the legacy executable-Python agent workflow. Generate only
strict resume JSON, validate evidence and obtain human approval for uncertain claims
before rendering. Never execute model output or strip verified metrics/Unicode.

See [setup and usage](../README.md),
[migration](../docs/MIGRATION.md) and
[architecture](../docs/ARCHITECTURE.md).

OpenAI, Anthropic, OpenRouter and manual JSON input are supported. Credentials
come from environment variables only. Tool-capable Wibey execution is disabled.
