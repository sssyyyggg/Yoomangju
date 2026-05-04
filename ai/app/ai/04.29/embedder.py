"""2026-04-29 CLI 프로토타입 임베딩 어댑터."""

import time
from typing import List

from openai import OpenAI
from langchain_core.embeddings import Embeddings

from config import settings


client = OpenAI(
    api_key=settings.OPENAI_API_KEY,
    base_url=settings.OPENAI_BASE_URL,
)


class GmsEmbeddings(Embeddings):
    def __init__(self):
        self.model = settings.OPENAI_EMBEDDING_MODEL
        self.dimensions = settings.OPENAI_EMBEDDING_DIM
        self.batch_size = settings.EMBEDDING_BATCH_SIZE
        self.max_retries = settings.EMBEDDING_MAX_RETRIES

    def embed_documents(self, texts: List[str]):
        all_embeddings = []

        for i in range(0, len(texts), self.batch_size):
            batch = texts[i:i + self.batch_size]

            for attempt in range(self.max_retries):
                try:
                    kwargs = {
                        "model": self.model,
                        "input": batch,
                    }

                    if self.dimensions:
                        kwargs["dimensions"] = self.dimensions

                    res = client.embeddings.create(**kwargs)
                    all_embeddings.extend([d.embedding for d in res.data])
                    break

                except Exception as e:
                    if attempt == self.max_retries - 1:
                        raise e
                    time.sleep(2 ** attempt)

        return all_embeddings

    def embed_query(self, text: str):
        kwargs = {
            "model": self.model,
            "input": [text],
        }

        if self.dimensions:
            kwargs["dimensions"] = self.dimensions

        res = client.embeddings.create(**kwargs)
        return res.data[0].embedding
