import json
import re
from pathlib import Path

from ..core.config import FAQ_PATH, UPLOAD_DIR
from ..infrastructure.store import KnowledgeDocument, SessionLocal


def chunk_text(text: str, size: int = 900, overlap: int = 120) -> list[str]:
    cleaned = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not cleaned:
        return []
    if len(cleaned) <= size:
        return [cleaned]
    chunks = []
    start = 0
    while start < len(cleaned):
        end = min(len(cleaned), start + size)
        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == len(cleaned):
            break
        start = end - overlap
    return chunks


class DocumentParser:
    def parse(self, path: Path, suffix: str) -> str:
        if suffix == ".txt":
            return path.read_text(encoding="utf-8")
        if suffix == ".pdf":
            from pypdf import PdfReader

            reader = PdfReader(str(path))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        if suffix == ".docx":
            from docx import Document

            document = Document(str(path))
            return "\n".join(paragraph.text for paragraph in document.paragraphs)
        raise ValueError(f"Формат {suffix} не поддерживается")


class KnowledgeLibrary:
    def __init__(self, retriever):
        self.retriever = retriever
        self.parser = DocumentParser()
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    def seed_faq(self) -> None:
        session = SessionLocal()
        existing = session.query(KnowledgeDocument).filter_by(source_kind="faq").first()
        if existing:
            session.close()
            return
        documents = json.loads(FAQ_PATH.read_text(encoding="utf-8"))
        grouped: dict[str, list[str]] = {}
        for item in documents:
            grouped.setdefault(item["source"], []).append(item["text"])
        for source, texts in grouped.items():
            session.add(
                KnowledgeDocument(
                    name=source,
                    format="txt",
                    status="ready",
                    chunk_count=len(texts),
                    extracted_text="\n\n".join(texts),
                    path=str(FAQ_PATH),
                    source_kind="faq",
                )
            )
        session.commit()
        session.close()

    def list_documents(self) -> list[dict]:
        session = SessionLocal()
        rows = session.query(KnowledgeDocument).order_by(KnowledgeDocument.id.desc()).all()
        session.close()
        return [self._to_dict(row) for row in rows]

    def get_document(self, document_id: int) -> dict:
        session = SessionLocal()
        row = session.get(KnowledgeDocument, document_id)
        session.close()
        if row is None:
            raise ValueError("Документ не найден")
        return self._to_dict(row, include_text=True)

    def save_upload(self, filename: str, content: bytes) -> dict:
        suffix = Path(filename).suffix.lower()
        if suffix not in {".pdf", ".docx", ".txt"}:
            raise ValueError("Поддерживаются только PDF, DOCX и TXT")
        target = UPLOAD_DIR / filename
        target.write_bytes(content)
        text = self.parser.parse(target, suffix)
        chunks = chunk_text(text)
        session = SessionLocal()
        row = KnowledgeDocument(
            name=filename,
            format=suffix.lstrip("."),
            status="uploaded",
            chunk_count=len(chunks),
            extracted_text=text,
            path=str(target),
            source_kind="upload",
        )
        session.add(row)
        session.commit()
        session.refresh(row)
        payload = self._to_dict(row, include_text=True)
        session.close()
        return payload

    def delete_document(self, document_id: int) -> None:
        session = SessionLocal()
        row = session.get(KnowledgeDocument, document_id)
        if row is None:
            session.close()
            raise ValueError("Документ не найден")
        if row.source_kind != "faq" and row.path:
            path = Path(row.path)
            if path.exists() and path.parent == UPLOAD_DIR:
                path.unlink()
        session.delete(row)
        session.commit()
        session.close()

    def build_chunks(self) -> list[dict]:
        session = SessionLocal()
        rows = session.query(KnowledgeDocument).all()
        session.close()
        chunks = []
        for row in rows:
            parts = chunk_text(row.extracted_text)
            for index, part in enumerate(parts, start=1):
                chunks.append({
                    "id": f"doc-{row.id}-{index}",
                    "source": row.name,
                    "text": part,
                })
        return chunks

    def reindex(self) -> dict:
        chunks = self.build_chunks()
        count = self.retriever.index_documents(chunks)
        session = SessionLocal()
        for row in session.query(KnowledgeDocument).all():
            row.status = "indexed"
            row.chunk_count = len(chunk_text(row.extracted_text))
        session.commit()
        session.close()
        return {"indexed_chunks": count, "documents": len({chunk["source"] for chunk in chunks})}

    @staticmethod
    def _to_dict(row: KnowledgeDocument, include_text: bool = False) -> dict:
        payload = {
            "id": row.id,
            "name": row.name,
            "format": row.format,
            "uploaded_at": row.uploaded_at.isoformat(),
            "status": row.status,
            "chunk_count": row.chunk_count,
            "source_kind": row.source_kind,
        }
        if include_text:
            payload["extracted_text"] = row.extracted_text
        return payload
