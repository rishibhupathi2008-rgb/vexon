[README.md](https://github.com/user-attachments/files/36743672/README.md)
# AI-Powered Scientific Research Automation and Multi-Agent Collaboration Platform

## Architecture
    Next.js UI --REST + SSE--> FastAPI --> LangGraph --> LLM providers / literature APIs / stats
                                  |
                               SQLite

Workflow: Lead -> Literature -> Data -> Hypothesis -> Experiment -> Critic -> Report.
The Critic may route back for revision at most 2 times.

## Structure (empty folders are filled in the milestone shown)
    backend/app/  main.py config.py db.py models.py
      llm/       providers, failover, offline fallback   (M2)
      agents/    state, graph, seven agents              (M2-M5)
      services/  literature, datasets, reports           (M3-M5)
      stats/     pure statistical functions              (M4)
      api/       routers, SSE                            (M2 onward)
    backend/tests/
    frontend/app/  Next.js App Router

## Plan (each milestone ends with passing tests)
1. Foundation: config, database, project API, UI shell (this one)
2. LLM layer (Groq, OpenAI, Anthropic, offline), LangGraph state, Lead agent, SSE, run logs
3. CSV upload, sample data, Data and Literature agents
4. Hypothesis and Experiment agents: Pearson, Spearman, OLS, assumption checks
5. Critic with revision routing, Report agent, downloads
6. React Flow graph, Recharts, end-to-end tests, hardening

## Decisions
- Agents exchange Pydantic models, so bad LLM output fails validation instead of spreading.
- Statistics are computed by SciPy/Statsmodels, never by an LLM.
- References come only from retrieved records (OpenAlex, arXiv). Offline, the report says none were retrieved.
- Offline fallback is template-based and labelled as such in every output.
- SSE, not WebSockets: progress only flows server to browser.
- Logs are stored in the database, so a reconnecting client can replay them.
- SQLite through SQLAlchemy keeps a later move to PostgreSQL small. Add Alembic before the schema first changes.
- Dependencies are added in the milestone that first uses them.

## Status
Seven agents, SSE, CSV/sample data, statistics, critic revisions and report download work.
Literature comes from Crossref. Not yet built: React Flow graph, Recharts, run-history UI, authentication.

## Run
    cd backend && python -m venv .venv && . .venv/bin/activate
    pip install -r requirements.txt && cp .env.example .env
    uvicorn app.main:app --reload        # http://localhost:8000/docs
    pytest

    cd frontend && npm install && cp .env.example .env.local && npm run dev
