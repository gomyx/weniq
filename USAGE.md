# Using weniq

This usage guide shows how to run weniq on TOML files, from a one-off literal score check to a step in a CI job.

```sh
python -m weniq sample.toml
```

From code:

```python
from main import run

code = run(["--format ndjson", "sample.toml"])
raise SystemExit(code)
```

Exit codes: 0 clean, 1 findings, 2 unreadable input.

## Flags

| Option | Effect |
|---|---|
| `--write` | save a repaired copy as <input>.fixed |
| `-` | read from stdin |
| `--fail-fast` | stop at the first finding |
| `--limit N` | inspect at most N tables |
| `--format ndjson` | one JSON object per finding |
