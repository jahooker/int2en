# Style guide

## Python versions

Develop on the latest stable Python. Use syntax and standard library APIs
that work on the [oldest supported version](../README.md#python-version-support)
in the converters, tests and examples.

At the October review, update the [test matrix](../.github/workflows/tests.yml).
When the minimum changes, update the README and the Japanese guide and the target in `ruff.toml`
together.

## Code

- Use `Optional[T]` rather than `T | None`.
