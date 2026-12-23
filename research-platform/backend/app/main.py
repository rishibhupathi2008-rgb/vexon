from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, StringConstraints
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models
from .config import settings
from .db import Base, engine, get_session


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Research Platform", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins,
                   allow_methods=["*"], allow_headers=["*"])
Db = Annotated[Session, Depends(get_session)]


class ProjectIn(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=2000)]


class ProjectOut(ProjectIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


@app.get("/api/health")
def health():
    providers = settings.available_providers()
    return {"status": "ok", "providers": providers, "offline": not providers}


@app.post("/api/projects", response_model=ProjectOut, status_code=201)
def create_project(body: ProjectIn, db: Db):
    project = models.Project(**body.model_dump())
    db.add(project)
    db.commit()
    return project


@app.get("/api/projects", response_model=list[ProjectOut])
def list_projects(db: Db):
    return db.scalars(select(models.Project).order_by(models.Project.id.desc())).all()


@app.get("/api/projects/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, db: Db):
    if project := db.get(models.Project, project_id):
        return project
    raise HTTPException(404, "Project not found")

from .routes import router  # noqa: E402

app.include_router(router)
