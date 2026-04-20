from pathlib import Path
from typing import Iterable, List, Sequence

import chromadb

from qa_llm.rag.schemas import Chunk

BASE_DIR = Path(__file__).resolve().parents[3]
DB_PATH = BASE_DIR / "project_data" / "vector_db" / "chroma"


class VectorStore:
    COLLECTION_NAME = "qa_documents"

    def __init__(self) -> None:
        self.client = chromadb.PersistentClient(path=str(DB_PATH))
        self.collection = self.client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def add(self, chunks: List[Chunk], embeddings, session_id: str) -> int:
        if not chunks:
            return 0

        if not session_id:
            raise ValueError("session_id is required for vector store add")

        self._validate_chunks(chunks)
        embedding_lists = self._validate_embeddings(chunks, embeddings)

        source_file_path = chunks[0].source_file_path
        file_hash = chunks[0].file_hash

        if self.is_up_to_date(source_file_path, file_hash, session_id=session_id):
            return 0

        existing_ids = self._get_all_ids_by_source_file_path(source_file_path, session_id=session_id)

        new_ids = {f"{session_id}:{chunk.chunk_id}" for chunk in chunks}
        orphan_ids = existing_ids - new_ids

        if orphan_ids:
            self.collection.delete(ids=list(orphan_ids))
        
        where = self._build_where(source_file_path=source_file_path, session_id=session_id)
        self.collection.delete(where=where)


        documents = [chunk.chunk_text for chunk in chunks]

        metadatas = []
        for chunk in chunks:
            base_meta = self._build_metadata(chunk)
            base_meta.update({"session_id": session_id})
            metadatas.append(base_meta)

        ids = [f"{session_id}:{chunk.chunk_id}" for chunk in chunks]

        try:
            self.collection.add(
                documents=documents,
                embeddings=embedding_lists,
                metadatas=metadatas,
                ids=ids,
            )
        except Exception as exc:
            raise RuntimeError(f"[VectorStore] upsert 실패: {exc}") from exc

        return len(chunks)

    def _get_all_ids_by_source_file_path(self, source_file_path: str, session_id: str | None = None) -> set:
        all_ids = set()
        offset = 0
        batch_size = 1000

        where = self._build_where(source_file_path=source_file_path, session_id=session_id)

        while True:
            result = self.collection.get(
                where=where,
                limit=batch_size,
                offset=offset,
                include=[],
            )

            ids = result.get("ids", [])
            if not ids:
                break

            all_ids.update(ids)

            if len(ids) < batch_size:
                break

            offset += batch_size

        return all_ids

    def delete_by_source_file_path(self, source_file_path: str, session_id: str | None = None) -> None:
        if not source_file_path:
            raise ValueError("source_file_path는 비어 있을 수 없습니다.")

        where = self._build_where(source_file_path=source_file_path, session_id=session_id)
        self.collection.delete(where=where)

    def get_by_source_file_path(
        self,
        source_file_path: str,
        limit: int = 1000,
        session_id: str | None = None,
    ) -> dict:
        if not source_file_path:
            raise ValueError("source_file_path는 비어 있을 수 없습니다.")

        where = self._build_where(source_file_path=source_file_path, session_id=session_id)

        return self.collection.get(
            where=where,
            limit=limit,
            include=["documents", "metadatas"],
        )

    def exists_by_source_file_path(self, source_file_path: str, session_id: str | None = None) -> bool:
        result = self.get_by_source_file_path(source_file_path, limit=1, session_id=session_id)
        return len(result.get("ids", [])) > 0

    def is_up_to_date(self, source_file_path: str, file_hash: str, session_id: str | None = None) -> bool:
        result = self.get_by_source_file_path(source_file_path, limit=1, session_id=session_id)
        metadatas = result.get("metadatas", [])

        if not metadatas:
            return False

        return metadatas[0].get("file_hash") == file_hash

    @staticmethod
    def _build_where(source_file_path: str | None, session_id: str | None) -> dict | None:
        conditions = []
        if source_file_path:
            conditions.append({"source_file_path": {"$eq": source_file_path}})
        if session_id:
            conditions.append({"session_id": {"$eq": session_id}})

        if len(conditions) == 0:
            return None
        if len(conditions) == 1:
            return conditions[0]          
        return {"$and": conditions}      

    def _validate_chunks(self, chunks: List[Chunk]) -> None:
        if not chunks:
            raise ValueError("chunks가 비어 있습니다.")

        source_file_paths = {chunk.source_file_path for chunk in chunks}
        if len(source_file_paths) != 1:
            raise ValueError("동일 파일 chunk만 전달해야 합니다.")

        chunk_ids = [chunk.chunk_id for chunk in chunks]
        if len(chunk_ids) != len(set(chunk_ids)):
            raise ValueError("중복 chunk_id 존재")

        for idx, chunk in enumerate(chunks):
            if not chunk.chunk_id:
                raise ValueError(f"chunks[{idx}].chunk_id가 비어 있습니다.")
            if not chunk.chunk_text or not chunk.chunk_text.strip():
                raise ValueError(f"chunks[{idx}].chunk_text가 비어 있습니다.")

    def _validate_embeddings(
        self,
        chunks: List[Chunk],
        embeddings: Sequence[Sequence[float]],
    ) -> List[List[float]]:
        if embeddings is None:
            raise ValueError("embeddings는 None일 수 없습니다.")

        if len(chunks) != len(embeddings):
            raise ValueError(
                f"chunks({len(chunks)})와 embeddings({len(embeddings)}) 개수가 다릅니다."
            )

        embedding_lists: List[List[float]] = []

        for idx, emb in enumerate(embeddings):
            if emb is None:
                raise ValueError(f"embeddings[{idx}]가 None입니다.")
            if not isinstance(emb, Iterable):
                raise TypeError(f"embeddings[{idx}]는 iterable이어야 합니다.")

            emb_list = list(emb)

            if not emb_list:
                raise ValueError(f"embeddings[{idx}]가 비어 있습니다.")

            for value in emb_list:
                if not isinstance(value, (float, int)):
                    raise TypeError(
                        f"embeddings[{idx}]에 숫자가 아닌 값이 포함되어 있습니다: {type(value)}"
                    )

            embedding_lists.append(emb_list)

        dim = len(embedding_lists[0])
        for idx, emb in enumerate(embedding_lists[1:], start=1):
            if len(emb) != dim:
                raise ValueError(
                    f"embeddings[{idx}] 차원({len(emb)})이 기준 차원({dim})과 다릅니다."
                )

        return embedding_lists

    def _build_metadata(self, chunk: Chunk) -> dict:

        if not chunk.document_id:
            raise ValueError("document_id 없는 chunk는 저장할 수 없습니다")

        return {
            "document_id": chunk.document_id,
            "source_file_name": chunk.source_file_name,
            "source_file_path": chunk.source_file_path,
            "source_file_type": chunk.source_file_type or "",
            "file_hash": chunk.file_hash or "",
            "chunk_index": chunk.chunk_index,
            "page_no": chunk.page_no if chunk.page_no is not None else -1,
            "sheet_name": chunk.sheet_name or "",
            "heading": chunk.heading or "",
        }

    def query(
        self,
        query_embedding: list[float],
        top_k: int = 3,
    ) -> dict:
        return self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "distances", "metadatas"],
        )
