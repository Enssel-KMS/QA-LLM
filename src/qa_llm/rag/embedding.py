from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable, Dict, List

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
        timeout: int = 120,
        max_workers: int = 2,
        max_retries: int = 4,
        fail_fast: bool = False,
    ):
        self.model_name = model_name
        self.url = base_url
        self.timeout = timeout
        self.max_workers = max_workers
        self.max_retries = max_retries
        self.fail_fast = fail_fast
        self._use_prefix = model_name in _PREFIX_MODELS

    def _build_prompt(self, text: str, is_query: bool) -> str:
        if not self._use_prefix:
            return text
        return f"{'query' if is_query else 'passage'}: {text}"

    def _raise_if_cancelled(self, should_cancel: Callable[[], bool] | None) -> None:
        if should_cancel and should_cancel():
            raise EmbedderError("Embedding job was cancelled.")

    def _sleep_with_cancel(
        self,
        seconds: float,
        should_cancel: Callable[[], bool] | None,
    ) -> None:
        remaining = seconds
        while remaining > 0:
            self._raise_if_cancelled(should_cancel)
            interval = min(0.2, remaining)
            time.sleep(interval)
            remaining -= interval
        self._raise_if_cancelled(should_cancel)

    def _embed_one(self, text: str, should_cancel: Callable[[], bool] | None = None) -> list[float]:
        last_error = None
        for attempt in range(self.max_retries):
            self._raise_if_cancelled(should_cancel)

            try:
                response = requests.post(
                    self.url,
                    json={
                        "model": self.model_name,
                        "prompt": text,
                    },
                    timeout=self.timeout,
                )
                self._raise_if_cancelled(should_cancel)
                response.raise_for_status()
                result = response.json()
                if "embedding" not in result:
                    raise EmbedderError(f"embedding missing: {result}")
                return result["embedding"]
            except Exception as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    self._raise_if_cancelled(should_cancel)
                    wait = 2 ** attempt
                    logger.warning(
                        "Embedding retry (%d/%d), waiting %.1fs: %s",
                        attempt + 1,
                        self.max_retries,
                        wait,
                        e,
                    )
                    self._sleep_with_cancel(wait, should_cancel)
        raise EmbedderError(f"Final embedding failure: {last_error}")

    def encode(
        self,
        chunks: List[Chunk],
        *,
        is_query: bool = False,
        should_cancel: Callable[[], bool] | None = None,
    ) -> List[Dict[str, Any]]:
        if not chunks:
            return []

        self._raise_if_cancelled(should_cancel)

        texts = [self._build_prompt(c.chunk_text, is_query) for c in chunks]
        results: List[Dict[str, Any] | None] = [None] * len(chunks)
        failed: List[str] = []

        executor = ThreadPoolExecutor(max_workers=self.max_workers)
        shutdown_wait = True
        try:
            future_to_meta = {
                executor.submit(self._embed_one, text, should_cancel): (idx, chunk)
                for idx, (text, chunk) in enumerate(zip(texts, chunks))
            }
            for future in as_completed(future_to_meta):
                if should_cancel and should_cancel():
                    shutdown_wait = False
                    executor.shutdown(wait=False, cancel_futures=True)
                    raise EmbedderError("Embedding job was cancelled.")

                idx, chunk = future_to_meta[future]
                try:
                    embedding = future.result()
                    results[idx] = {
                        "chunk": chunk,
                        "embedding": embedding,
                    }
                except Exception as e:
                    if should_cancel and should_cancel():
                        shutdown_wait = False
                        executor.shutdown(wait=False, cancel_futures=True)
                        raise EmbedderError("Embedding job was cancelled.") from e

                    logger.error(
                        "Embedding failed chunk_id=%s: %s",
                        getattr(chunk, "chunk_id", "unknown"),
                        e,
                    )
                    failed.append(getattr(chunk, "chunk_id", "unknown"))
                    if self.fail_fast:
                        shutdown_wait = False
                        executor.shutdown(wait=False, cancel_futures=True)
                        raise EmbedderError(f"fail_fast: {e}")
        finally:
            executor.shutdown(wait=shutdown_wait, cancel_futures=not shutdown_wait)

        if failed:
            logger.warning("Embedding failed for %d chunks: %s", len(failed), failed)

        final_results = [r for r in results if r is not None]
        if not final_results:
            raise EmbedderError("All embeddings failed.")

        return final_results

    def embed_query(self, query: str) -> list[float] | None:
        try:
            prompt = self._build_prompt(query, is_query=True)
            return self._embed_one(prompt)
        except Exception as e:
            logger.error("[Embedder] query embedding failed: %s", e)
            return None
