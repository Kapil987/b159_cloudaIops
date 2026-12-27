"""
Shared tracing helper for all exercises in this folder — given to you
complete, not a TODO. This is a slightly trimmed copy of the exact
pattern `38_rag_selfhosted_stack/app/observability.py` uses in the
capstone project; the exercises practice CALLING this shape (span
nesting, output_-prefix routing, scoring a past trace), not
reimplementing it.

Built on Langfuse Python SDK v3's `start_as_current_observation`, which
nests spans automatically via its own context-manager machinery — as
long as you open a child span with a `with` block INSIDE an already-open
parent span's `with` block, Langfuse links them into one trace tree with
no manual parent-ID passing needed.

Read this file once, then treat it as a library: `from tracer import
tracer`.
"""
from contextlib import contextmanager

from langfuse import get_client

_client = get_client()


class _SpanHandle:
    """set_attribute() routes anything named `output_*` into Langfuse's
    dedicated `output` field (what the dashboard shows prominently for
    each span) and everything else into a generic `metadata` dict. This
    is what makes traces skimmable later — output vs. incidental context
    are visually separated in the UI instead of dumped into one blob."""

    def __init__(self, langfuse_span):
        self._langfuse_span = langfuse_span
        self._output: dict = {}
        self._metadata: dict = {}
        # Exposed so callers can persist it and, in a LATER/separate
        # call, attach a score to this exact trace by ID — see
        # tracer.score() below and ex3.
        self.trace_id = langfuse_span.trace_id

    def set_attribute(self, key: str, value) -> None:
        if key.startswith("output_"):
            self._output[key[len("output_"):]] = value
            self._langfuse_span.update(output=self._output)
        else:
            self._metadata[key] = value
            self._langfuse_span.update(metadata=self._metadata)


class _Tracer:
    @contextmanager
    def span(self, name: str, **input_attrs):
        """Open a span. Call this again with a nested `with` block
        INSIDE this one to create a child span — no parent_id argument
        needed, Langfuse's SDK tracks the currently-open span itself."""
        with _client.start_as_current_observation(name=name, input=input_attrs) as langfuse_span:
            yield _SpanHandle(langfuse_span)

    def score(self, trace_id: str, name: str, value: float, comment: str | None = None) -> None:
        """Attach a score to an ALREADY-COMPLETED trace, looked up purely
        by trace_id — no span/context object needed. This is what lets a
        totally separate later request (e.g. a user clicking thumbs-down
        on an old answer) rate a trace it didn't create."""
        _client.create_score(trace_id=trace_id, name=name, value=value, comment=comment, data_type="NUMERIC")

    def flush(self) -> None:
        """Langfuse batches and sends spans in the background. Call this
        before a short-lived script exits, so you don't lose the last
        batch — a long-running server (like the capstone's FastAPI app)
        doesn't need this since the SDK keeps flushing on its own."""
        _client.flush()


tracer = _Tracer()
