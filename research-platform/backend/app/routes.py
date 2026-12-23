import io
import json
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.responses import PlainTextResponse, StreamingResponse
from sqlalchemy import select

from . import models, stats
from .db import SessionLocal
from .graph import build

router = APIRouter(prefix="/api")
DATA = Path("data")


def _save(project_id: int, df: pd.DataFrame, filename: str) -> dict:
    with SessionLocal() as db:
        if not db.get(models.Project, project_id):
            raise HTTPException(404, "Project not found")
        DATA.mkdir(exist_ok=True)
        row = models.Dataset(project_id=project_id, filename=filename, path="", profile=stats.profile(df))
        db.add(row)
        db.flush()
        row.path = str(DATA / f"{row.id}.csv")
        df.to_csv(row.path, index=False)
        db.commit()
        return row.profile


@router.post("/projects/{project_id}/dataset")
def upload(project_id: int, file: UploadFile):
    raw = file.file.read(5_000_001)
    if len(raw) > 5_000_000:
        raise HTTPException(413, "CSV must be under 5 MB")
    try:
        df = pd.read_csv(io.BytesIO(raw))
    except (ValueError, UnicodeDecodeError):
        raise HTTPException(422, "Could not read this file as CSV")
    return _save(project_id, df, "upload.csv")


@router.post("/projects/{project_id}/sample")
def sample(project_id: int):
    rng = np.random.default_rng(42)
    hours = rng.uniform(1, 10, 80)
    df = pd.DataFrame({"study_hours": hours.round(2),
                       "exam_score": (45 + 4 * hours + rng.normal(0, 6, 80)).round(1)})
    return _save(project_id, df, "synthetic_sample.csv")


@router.get("/projects/{project_id}/run")
def run(project_id: int, x: str, y: str):
    with SessionLocal() as db:
        project = db.get(models.Project, project_id)
        dataset = db.scalars(select(models.Dataset).where(models.Dataset.project_id == project_id)
                             .order_by(models.Dataset.id.desc())).first()
        if not project or not dataset:
            raise HTTPException(404, "Create the project and add a dataset first")
        row = models.Run(project_id=project_id, status="running")
        db.add(row)
        db.commit()
        state = {"question": project.question, "path": dataset.path, "x": x, "y": y,
                 "synthetic": dataset.filename.startswith("synthetic")}

    def events():
        with SessionLocal() as db:
            current = db.get(models.Run, row.id)

            def send(agent, event, payload):
                db.add(models.AgentLog(run_id=row.id, agent=agent, event=event, payload=payload))
                db.commit()
                body = {"agent": agent, "event": event, "run_id": row.id, "data": payload}
                return f"data: {json.dumps(body)}\n\n"

            try:
                for update in build().stream(state, stream_mode="updates"):
                    for agent, change in update.items():
                        state.update(change)
                        yield send(agent, "completed", change)
                current.status, current.report = "completed", state["report"]
                current.state, current.revision_count = dict(state), state["revisions"]
                yield send("system", "done", {})
            except Exception as exc:  # the stream must always end with a status
                current.status = "failed"
                message = str(exc) if isinstance(exc, ValueError) else "Run failed; check server logs"
                yield send("system", "error", {"message": message})

    return StreamingResponse(events(), media_type="text/event-stream")


@router.get("/projects/{project_id}/runs")
def history(project_id: int):
    with SessionLocal() as db:
        rows = db.scalars(select(models.Run).where(models.Run.project_id == project_id)
                          .order_by(models.Run.id.desc()))
        return [{"id": r.id, "status": r.status, "created_at": r.created_at} for r in rows]


@router.get("/runs/{run_id}/report")
def download(run_id: int):
    with SessionLocal() as db:
        row = db.get(models.Run, run_id)
        if not row or not row.report:
            raise HTTPException(404, "Report not found")
        return PlainTextResponse(row.report, media_type="text/markdown",
            headers={"Content-Disposition": f'attachment; filename="report-{run_id}.md"'})
