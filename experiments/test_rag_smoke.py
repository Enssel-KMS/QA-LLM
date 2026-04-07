import sys
sys.path.insert(0, "src")

from qa_llm.rag.document_loader import DocumentLoader
from qa_llm.rag.chunker import Chunker
from qa_llm.rag.embedding import Embedder
from qa_llm.rag.vector_store import VectorStore
from qa_llm.rag.retriever import Retriever

# 1. 문서 로드
loader = DocumentLoader()
docs = loader.load("uploaded_docs/내부 QA 보안 정책 문서 예시.pdf")
print(f"[1] 문서 로드: {len(docs)}개 섹션")

# 2. 청킹
chunker = Chunker()
chunks = chunker.split(docs)
print(f"[2] 청킹: {len(chunks)}개 chunk")

# 3. 임베딩 + 저장
embedder = Embedder()
store = VectorStore()
embedding_results = embedder.encode(chunks)
embeddings = [r["embedding"] for r in embedding_results]

# 디버그 확인
print(f"[3-debug] embedding 개수: {len(embeddings)}")
print(f"[3-debug] embedding[0] 타입: {type(embeddings[0])}")
print(f"[3-debug] embedding[0][0] 타입: {type(embeddings[0][0])}")
print(f"[3-debug] embedding[0] 앞 3개: {embeddings[0][:3]}")
store.add(chunks, embeddings)
print(f"[3] 임베딩 저장 완료")

# 4. 검색 - 디버그 추가
retriever = Retriever(store=store, embedder=embedder, sim_threshold=0.001)

# store.query() 직접 호출해서 raw 결과 확인
query_embedding = embedder.embed_query("로그인 기능의 테스트케이스")
raw = store.query(query_embedding=query_embedding, top_k=3)
print(f"[4-debug] raw 결과: {raw}")

results = retriever.search("로그인 기능의 테스트케이스")
print(f"[4] 검색 결과: {len(results)}개")