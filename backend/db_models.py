import uuid

from sqlalchemy import Float, LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class PdfDocument(Base):
    __tablename__ = "pdf_documents"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    original_pdf: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    highlighted_pdf: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    shipping_data: Mapped[str] = mapped_column(String, nullable=False, default="{}")
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
