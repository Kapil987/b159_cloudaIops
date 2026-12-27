"""
LangSmith tracing. `tracer.span(name, **inputs)` opens one step of a trace:

    with tracer.span("planner", input_query=q) as span:
        span.set_attribute("output_intent", intent)

Names starting with "output_" become outputs, everything else becomes metadata.
Without LANGSMITH_TRACING=true nothing is sent and the app works as normal.
"""
import logging
from contextlib import contextmanager

from langsmith import Client, trace

logger = logging.getLogger(__name__)


class _Span:
    def __init__(self, run):
        self._run = run
        self.trace_id = str(run.id)

    def set_attribute(self, key: str, value) -> None:
        if key.startswith("output_"):
            self._run.add_outputs({key.removeprefix("output_"): value})
        else:
            self._run.add_metadata({key: value})


class _Tracer:
    @contextmanager
    def span(self, name: str, **inputs):
        clean = {k.removeprefix("input_"): v for k, v in inputs.items()}
        with trace(name=name, inputs=clean) as run:
            yield _Span(run)

    def score(self, trace_id: str, name: str, value: float, comment: str | None = None) -> None:
        """Attach a thumbs up or down to an answer that was given earlier."""
        try:
            Client().create_feedback(run_id=trace_id, key=name, score=value, comment=comment)
        except Exception:
            logger.exception("Could not send feedback to LangSmith")


tracer = _Tracer()
