import io, csv, re
from typing import List
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import PlainTextResponse, StreamingResponse
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
from .db import Base, engine, SessionLocal
from . import models, schemas
from .llm import generate_tests
import asyncio

app = FastAPI(title="TestGen API", version="1.0.0")

# ----------------- Start of CORS Configuration -----------------
origins = [
    "http://localhost:3000",  # Your frontend's URL
    "http://localhost:8000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# ------------------ End of CORS Configuration ------------------

# create tables on startup
Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ---------- Phase 4 APIs ----------

@app.post("/api/projects", response_model=schemas.ProjectOut)
def create_project(payload: schemas.ProjectCreate, db: Session = Depends(get_db)):
    p = models.Project(name=payload.name, description=payload.description, domain=payload.domain)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p

@app.post("/api/projects/{project_id}/artifacts")
def add_artifact(project_id: int, payload: schemas.ArtifactIn, db: Session = Depends(get_db)):
    proj = db.get(models.Project, project_id)
    if not proj: raise HTTPException(404, "project not found")
    art = models.Artifact(project_id=project_id, type=payload.type, content=payload.content)
    db.add(art); db.commit(); db.refresh(art)
    return {"id": art.id}

@app.post("/api/projects/{project_id}/generate", response_model=schemas.GenResponse)
async def generate(project_id: int, db: Session = Depends(get_db)):
    proj = db.get(models.Project, project_id)
    if not proj: raise HTTPException(404, "project not found")
    arts = db.query(models.Artifact).filter(models.Artifact.project_id == project_id).all()
    if not arts: raise HTTPException(400, "add artifacts first")

    project_dict = {"name": proj.name, "description": proj.description, "domain": proj.domain}
    artifacts = [{"type": a.type, "content": a.content} for a in arts]

    # Use run_in_executor to run the blocking LLM function in a thread pool
    loop = asyncio.get_event_loop()
    data = await loop.run_in_executor(None, generate_tests, project_dict, artifacts)
    #data = generate_tests(project_dict, artifacts)  # validate+retry inside

    # persist
    created_suites: List[models.TestSuite] = []
    for s in data["testsuites"]:
        suite = models.TestSuite(
            project_id=project_id,
            name=s["name"],
            description=s.get("description"),
            extra_metadata=s.get("metadata"),
        )
        db.add(suite)
        db.flush()  # get suite.id

        for tc in s["testcases"]:
            case = models.TestCase(
                testsuite_id=suite.id,
                title=tc["title"],
                steps=tc["steps"],
                expected_result=tc["expected_result"],
                priority=tc["priority"],
                tags=tc.get("tags", []),
                requirement_ids=tc.get("requirement_ids", []),
            )
            db.add(case)
        created_suites.append(suite)

    db.commit()
    # return what model returned (not requerying for brevity)
    return data

@app.get("/api/projects/{project_id}/testsuites")
def list_testsuites(project_id: int, db: Session = Depends(get_db)):
    suites = db.query(models.TestSuite).filter_by(project_id=project_id).all()
    return [
        {"id": s.id, "name": s.name, "description": s.description, "extra_metadata": s.extra_metadata}
        for s in suites
    ]

@app.get("/api/testsuites/{suite_id}/testcases")
def list_testcases(suite_id: int, db: Session = Depends(get_db)):
    cases = db.query(models.TestCase).filter_by(testsuite_id=suite_id).all()
    return [
        {
            "id": c.id,
            "title": c.title,
            "steps": c.steps,
            "expected_result": c.expected_result,
            "priority": c.priority,
            "tags": c.tags,
            "requirement_ids": c.requirement_ids,
        }
        for c in cases
    ]

@app.get("/api/projects/{project_id}/export/csv")
def export_csv(project_id: int, db: Session = Depends(get_db)):
    q = (
        db.query(models.TestCase, models.TestSuite)
        .join(models.TestSuite, models.TestCase.testsuite_id == models.TestSuite.id)
        .filter(models.TestSuite.project_id == project_id)
        .all()
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["suite_id","suite_name","case_id","title","steps","expected_result","priority","tags","requirement_ids"])
    for c, s in q:
        writer.writerow([
            s.id, s.name, c.id, c.title,
            " | ".join(c.steps or []), c.expected_result, c.priority,
            " ".join(c.tags or []), " ".join(c.requirement_ids or [])
        ])
    buf.seek(0)
    return StreamingResponse(iter([buf.getvalue()]),
                             media_type="text/csv",
                             headers={"Content-Disposition": f'attachment; filename="project_{project_id}_testcases.csv"'})

def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9_]+","_", s.lower()).strip("_")

@app.get("/api/projects/{project_id}/export/pytest", response_class=PlainTextResponse)
def export_pytest(project_id: int, db: Session = Depends(get_db)):
    suites = db.query(models.TestSuite).filter_by(project_id=project_id).all()
    if not suites: raise HTTPException(404, "no suites for project")
    lines = ["import pytest\n"]
    for s in suites:
        cases = db.query(models.TestCase).filter_by(testsuite_id=s.id).all()
        for c in cases:
            name = _slug(f"test_{s.name}_{c.title}")[:120]
            lines.append(f"def {name}():")
            for i, step in enumerate(c.steps or [], start=1):
                lines.append(f"    # Step {i}: {step}")
            lines.append(f"    # Expected: {c.expected_result}")
            lines.append(f"    assert True\n")
    return "\n".join(lines)
