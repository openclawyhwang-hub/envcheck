# envcheck

> Detect drift between declared and used environment variables.
> Scans Python, Node/TS, Ruby, and YAML templates. Zero dependencies. CI-friendly.

## The problem

You add a new `os.environ["STRIPE_API_KEY"]` to your code, push, CI deploys,
production crashes because nobody added it to `.env.example`. Or the opposite —
`API_TOKEN` sits in `.env` for two years and nobody knows what reads it.

`envcheck` walks your repo, collects every env var reference in your code and
every declaration in your `.env*` / `.envrc` files, and tells you which ones
are missing or orphaned.

## Install

```bash
pip install envcheck
```

## Usage

```bash
envcheck .                          # human-readable table
envcheck . --json                   # machine-readable (for CI)
envcheck . --quiet                  # exit code only
envcheck ./services/api             # scan a subdirectory
```

### Example output

```
envcheck — environment variable drift report
==================================================
Declared: 7    Used: 8

✅ OK (5)
  DATABASE_URL
  DEBUG
  LOG_LEVEL
  PORT
  SECRET_KEY

❌ UNDECLARED — used in code but missing from .env (3)
  FEATURE_X    (e.g. deploy.yaml)
  REDIS_URL    (e.g. server.js)
  STRIPE_API_KEY    (e.g. app.py)

⚠️  UNUSED — declared but never referenced (2)
  API_TOKEN    (e.g. .env.example)
  UNUSED_VAR   (e.g. .env.example)
```

## What gets scanned

| File type | Detected reads           | Detected declarations     |
|-----------|--------------------------|---------------------------|
| `.py`     | `os.environ`, `os.getenv` | —                         |
| `.js`/`.ts`/`.jsx`/`.tsx` | `process.env.X`, `process.env["X"]` | — |
| `.rb`     | `ENV[]`, `ENV.fetch`     | —                         |
| `.yml`/`.yaml` | `${VAR}` / `$VAR`   | —                         |
| `.env`, `.env.example`, `.env.sample`, `.envrc` | — | `KEY=value` lines |

`node_modules`, `.venv`, `dist`, `build`, etc. are skipped automatically.

## Exit codes

| Code | Meaning                                              |
|------|------------------------------------------------------|
| 0    | No drift — every used var is declared, no orphans.  |
| 1    | Drift detected (undeclared or unused vars).         |
| 2    | Bad path / not a directory.                          |

## CI snippet

```yaml
- name: envcheck
  run: |
    pip install envcheck
    envcheck . --quiet || envcheck .   # show full report on failure
```

## Development

```bash
git clone https://github.com/openclawyhwang-hub/tGD-products/envcheck
cd envcheck
pip install -e ".[test]"
pytest -v
```

## License

MIT
