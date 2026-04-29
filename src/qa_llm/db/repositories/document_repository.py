from __future__ import annotations

from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from qa_llm.db.models import DocumentORM


class DocumentRepository:
    def __init__(self, db: Session):
        self.db = db

    def upsert(
        self,
        session_id: UUID,
        file_name: str,
        file_path: str,
        file_type: str | None,
        file_hash: str | None,
        upload_status: str = "uploaded",
        ai_enabled: bool = True,
    ) -> DocumentORM:
        normalized_path = Path(file_path).as_posix()

        row = None
        if file_hash:
            row = (
                self.db.query(DocumentORM)
                .filter(
                    DocumentORM.session_id == session_id,
                    DocumentORM.file_hash == file_hash,
                    DocumentORM.is_deleted.is_(False),
                )
                .order_by(DocumentORM.created_at.desc())
                .first()
            )

        if row is None:
            row = (
                self.db.query(DocumentORM)
                .filter(
                    DocumentORM.session_id == session_id,
                    DocumentORM.file_path == normalized_path,
                    DocumentORM.is_deleted.is_(False),
                )
                .first()
            )

        if row is None:
            row = DocumentORM(
                document_id=uuid4(),
                session_id=session_id,
                file_name=file_name,
                file_path=normalized_path,
                file_type=file_type,
                file_hash=file_hash,
                upload_status=upload_status,
                ai_enabled=ai_enabled,
                is_deleted=False,
            )
            self.db.add(row)
            return row

        row.file_name = file_name
        row.file_path = normalized_path
        row.file_type = file_type
        row.file_hash = file_hash
        row.upload_status = upload_status
        row.ai_enabled = ai_enabled
        row.is_deleted = False
        return row

    def update_status(self, session_id: UUID, document_id: UUID, upload_status: str) -> None:
        row = (
            self.db.query(DocumentORM)
            .filter(
                DocumentORM.session_id == session_id,
                DocumentORM.document_id == document_id,
            )
            .first()
        )
        if row is None:
            return
        row.upload_status = upload_status

    def is_deleted(self, session_id: UUID, document_id: UUID) -> bool:
        row = (
            self.db.query(DocumentORM.is_deleted)
            .filter(
                DocumentORM.session_id == session_id,
                DocumentORM.document_id == document_id,
            )
            .first()
        )
        return row is None or bool(row[0])

    def list_by_session(self, session_id: UUID) -> list[DocumentORM]:
        return (
            self.db.query(DocumentORM)
            .filter(
                DocumentORM.session_id == session_id,
                DocumentORM.is_deleted.is_(False),
            )
            .order_by(DocumentORM.created_at.desc())
            .all()
        )

    def set_ai_enabled(self, session_id: UUID, document_id: UUID, ai_enabled: bool) -> DocumentORM | None:
        row = (
            self.db.query(DocumentORM)
            .filter(
                DocumentORM.session_id == session_id,
                DocumentORM.document_id == document_id,
                DocumentORM.is_deleted.is_(False),
            )
            .first()
        )
        if row is None:
            return None
        row.ai_enabled = ai_enabled
        return row

    def soft_delete(self, session_id: UUID, document_id: UUID) -> DocumentORM | None:
        row = (
            self.db.query(DocumentORM)
            .filter(
                DocumentORM.session_id == session_id,
                DocumentORM.document_id == document_id,
                DocumentORM.is_deleted.is_(False),
            )
            .first()
        )
        if row is None:
            return None
        row.is_deleted = True
        return row
