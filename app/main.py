from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .db import Base, engine, get_db
from .models import Document
from .schemas import DocumentCreate, DocumentRead, DocumentUpdate

STUDENT_ID = "bscs23144"

app = FastAPI(title="StudySync API")


@app.middleware("http")
async def add_student_id_header(request: Request, call_next):
    response: Response = await call_next(request)
    response.headers["X-Student-ID"] = STUDENT_ID
    return response


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)
    # Seed a starter document once to make demos quick.
    with Session(engine) as db:
        existing = db.execute(select(Document)).first()
        if existing is None:
            doc = Document(title="Shared Notes", content="Initial content", version=1)
            db.add(doc)
            db.commit()


@app.get("/health")
def healthcheck() -> dict:
    return {"status": "ok"}


@app.post("/documents", response_model=DocumentRead, status_code=status.HTTP_201_CREATED)
def create_document(payload: DocumentCreate, db: Session = Depends(get_db)):
    doc = Document(title=payload.title, content=payload.content, version=1)
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@app.get("/documents/{doc_id}", response_model=DocumentRead)
def get_document(doc_id: int, db: Session = Depends(get_db)):
    doc = db.get(Document, doc_id)
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return doc


@app.put("/documents/{doc_id}", response_model=DocumentRead)
def update_document(doc_id: int, payload: DocumentUpdate, db: Session = Depends(get_db)):
    stmt = (
        update(Document)
        .where(Document.id == doc_id, Document.version == payload.version)
        .values(
            content=payload.content,
            version=Document.version + 1,
            updated_at=datetime.utcnow(),
        )
    )
    result = db.execute(stmt)
    if result.rowcount == 0:
        current = db.get(Document, doc_id)
        if current is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "message": "Version conflict",
                "current_version": current.version,
                "current_content": current.content,
            },
        )
    db.commit()
    updated = db.get(Document, doc_id)
    return updated
