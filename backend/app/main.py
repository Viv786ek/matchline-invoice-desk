from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

import httpx
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from .database import CaseRow, Database, DocumentRow, EventRow, utc_now
from .evaluation import run_evaluation
from .fixtures import POLICIES, SAMPLE_INTAKES
from .integrations import public_awards, reference_rate
from .retrieval import Retrieval
from .schemas import Decision, DocumentInput, Intake
from .workflow import PROFILE_TOLERANCE, run_workflow


def event(session, case_id, kind, detail):
    session.add(EventRow(case_id=case_id, kind=kind, detail=detail))


def serialize_case(row):
    return {**row.result, "id": row.id, "status": row.status,
            "created_at": row.created_at.isoformat()}


def create_app(database_url=None):
    db = Database(database_url)
    retrieval = Retrieval(db)
    reports = {}

    @asynccontextmanager
    async def lifespan(app):
        db.initialize()
        with db.sessions() as session:
            if not session.scalars(select(DocumentRow)).first():
                session.add_all([DocumentRow(id=id_, title=title, category=category, body=body)
                                 for id_, title, category, body in POLICIES])
                session.flush()
            retrieval.rebuild(session)
            if not session.scalars(select(CaseRow)).first():
                now = utc_now()
                for i, raw in enumerate(SAMPLE_INTAKES):
                    intake = Intake.model_validate(raw)
                    case_id = f"INV-{1048 - i}"
                    result = run_workflow(session, retrieval, intake, case_id, use_model=False)
                    status = "approved" if i in (2, 4, 7) else result["status"]
                    row = CaseRow(id=case_id, payload=raw, result=result, status=status,
                                  created_at=now - timedelta(hours=i * 5 + 1))
                    session.add(row)
                    session.flush()
                    session.add(EventRow(case_id=case_id, kind="processed",
                        detail="Sample invoice matched and policy evidence retrieved.",
                        created_at=row.created_at))
                    if status == "approved":
                        session.add(EventRow(case_id=case_id, kind="approved",
                            detail="Sample reviewer approved the matching result.",
                            created_at=row.created_at + timedelta(minutes=3)))
            session.commit()
        yield
        db.engine.dispose()

    app = FastAPI(title="Matchline API", version="1.0.0", lifespan=lifespan,
                  description="Invoice exception review and policy evidence workspace.")
    app.state.db = db
    app.state.retrieval = retrieval

    def session_dependency():
        with db.sessions() as session:
            yield session

    @app.get("/health")
    def health():
        return {"status": "ready"}

    @app.get("/api/config")
    def config():
        import os
        return {"profiles": PROFILE_TOLERANCE, "model_enabled": bool(os.getenv("OPENAI_API_KEY")),
                "prompt_version": "explain_v1", "storage": db.engine.dialect.name}

    @app.get("/api/cases")
    def list_cases(session=Depends(session_dependency)):
        rows = session.scalars(select(CaseRow).order_by(CaseRow.created_at.desc())).all()
        return [serialize_case(row) for row in rows]

    @app.get("/api/cases/{case_id}")
    def get_case(case_id: str, session=Depends(session_dependency)):
        row = session.get(CaseRow, case_id)
        if not row:
            raise HTTPException(404, "Case not found")
        return serialize_case(row)

    @app.post("/api/cases", status_code=201)
    def create_case(intake: Intake, session=Depends(session_dependency)):
        if intake.event_id:
            existing = session.scalars(select(CaseRow).where(CaseRow.event_id == intake.event_id)).first()
            if existing:
                if existing.payload != intake.model_dump():
                    raise HTTPException(409, "Event ID was already used for a different intake")
                return serialize_case(existing)
        case_id = "case-" + uuid4().hex[:12]
        result = run_workflow(session, retrieval, intake, case_id)
        row = CaseRow(id=case_id, event_id=intake.event_id, payload=intake.model_dump(),
                      result=result, status=result["status"])
        session.add(row)
        event(session, case_id, "processed", "Invoice matched and policy evidence retrieved.")
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            if intake.event_id:
                existing = session.scalars(select(CaseRow).where(CaseRow.event_id == intake.event_id)).first()
                if existing and existing.payload == intake.model_dump():
                    return serialize_case(existing)
            raise HTTPException(409, "The intake event could not be recorded")
        return serialize_case(row)

    @app.post("/api/cases/{case_id}/decision")
    def decide(case_id: str, decision: Decision, session=Depends(session_dependency)):
        row = session.get(CaseRow, case_id)
        if not row:
            raise HTTPException(404, "Case not found")
        if row.status not in ("needs_review", "ready"):
            raise HTTPException(409, "This case already has a decision")
        row.status = "approved" if decision.decision == "approve" else "rejected"
        detail = decision.note
        if decision.corrected_explanation:
            detail += " | Reviewer correction: " + decision.corrected_explanation
        event(session, case_id, row.status, detail)
        session.commit()
        return serialize_case(row)

    @app.post("/api/cases/{case_id}/rerun")
    def rerun(case_id: str, session=Depends(session_dependency)):
        row = session.get(CaseRow, case_id)
        if not row:
            raise HTTPException(404, "Case not found")
        if row.status not in ("needs_review", "ready"):
            raise HTTPException(409, "Decided cases cannot be rerun")
        row.result = run_workflow(session, retrieval, Intake.model_validate(row.payload), case_id)
        row.status = row.result["status"]
        event(session, case_id, "processed", "Matching workflow rerun.")
        session.commit()
        return serialize_case(row)

    @app.get("/api/documents")
    def documents(session=Depends(session_dependency)):
        return [{"id": r.id, "title": r.title, "category": r.category, "body": r.body}
                for r in session.scalars(select(DocumentRow).order_by(DocumentRow.title))]

    @app.post("/api/documents", status_code=201)
    def add_document(document: DocumentInput, session=Depends(session_dependency)):
        row = DocumentRow(id="doc-" + uuid4().hex[:12], **document.model_dump())
        session.add(row)
        session.flush()
        retrieval.rebuild(session)
        session.commit()
        return {"id": row.id, **document.model_dump()}

    @app.get("/api/events")
    def events(limit: int = Query(50, ge=1, le=200), session=Depends(session_dependency)):
        rows = session.scalars(select(EventRow).order_by(EventRow.created_at.desc()).limit(limit)).all()
        return [{"id": r.id, "case_id": r.case_id, "kind": r.kind, "detail": r.detail,
                 "created_at": r.created_at.isoformat()} for r in rows]

    @app.get("/api/metrics")
    def metrics(session=Depends(session_dependency)):
        rows = session.scalars(select(CaseRow)).all()
        counts = {status: sum(r.status == status for r in rows)
                  for status in ("needs_review", "ready", "approved", "rejected")}
        return {"total": len(rows), "counts": counts,
                "average_ms": round(sum(r.result["timings_ms"]["total"] for r in rows) / max(1, len(rows)), 1),
                "tokens": sum(r.result["tokens"] for r in rows),
                "model_runs": sum(r.result["mode"] == "openai" for r in rows)}

    @app.post("/api/evaluations/run")
    def evaluate(session=Depends(session_dependency)):
        reports["latest"] = run_evaluation(session, retrieval)
        return reports["latest"]

    @app.get("/api/evaluations/latest")
    def latest_evaluation():
        return reports.get("latest")

    @app.get("/api/integrations/reference-rate")
    def rate():
        try:
            return reference_rate()
        except (httpx.HTTPError, KeyError, ValueError):
            raise HTTPException(502, "Reference rate provider is unavailable")

    @app.get("/api/integrations/public-awards")
    def awards():
        try:
            return public_awards()
        except (httpx.HTTPError, KeyError, ValueError):
            raise HTTPException(502, "USAspending is unavailable")

    frontend = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if frontend.exists():
        app.mount("/", StaticFiles(directory=frontend, html=True), name="frontend")
    return app


app = create_app()
