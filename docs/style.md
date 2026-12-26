# Style guide

## Python versions

Develop on the latest stable Python. Use syntax and standard library APIs
that work on the [oldest supported version](../README.md#python-version-support)
in the converters, tests and examples.

At the October review, update the [test matrix](../.github/workflows/tests.yml).
When the minimum changes, update the [README](../README.md), the
[Japanese guide](japanese.md) and the target in [ruff.toml](../ruff.toml) together.

## Type checking

Pyright and Basedpyright have different default diagnostics. To check
for errors with Basedpyright 1.40.2, run this from the repository root.

```sh
npx --package=basedpyright@1.40.2 basedpyright --level error numerals
```

Omit `--level error` to include warnings. With the default settings,
warnings also cause the command to exit with a nonzero status.

## Code

- Use `Optional[T]` rather than `T | None`.
