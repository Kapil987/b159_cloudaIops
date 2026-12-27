"""
ROLE: BM25-style keyword search — step 2 of hybrid retrieval.

Postgres full-text search (ts_rank / plainto_tsquery) against
chunks.text_search. Catches exact keyword/code matches that dense
embeddings can miss (e.g. error codes, identifiers). Called by
app.retrieval.hybrid.hybrid_search() alongside search.py (dense); the two
result lists are merged by fusion.py.
"""
from app.db import get_connection


def keyword_search(query: str, principals: list[str] | None = None, top_k: int = 15) -> list[dict]:
    """
    principals: see app.retrieval.search for the ACL-filtering convention
    this mirrors.
    """
    acl_filter = "AND c.acl && %s" if principals is not None else ""

    params = [query, query]
    if principals is not None:
        params.append(principals)
    params.append(top_k)

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT c.chunk_id, c.text, c.source, c.acl, d.s3_key,
                       ts_rank(c.text_search, plainto_tsquery('english', %s)) AS rank
                FROM chunks c
                JOIN documents d ON c.doc_id = d.doc_id
                WHERE c.status = 'active'
                  AND c.text_search @@ plainto_tsquery('english', %s)
                  {acl_filter}
                ORDER BY rank DESC
                LIMIT %s
                """,
                params,
            )
            rows = cur.fetchall()

    return [
        {"chunk_id": r[0], "text": r[1], "source": r[2], "acl": r[3], "s3_key": r[4], "rank": r[5]}
        for r in rows
    ]
