# Solutions — Qdrant Basics

## 01_crud_and_bare_search.py

```python
def create_collection() -> None:
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    client.create_collection(
        collection_name=COLLECTION,
        vectors_config=models.VectorParams(size=VECTOR_DIM, distance=models.Distance.COSINE),
    )


def upsert_documents() -> None:
    documents = [
        (1, "The office WiFi password rotates every quarter."),
        (2, "Employees get 20 paid vacation days per year."),
        (3, "Client dinners are reimbursable up to $100 per person."),
        (4, "The parking garage requires a badge for entry."),
        (5, "New hires receive a laptop and a $50 setup budget."),
        (6, "Expense reports must be submitted within 14 days."),
    ]
    points = [
        models.PointStruct(id=doc_id, vector=fake_vector(), payload={"text": text})
        for doc_id, text in documents
    ]
    client.upsert(collection_name=COLLECTION, points=points)


def bare_search() -> None:
    query_vector = fake_vector()
    response = client.query_points(
        collection_name=COLLECTION, query=query_vector, limit=3, with_payload=True
    )
    for point in response.points:
        print(point.id, point.score, point.payload["text"])
```

## 02_acl_filtering.py

```python
def setup_collection() -> None:
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    client.create_collection(
        collection_name=COLLECTION,
        vectors_config=models.VectorParams(size=VECTOR_DIM, distance=models.Distance.COSINE),
    )


def upsert_documents() -> None:
    points = [
        models.PointStruct(id=doc_id, vector=fake_vector(), payload={"text": text, "acl": acl})
        for doc_id, text, acl in DOCUMENTS
    ]
    client.upsert(collection_name=COLLECTION, points=points)


def search_as(principals: list[str], top_k: int = 6) -> list[dict]:
    query_filter = models.Filter(
        must=[models.FieldCondition(key="acl", match=models.MatchAny(any=principals))]
    )
    response = client.query_points(
        collection_name=COLLECTION,
        query=fake_vector(),
        query_filter=query_filter,
        limit=top_k,
        with_payload=True,
    )
    return [{"text": p.payload["text"], "acl": p.payload["acl"]} for p in response.points]
```

Regular employees (`["public"]`) only ever see documents 1, 2, 5. HR
(`["public", "role:hr"]`) additionally sees 3, 4, 6. The eng manager
sees 1, 2, 5, 6 but NOT 3/4 (HR-only).

An empty `principals` list matches nothing — `MatchAny(any=[])` has no
values to overlap with, so every point is excluded. That's arguably
the safe failure mode (deny by default), but it's easy to hit
accidentally if you forget to populate a user's roles. This is exactly
why `vector_store.search_similar` treats `principals=None` (not `[]`)
as the explicit "skip ACL filtering" signal — `None` and `[]` are not
the same thing, and conflating them is a real bug class.

## 03_payload_indexing.py

```python
def build_without_index() -> None:
    if client.collection_exists(COLLECTION_NO_INDEX):
        client.delete_collection(COLLECTION_NO_INDEX)
    client.create_collection(
        collection_name=COLLECTION_NO_INDEX,
        vectors_config=models.VectorParams(size=VECTOR_DIM, distance=models.Distance.COSINE),
    )
    _seed(COLLECTION_NO_INDEX)


def build_with_index() -> None:
    if client.collection_exists(COLLECTION_WITH_INDEX):
        client.delete_collection(COLLECTION_WITH_INDEX)
    client.create_collection(
        collection_name=COLLECTION_WITH_INDEX,
        vectors_config=models.VectorParams(size=VECTOR_DIM, distance=models.Distance.COSINE),
    )
    _seed(COLLECTION_WITH_INDEX)
    client.create_payload_index(
        collection_name=COLLECTION_WITH_INDEX, field_name="acl", field_schema=models.PayloadSchemaType.KEYWORD
    )


def report(collection_name: str) -> None:
    info = client.get_collection(collection_name)
    print(info.payload_schema)
```

The indexed collection's `payload_schema` shows an entry for `"acl"`
with a `data_type`/point count; the unindexed one shows an empty dict.
At 1M points, an unindexed filter means Qdrant must check every
candidate point's payload during the vector search (or scan
everything if the filter is very selective); an indexed field lets
Qdrant jump straight to the set of point IDs matching `acl=X` and
intersect that with the vector search — closer to a database index
lookup than a full scan. Indexing a field you never filter on costs
memory and a little write-time overhead for zero query benefit — that's
why `init_qdrant.py` only indexes `acl` and `status`, not every payload
field. Payload indexes can be added after points already exist — Qdrant
backfills the index over existing data — so it's not an ingestion-order
requirement, just wasted time if skipped and added later on a large
collection.

## 04_shared_id_join.py

```python
def seed() -> list[str]:
    texts = [...]
    chunk_ids = [str(uuid.uuid4()) for _ in texts]

    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    client.create_collection(
        collection_name=COLLECTION,
        vectors_config=models.VectorParams(size=VECTOR_DIM, distance=models.Distance.COSINE),
    )

    points = [
        models.PointStruct(
            id=chunk_id, vector=fake_vector(), payload={"acl": ["public"], "status": "active"}
        )
        for chunk_id in chunk_ids
    ]
    client.upsert(collection_name=COLLECTION, points=points)

    for chunk_id, text in zip(chunk_ids, texts):
        FAKE_POSTGRES[chunk_id] = {"chunk_id": chunk_id, "text": text, "source": "handbook.txt"}

    return chunk_ids


def search_and_hydrate(query_vector: list[float], top_k: int = 3) -> list[dict]:
    response = client.query_points(
        collection_name=COLLECTION, query=query_vector, limit=top_k, with_payload=False
    )
    hits = [(str(p.id), p.score) for p in response.points]

    results = []
    for chunk_id, score in hits:
        row = FAKE_POSTGRES.get(chunk_id)
        if row is None:
            continue
        results.append({**row, "similarity": score})
    return sorted(results, key=lambda r: r["similarity"], reverse=True)
```

If one write succeeds and the other fails, the two databases drift:
either a vector with no matching Postgres row (search returns an ID
that hydrates to nothing — handled here by `row is None: continue`,
same as `search.py`), or a Postgres row nobody can ever retrieve via
vector search. This is the real cost of "no foreign key" — consistency
becomes the application's job (e.g. retry/cleanup logic), not the
database's. Storing full text in Qdrant's payload instead would avoid
the second lookup, but duplicates data across two systems, bloats
vector storage, and still doesn't solve versioning/updates
(`mark_superseded` only touches Qdrant's `status`; the text of record
still lives in Postgres).
