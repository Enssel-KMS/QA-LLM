from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List

import requests

from qa_llm.rag.schemas import Chunk

logger = logging.getLogger(__name__)

_PREFIX_MODELS = {"nomic-embed-text"}


class EmbedderError(Exception):
    pass


class Embedder:
    def __init__(
        self,
        model_name: str = "nomic-embed-text",
        base_url: str = "http://localhost:11434/api/embeddings",
        timeout: int = 60,
        max_workers: int = 8,
        max_retries: int = 3,
        fail_fast: bool = False,
    ):
        self.model_name = model_name
        self.url = base_url
        self.timeout = timeout
        self.max_workers = max_workers
        self.max_retries = max_retries
        self.fail_fast = fail_fast
        self._use_prefix = model_name in _PREFIX_MODELS
        self._session = requests.Session() 

    def _build_prompt(self, text: str, is_query: bool) -> str:
        if not self._use_prefix:
            return text
        return f"{'query' if is_query else 'passage'}: {text}"

    def _embed_one(self, text: str) -> list[float]:
        last_error = None
        for attempt in range(self.max_retries):
            try:
                response = self._session.post(
                    self.url,
                    json={
                        "model": self.model_name,
                        "prompt": text,          
                    },
                    timeout=self.timeout,
                )
                response.raise_for_status()
                result = response.json()
                if "embedding" not in result:
                    raise EmbedderError(f"embedding 키 없음: {result}")
                return result["embedding"]
            except Exception as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    wait = 2 ** attempt          
                    logger.warning(
                        "임베딩 재시도 (%d/%d), %.1fs 후: %s",
                        attempt + 1,
                        self.max_retries,
                        wait,
                        e,
                    )
                    time.sleep(wait)
        raise EmbedderError(f"최종 실패: {last_error}")

    def encode(
        self,
        chunks: List[Chunk],
        *,
        is_query: bool = False,
    ) -> List[Dict[str, Any]]:
        if not chunks:
            return []

        texts = [self._build_prompt(c.chunk_text, is_query) for c in chunks]
        results: List[Dict[str, Any] | None] = [None] * len(chunks)
        failed: List[str] = []

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_meta = {
                executor.submit(self._embed_one, text): (idx, chunk)
                for idx, (text, chunk) in enumerate(zip(texts, chunks))
            }
            for future in as_completed(future_to_meta):
                idx, chunk = future_to_meta[future]
                try:
                    embedding = future.result()
                    results[idx] = {
                        "chunk": chunk,
                        "embedding": embedding,
                    }
                except Exception as e:
                    logger.error(
                        "임베딩 실패 chunk_id=%s: %s",
                        getattr(chunk, "chunk_id", "unknown"),
                        e,
                    )
                    failed.append(getattr(chunk, "chunk_id", "unknown"))
                    if self.fail_fast:
                        executor.shutdown(wait=False, cancel_futures=True)  # ← 추가
                        raise EmbedderError(f"fail_fast: {e}")

        if failed:
            logger.warning("임베딩 실패 %d개: %s", len(failed), failed)

        final_results = [r for r in results if r is not None]
        if not final_results:
            raise EmbedderError("모든 임베딩 실패")

        return final_results


    def embed_query(self, query: str) -> list[float] | None:
        try:
            prompt = self._build_prompt(query, is_query=True)
            return self._embed_one(prompt)
        except Exception as e:
            logger.error("[Embedder] query 임베딩 실패: %s", e)
            return None
