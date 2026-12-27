"""
ROLE: dense (vector) search — step 1 of hybrid retrieval.

Embeds the query, runs cosine similarity search in Qdrant
(app.retrieval.vector_store), then hydrates the matching chunk_ids with
their full row (text/source/acl/s3_key) from Postgres. Called by
app.retrieval.hybrid.hybrid_search() alongside keyword_search.py; the two
result lists are merged by fusion.py.
"""
from app.db import get_connection
from app.retrieval.embedding import embed_query
from app.retrieval.vector_store import search_similar


def search(query: str, principals: list[str] | None = None, top_k: int = 3) -> list[dict]:
    """
    principals: the caller's access tags, e.g. ["public", "role:staff"]. A chunk is
    returned only if its acl overlaps with principals (Qdrant payload filter
    via MatchAny — see vector_store.search_similar). Pass None to skip ACL
    filtering entirely (used by CLI test scripts that aren't tied to a
    logged-in user).
    """
    query_vec = embed_query(query)
    hits = search_similar(query_vec, principals=principals, top_k=top_k)
    if not hits:
        return []

    scores = dict(hits)
    chunk_ids = list(scores.keys())

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT c.chunk_id, c.text, c.source, c.acl, d.s3_key
                FROM chunks c
                JOIN documents d ON c.doc_id = d.doc_id
                WHERE c.chunk_id = ANY(%s::uuid[])
                """,
                (chunk_ids,),
            )
            rows = {str(r[0]): r for r in cur.fetchall()}

    results = []
    for chunk_id, score in hits:
        row = rows.get(chunk_id)
        if row is None:
            continue
        results.append(
            {
                "chunk_id": row[0],
                "text": row[1],
                "source": row[2],
                "acl": row[3],
                "s3_key": row[4],
                "similarity": score,
            }
        )
    return results
