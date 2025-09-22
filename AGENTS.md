# Repository Guidelines

## Project Structure & Module Organization
- Backend (FastAPI): `curateur-cadeaux/backend/app/`
  - Entry: `main.py`, config: `config.py`
  - Routers: `routers/suggestions.py`
  - Models: `models/{slots,products,response}.py`
  - Services: `services/{ontology,llm_client,paapi_client,keywords,scoring}.py`
  - Utils: `utils/{cache,normalizer,quality}.py`
- Frontend (Next.js): `frontend/app/{page.js,layout.js,globals.css}`, client: `frontend/lib/api.js`
- Data: `ontology/*.yml`, `fixtures/products_sample.json`
- Tests: `tests/*.py`
- Root tooling: `Dockerfile`, `requirements.txt`

## Build, Test, and Development Commands
- Backend dev
  - `python -m pip install -r curateur-cadeaux/backend/requirements.txt`
  - Run API: `uvicorn app.main:app --reload --port 8000`
- Frontend dev
  - `cd frontend && npm install && npm run dev` (uses `NEXT_PUBLIC_API_BASE_URL`, default `http://localhost:8000`)
- Tests
  - `python -m pip install -r requirements.txt && python -m pytest -q`
- Docker
  - `docker build -t gift-genie-backend -f Dockerfile . && docker run -p 8000:8000 gift-genie-backend`

## Coding Style & Naming Conventions
- Python
  - 4-space indent, type hints, Pydantic v2 models, dataclasses for simple services.
  - Filenames: `snake_case.py`; functions/vars: `snake_case`; classes: `PascalCase`.
  - Keep endpoints in `routers/`; pure logic in `services/` and `utils/`.
- JavaScript/React
  - Functional components, `PascalCase` for components, `camelCase` for vars.
  - Co-locate UI in `frontend/app/`; API calls in `frontend/lib/api.js`.

## Testing Guidelines
- Framework: `pytest`. Place tests under `tests/`, files named `test_*.py`.
- E2E: use `fastapi.testclient.TestClient` (see `tests/test_suggestions_e2e.py`).
- Add unit tests for pure utilities (e.g., `tests/test_keywords.py`).
- Keep tests deterministic; rely on fixture data instead of network.

## Commit & Pull Request Guidelines
- Commits: imperative, concise, scoped. Example: `feat(ontology): load YAML at startup`.
- PRs: include
  - Summary, linked issues, screenshots (UI), and steps to validate.
  - Tests for new behavior; note any trade-offs or follow-ups.

## Security & Configuration Tips
- Do not commit secrets. Use `.env` for backend (`LLM_PROVIDER`, `LLM_API_KEY`, `AMAZON_*`, `ONTOLOGY_DIR`).
- CORS is open for dev; restrict origins for production.
- Ontology auto-loads from `ontology/`; override path via `ONTOLOGY_DIR`.

