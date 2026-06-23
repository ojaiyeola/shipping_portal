from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import Base, engine, get_db, migrate_schema
from db_models import PdfDocument
from highlighter import highlight_pdf
from models import ShippingDocument
from parser import parse_pdf

ALLOWED_CONTENT_TYPES = {"application/pdf", "application/x-pdf"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    migrate_schema()
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Shipping Portal API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PdfSummary(BaseModel):
    id: str
    filename: str
    confidence_score: float



class PdfDetailResponse(BaseModel):
    id: str
    filename: str
    confidence_score: float
    shipping_data: ShippingDocument
    highlighted_pdf_url: str



class PdfUploadResponse(BaseModel):
    id: str
    filename: str
    confidence_score: float
    shipping_data: ShippingDocument
    highlighted_pdf_url: str


class ConfidenceScoreResponse(BaseModel):
    confidence_score: float


def _is_pdf_upload(file: UploadFile) -> bool:
    if file.content_type in ALLOWED_CONTENT_TYPES:
        return True
    filename = (file.filename or "").lower()
    return filename.endswith(".pdf")


def _get_pdf_or_404(pdf_id: str, db: Session) -> PdfDocument:
    document = db.get(PdfDocument, pdf_id)
    if document is None:
        raise HTTPException(status_code=404, detail="PDF not found")
    return document


@app.post("/pdf", response_model=PdfUploadResponse)
async def upload_pdf(
    file: Annotated[UploadFile, File()],
    db: Annotated[Session, Depends(get_db)],
):
    if not _is_pdf_upload(file):
        raise HTTPException(status_code=400, detail="File must be a PDF")

    pdf_bytes = await file.read()
    if not pdf_bytes:
        raise HTTPException(status_code=400, detail="Empty file")
    if not pdf_bytes.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="Invalid PDF content")

    parse_result = parse_pdf(pdf_bytes)
    highlighted_bytes = highlight_pdf(pdf_bytes, parse_result.matches)

    document = PdfDocument(
        filename=file.filename or "document.pdf",
        original_pdf=pdf_bytes,
        highlighted_pdf=highlighted_bytes,
        shipping_data=parse_result.shipping.model_dump_json(),
        confidence_score=parse_result.confidence_score,
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    return PdfUploadResponse(
        id=document.id,
        filename=document.filename,
        confidence_score=document.confidence_score,
        shipping_data=parse_result.shipping,
        highlighted_pdf_url=f"/pdf/{document.id}/highlighted_pdf",
    )


@app.get("/pdf", response_model=list[PdfSummary])
def list_pdfs(db: Annotated[Session, Depends(get_db)]):
    documents = db.query(PdfDocument).order_by(PdfDocument.filename).all()
    return [
        PdfSummary(
            id=doc.id,
            filename=doc.filename,
            confidence_score=doc.confidence_score,
        )
        for doc in documents
    ]


@app.get("/pdf/{pdf_id}", response_model=PdfDetailResponse)
def get_pdf(pdf_id: str, db: Annotated[Session, Depends(get_db)]):
    document = _get_pdf_or_404(pdf_id, db)
    shipping_data = ShippingDocument.model_validate_json(document.shipping_data)

    return PdfDetailResponse(
        id=document.id,
        filename=document.filename,
        confidence_score=document.confidence_score,
        shipping_data=shipping_data,
        highlighted_pdf_url=f"/pdf/{document.id}/highlighted_pdf",
    )


@app.get("/pdf/{pdf_id}/highlighted_pdf")
def get_highlighted_pdf(pdf_id: str, db: Annotated[Session, Depends(get_db)]):
    document = _get_pdf_or_404(pdf_id, db)
    if not document.highlighted_pdf:
        raise HTTPException(status_code=404, detail="Highlighted PDF not available")

    return Response(
        content=document.highlighted_pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="highlighted_{document.filename}"'
        },
    )


@app.get("/pdf/{pdf_id}/confidence_score", response_model=ConfidenceScoreResponse)
def get_confidence_score(pdf_id: str, db: Annotated[Session, Depends(get_db)]):
    document = _get_pdf_or_404(pdf_id, db)
    return ConfidenceScoreResponse(confidence_score=document.confidence_score)
