import chromadb
from sentence_transformers import SentenceTransformer
from typing import List

from rag.chunker import CodeChunk

EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"


class CodebaseEmbedder:
    def __init__(self, persist_dir: str = "./chroma_db"):
        print("Loading embedding model...")

        self.model = SentenceTransformer(EMBEDDING_MODEL_NAME)
        self.client = chromadb.PersistentClient(path=persist_dir)

        self.collection = self.client.get_or_create_collection(
            name="codebase",
            metadata={"hnsw:space": "cosine"},
        )

        print(f"ChromaDB initialized ({self.collection.count()} chunks)")

    def embed_chunks(self, chunks: List[CodeChunk]) -> None:
        if not chunks:
            print("No chunks to embed.")
            return

        print(f"Embedding {len(chunks)} chunk(s)...")

        texts = [chunk.content for chunk in chunks]
        ids = [chunk.chunk_id for chunk in chunks]

        metadatas = [
            {
                "filename": chunk.filename,
                "start_line": chunk.start_line,
                "end_line": chunk.end_line,
                "chunk_type": chunk.chunk_type,
            }
            for chunk in chunks
        ]

        embeddings = self.model.encode(
            texts,
            show_progress_bar=True,
        ).tolist()

        self.collection.upsert(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )

        print(f"Stored {len(chunks)} chunk(s).")

    def query(self, query_text: str, n_results: int = 3) -> List[dict]:
        if self.collection.count() == 0:
            return []

        query_embedding = self.model.encode([query_text]).tolist()

        results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=min(n_results, self.collection.count()),
            include=["documents", "metadatas", "distances"],
        )

        retrieved = []

        for i in range(len(results["ids"][0])):
            retrieved.append(
                {
                    "chunk_id": results["ids"][0][i],
                    "content": results["documents"][0][i],
                    "filename": results["metadatas"][0][i]["filename"],
                    "start_line": results["metadatas"][0][i]["start_line"],
                    "similarity": round(
                        1 - results["distances"][0][i],
                        3,
                    ),
                }
            )

        return retrieved

    def clear(self) -> None:
        self.client.delete_collection("codebase")

        self.collection = self.client.get_or_create_collection(
            name="codebase",
            metadata={"hnsw:space": "cosine"},
        )

        print("ChromaDB cleared.")