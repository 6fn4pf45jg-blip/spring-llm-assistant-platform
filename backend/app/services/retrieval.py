import json
import re
from pathlib import Path

from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient, models

from ..core.config import COLLECTION_NAME, EMBEDDING_MODEL, FAQ_PATH, QDRANT_PATH, QDRANT_URL


def tokenize(text: str) -> list[str]:
    """Split text into lowercase word tokens."""
    return re.findall(r"\w+", text.lower())


class HybridRetriever:
    """Dense E5 search + sparse BM25 + Reciprocal Rank Fusion."""

    def __init__(self):
        self.encoder = SentenceTransformer(EMBEDDING_MODEL)
        if QDRANT_URL:
            self.client = QdrantClient(url=QDRANT_URL)
        else:
            Path(QDRANT_PATH).parent.mkdir(parents=True, exist_ok=True)
            self.client = QdrantClient(path=QDRANT_PATH)
        self.documents = []
        self.bm25 = None
        self._restore_documents()

    def _restore_documents(self) -> None:
        if not self.client.collection_exists(COLLECTION_NAME):
            return
        records, _ = self.client.scroll(
            collection_name=COLLECTION_NAME,
            limit=10000,
            with_payload=True,
        )
        self.documents = [
            {
                "id": point.payload["document_id"],
                "source": point.payload["source"],
                "text": point.payload["text"],
            }
            for point in records
        ]
        if self.documents:
            self.bm25 = BM25Okapi([tokenize(doc["text"]) for doc in self.documents])

    def _load_bm25(self):
        if self.documents:
            self.bm25 = BM25Okapi([tokenize(doc["text"]) for doc in self.documents])
            return
        with open(FAQ_PATH, encoding="utf-8") as file:
            self.documents = json.load(file)
        self.bm25 = BM25Okapi([tokenize(doc["text"]) for doc in self.documents])

    def index_json(self, path: str | None = None) -> int:
        path = path or str(FAQ_PATH)
        with open(path, encoding="utf-8") as file:
            documents = json.load(file)
        return self.index_documents(documents)

    def index_documents(self, documents: list[dict]) -> int:
        self.documents = documents
        if not self.documents:
            if self.client.collection_exists(COLLECTION_NAME):
                self.client.delete_collection(COLLECTION_NAME)
            self.bm25 = None
            return 0

        passages = ["passage: " + doc["text"] for doc in self.documents]
        vectors = self.encoder.encode(passages, normalize_embeddings=True)
        vector_size = int(vectors.shape[1])

        if self.client.collection_exists(COLLECTION_NAME):
            self.client.delete_collection(COLLECTION_NAME)

        self.client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=vector_size,
                distance=models.Distance.COSINE,
            ),
        )

        points = [
            models.PointStruct(
                id=index + 1,
                vector=vector.tolist(),
                payload={
                    "document_id": str(doc["id"]),
                    "source": doc["source"],
                    "text": doc["text"],
                },
            )
            for index, (doc, vector) in enumerate(zip(self.documents, vectors))
        ]
        self.client.upsert(collection_name=COLLECTION_NAME, points=points)
        self.bm25 = BM25Okapi([tokenize(doc["text"]) for doc in self.documents])
        return len(points)

    def collection_count(self) -> int:
        if not self.client.collection_exists(COLLECTION_NAME):
            return 0
        return int(self.client.count(collection_name=COLLECTION_NAME).count)

    def qdrant_ready(self) -> bool:
        self.client.get_collections()
        return True

    def semantic_search(self, query: str, top_k: int = 5) -> list[dict]:
        query_vector = self.encoder.encode(
            "query: " + query,
            normalize_embeddings=True,
        ).tolist()
        points = self.client.query_points(
            collection_name=COLLECTION_NAME,
            query=query_vector,
            limit=top_k,
            with_payload=True,
        ).points
        return [
            {
                "document_id": point.payload["document_id"],
                "source": point.payload["source"],
                "text": point.payload["text"],
                "score": float(point.score),
            }
            for point in points
        ]

    def keyword_search(self, query: str, top_k: int = 5) -> list[dict]:
        if self.bm25 is None:
            self._load_bm25()
        scores = self.bm25.get_scores(tokenize(query))
        indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        output = []
        for index in indices[:top_k]:
            if scores[index] <= 0:
                continue
            doc = self.documents[index]
            output.append({
                "document_id": str(doc["id"]),
                "source": doc["source"],
                "text": doc["text"],
                "score": float(scores[index]),
            })
        return output

    @staticmethod
    def reciprocal_rank_fusion(
        semantic: list[dict], keyword: list[dict], rrf_k: int = 60
    ) -> list[dict]:
        fused_scores = {}
        documents = {}
        for result_list in (semantic, keyword):
            for rank, doc in enumerate(result_list, start=1):
                doc_id = doc["document_id"]
                fused_scores[doc_id] = fused_scores.get(doc_id, 0.0) + 1 / (rrf_k + rank)
                documents[doc_id] = doc
        ranked = sorted(fused_scores.items(), key=lambda item: item[1], reverse=True)
        return [
            {**documents[doc_id], "rrf_score": score}
            for doc_id, score in ranked
        ]

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        semantic = self.semantic_search(query, top_k)
        keyword = self.keyword_search(query, top_k)
        return self.reciprocal_rank_fusion(semantic, keyword)[:top_k]
