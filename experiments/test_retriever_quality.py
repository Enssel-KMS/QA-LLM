import sys
import logging

# 프로젝트 src 경로 추가
sys.path.insert(0, "src")

from qa_llm.rag.document_loader import DocumentLoader
from qa_llm.rag.chunker import Chunker
from qa_llm.rag.embedding import Embedder
from qa_llm.rag.vector_store import VectorStore
from qa_llm.rag.retriever import Retriever

import shutil
shutil.rmtree("project_data/vector_db/chroma", ignore_errors=True)

logging.basicConfig(level=logging.INFO)




def main():
    print("\n=== Retriever Quality Test Start ===\n")

    # 1. 문서 로드
    loader = DocumentLoader()
    docs = loader.load("uploaded_docs/내부 QA 보안 정책 문서 예시.pdf")
    print(f"[1] 문서 로드 완료: {len(docs)}개")

    # 2. 청킹
    chunker = Chunker()
    chunks = chunker.split(docs)
    print(f"[2] 청킹 완료: {len(chunks)}개")
    
    for i, c in enumerate(chunks[:5]):
        print(f"[{i}] {c.chunk_text[:100]}")

    # 3. 임베딩 생성
    embedder = Embedder()
    embedding_results = embedder.encode(chunks)
    embeddings = [r["embedding"] for r in embedding_results]

    print(f"[3] 임베딩 생성 완료: {len(embeddings)}개")

    # 4. Vector DB 저장
    store = VectorStore()
    store.add(chunks, embeddings)
    print("[4] 벡터 DB 저장 완료")


    retriever = Retriever(
    store=store,
    embedder=embedder,
    reranker_model_path="./models/bge-reranker-v2-m3",
    )

    chunks_for_bm25 = [
        {"id": c.chunk_id, "text": c.chunk_text, "metadata": {}}
        for c in chunks
    ]
    retriever.build_bm25(chunks_for_bm25)

    # 6. 테스트 쿼리
    queries = [
        "로그인 실패 몇 번이면 계정이 잠기나요?",
        "계정 잠금 시간은 얼마인가요?",
        "계정 잠금 해제 방법은 무엇인가요?",
        "로그인 시 어떤 정보가 기록되나요?",
        "계정 잠금 상태에서 로그인 시 어떤 일이 발생하나요?",
        "자동 해제 조건은 무엇인가요?",
        "관리자가 계정을 해제하는 방법은 무엇인가요?"
    ]

    # 7. 검색 테스트
    for q in queries:
        print("\n==============================")
        print(f"[QUERY] {q}")

        results = retriever.search(q)

        print(f"[결과 개수] {len(results)}")

        if not results:
            print("❌ 결과 없음")
            continue

        for i, r in enumerate(results, 1):
            print(f"\n[{i}] score={r['score']}")
            print(r["text"][:200])

    print("\n=== Retriever Quality Test End ===\n")


if __name__ == "__main__":
    main()