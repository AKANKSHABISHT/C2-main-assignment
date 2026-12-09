
from functools import lru_cache

import chromadb
from sentence_transformers import SentenceTransformer, CrossEncoder

from app.config import CHROMA_DIR, COLLECTION_NAME, TEAM_ACCESS
from app.ingest import ingest_documents


# Local AI models
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
RERANKER_MODEL = "BAAI/bge-reranker-base"


@lru_cache(maxsize=1)
def get_embedding_model():
    return SentenceTransformer(EMBEDDING_MODEL)


@lru_cache(maxsize=1)
def get_reranker():
    return CrossEncoder(RERANKER_MODEL)


@lru_cache(maxsize=1)
def get_collection():
    """Create or connect to the persistent ChromaDB collection."""
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))

    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
        embedding_function=None,
    )


def create_embeddings(texts):
    """Generate normalized embeddings using the local model."""
    model = get_embedding_model()

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=False,
    )

    return embeddings.tolist()



def index_documents():
    """Rebuild the ChromaDB index from the current document chunks."""
    chunks = ingest_documents()
    collection = get_collection()

    # Remove previous chunks so old chunking modes cannot remain.
    existing = collection.get(include=[])
    if existing["ids"]:
        collection.delete(ids=existing["ids"])

    if not chunks:
        print("No documents found to index.")
        return 0

    texts = [chunk["text"] for chunk in chunks]
    metadatas = [chunk["metadata"] for chunk in chunks]

    ids = [
        f"{metadata['doc_id']}_{index}"
        for index, metadata in enumerate(metadatas)
    ]

    embeddings = create_embeddings(texts)

    collection.upsert(
        ids=ids,
        documents=texts,
        metadatas=metadatas,
        embeddings=embeddings,
    )

    print(f"Successfully indexed {len(chunks)} chunks.")
    return len(chunks)


def search_chunks(query, team, k=5):
    """
    Search only documents that the requesting team is allowed to access.
    Apply the team filter inside ChromaDB before returning any text.
    """
    allowed_teams = TEAM_ACCESS.get(team)

    if not allowed_teams:
        raise ValueError("Invalid team.")

    collection = get_collection()

    # Filter is applied inside the database query.
    team_filter = {"team": {"$in": allowed_teams}}

    # Count only documents visible to this team.
    visible_records = collection.get(
        where=team_filter,
        include=["metadatas"],
    )

    visible_count = len(visible_records["ids"])

    if visible_count == 0:
        return []

    query_embedding = create_embeddings([query])[0]

    candidate_count = min(max(k * 4, k), visible_count)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=candidate_count,
        where=team_filter,
        include=["documents", "metadatas", "distances"],
    )

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]

    candidates = []

    for text, metadata in zip(documents, metadatas):
        candidates.append({
            "text": text,
            "metadata": metadata,
        })

    if not candidates:
        return []

    # Rerank only the already-authorized candidates.
    reranker = get_reranker()

    pairs = [
        (query, candidate["text"])
        for candidate in candidates
    ]

    scores = reranker.predict(pairs)

    for candidate, score in zip(candidates, scores):
        candidate["score"] = float(score)

    candidates.sort(
        key=lambda item: item["score"],
        reverse=True,
    )

    return candidates[:k]


if __name__ == "__main__":
    count = index_documents()
    print("Indexed chunk count:", count)