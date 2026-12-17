# api-analyzer

Static analysis tool for FastAPI endpoints — scans source files with tree-sitter, without running the application.

## What it does

- scans `*.py` files under the given directory,
- detects FastAPI endpoints: decorators, `APIRouter`, `include_router` prefixes, parameters,
- reads auth and roles from `Depends(...)` / `RolesBasedAuthChecker`,
- respects `include_in_schema=False` (decorator and `include_router`),
- prints the report to the console and writes it to a Markdown file.

## Installation

```bash
uv sync
```

## Configuration

Copy `.env.example` to `.env` and set:

```env
API_ANALYZER_BACKEND=fastapi
API_ANALYZER_PATH=/path/to/repo
API_ANALYZER_FORMAT=markdown
API_ANALYZER_OUTPUT=report.md
```

`.env` is in `.gitignore`.

## Usage

- PyCharm: run `analyzer/cli/main.py`
- CLI:

```bash
uv run api-analyzer --backend fastapi --path /path/to/repo --format markdown --output report.md
```

Flags override values from `.env`.

## Structure

- `analyzer/domain/` — domain models (`Endpoint`, `Finding`, `Parameter`, `Severity`, `SourceRef`)
- `analyzer/ports/` — ports (`RouteScanner`, `Check`, `ReportFormatter`)
- `analyzer/adapters/source/` — shared source-scanning helpers (tree-sitter, router graph, paths)
- `analyzer/adapters/fastapi/` — FastAPI endpoint scanner
- `analyzer/adapters/report/` — Markdown and table formatters
- `analyzer/adapters/` — factories (composition root)
- `analyzer/cli/` — CLI
