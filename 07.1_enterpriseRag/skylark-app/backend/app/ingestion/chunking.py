import re

import numpy as np


def chunk_text(text: str, chunk_size: int = 500) -> list[str]:
    """Split by paragraphs, grouping consecutive paragraphs up to chunk_size chars."""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

    chunks: list[str] = []
    current = ""
    for p in paragraphs:
        if current and len(current) + len(p) > chunk_size:
            chunks.append(current.strip())
            current = p
        else:
            current = f"{current}\n\n{p}" if current else p

    if current.strip():
        chunks.append(current.strip())

    return chunks


_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


def _split_sentences(text: str) -> list[str]:
    # Split paragraphs first so sentence boundaries never merge across them,
    # then split each paragraph into sentences on '. '/'! '/'? '.
    sentences = []
    for paragraph in text.split("\n\n"):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        sentences.extend(s.strip() for s in _SENTENCE_SPLIT_RE.split(paragraph) if s.strip())
    return sentences


def semantic_chunk_text(
    text: str,
    similarity_threshold: float = 0.5,
    max_chunk_chars: int = 1500,
) -> list[str]:
    """
    Embedding-based chunking: split into sentences, embed each, and cut a
    new chunk boundary wherever similarity between consecutive sentences
    drops below similarity_threshold (a topic shift) — instead of
    chunk_text's fixed byte-size cutoff. Falls back to chunk_text if
    there are too few sentences to compare.
    """
    from app.retrieval.embedding import embed_texts  # local import avoids a
    # module-level dependency on the embedding model for callers that only
    # use the plain chunk_text() splitter above.

    sentences = _split_sentences(text)
    if len(sentences) < 3:
        return chunk_text(text, chunk_size=max_chunk_chars)

    vectors = np.array(embed_texts(sentences))
    norms = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    # cosine similarity between each sentence and the one right after it
    similarities = np.sum(norms[:-1] * norms[1:], axis=1)

    chunks: list[str] = []
    current = sentences[0]
    for i, sim in enumerate(similarities):
        next_sentence = sentences[i + 1]
        breaks_here = sim < similarity_threshold or len(current) + len(next_sentence) > max_chunk_chars
        if breaks_here:
            chunks.append(current.strip())
            current = next_sentence
        else:
            current = f"{current} {next_sentence}"

    if current.strip():
        chunks.append(current.strip())

    return chunks
