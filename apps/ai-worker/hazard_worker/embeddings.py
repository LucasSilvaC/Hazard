import numpy as np

from hazard_worker.provider import ProviderError


class OllamaEmbeddings:
    def __init__(self, transport, model, digest, chunk_size=400, overlap=80):
        if not 1 <= chunk_size <= 400 or not 0 <= overlap < chunk_size:
            raise ValueError("Invalid embedding chunk configuration")
        self.transport = transport
        self.model = model
        self.metadata = {"provider": "ollama", "model": model, "digest": digest,
                         "chunk_size": chunk_size, "overlap": overlap,
                         "pooling": "mean_normalized_chunks_l2", "truncate": False}

    def embed(self, texts):
        if not texts or any(not isinstance(text, str) or not text.strip() for text in texts):
            raise ValueError("Embedding inputs must be nonempty narratives")
        self.transport.verify_model(self.model, self.metadata["digest"])
        pooled = []
        for text in texts:
            chunks = []
            start = 0
            while start < len(text):
                chunks.append(text[start:start + self.metadata["chunk_size"]])
                if start + self.metadata["chunk_size"] >= len(text):
                    break
                start += self.metadata["chunk_size"] - self.metadata["overlap"]
            response = self.transport.request("/api/embed", {
                "model": self.model, "input": chunks, "truncate": False, "keep_alive": "30m"})
            vectors = np.asarray(response.get("embeddings"), dtype=np.float64)
            if (vectors.ndim != 2 or vectors.shape[0] != len(chunks) or vectors.shape[1] < 1
                    or not np.isfinite(vectors).all() or np.any(np.linalg.norm(vectors, axis=1) == 0)):
                raise ProviderError("invalid_embedding_response")
            normalized = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
            pooled.append(np.mean(normalized, axis=0))
        embeddings = np.asarray(pooled)
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        if np.any(norms == 0):
            raise ProviderError("zero_embedding")
        self.transport.verify_model(self.model, self.metadata["digest"])
        return embeddings / norms
