"""
Bedrock AgentCore Memory backend — fact/preference/summary extraction
across sessions, NOT a knowledge graph (no entity relationships).

Uses langgraph_checkpoint_aws's AgentCoreMemoryStore (AWS's own
recommended LangChain/LangGraph integration —
docs.aws.amazon.com/bedrock-agentcore/latest/devguide/memory-integrate-lang.html)
instead of calling the data-plane create_event/retrieve_memory_records
boto3 APIs directly.

AgentCoreMemoryStore.search() needs the exact namespace AWS filed the
extracted records under, which depends on each strategy's
namespaceTemplate (by default something like
"/strategy/{memoryStrategyId}/actors/{actorId}/"). _get_templates()
reads those templates once via the control-plane's GetMemory and
recall_memory() fills them in, so any memory resource works without
changing its namespaces first.

AgentCoreMemoryStore.put() requires a LangChain BaseMessage under a
"message" key (see langgraph_checkpoint_aws's _handle_put) — this
module constructs HumanMessage/AIMessage objects purely to satisfy
that interface; the rest of this project has no other LangChain
message-object usage.

settings.AGENTCORE_MEMORY_ID must be a memory resource already created
(via the control-plane CreateMemory call, done once outside the request
path — not implemented here) — if it doesn't exist, calls below fail
and are caught, silently returning empty memory rather than erroring.
"""
import logging
import uuid

import boto3
from langchain_core.messages import AIMessage, HumanMessage
from langgraph_checkpoint_aws import AgentCoreMemoryStore

from app.config import settings

logger = logging.getLogger(__name__)

_store: AgentCoreMemoryStore | None = None
_templates: list[str] | None = None


def _sanitize_id(user_id: str) -> str:
    """AgentCoreMemoryStore's namespace tuple gets joined into AWS's
    actorId/sessionId fields, neither of which allows `|` (confirmed
    via AWS's actorId pattern
    [a-zA-Z0-9][a-zA-Z0-9-_/]*(?::[a-zA-Z0-9-_/]+)*[a-zA-Z0-9-_/]* and
    sessionId pattern [a-zA-Z0-9][a-zA-Z0-9-_]*) — but Auth0's
    auth0_sub is formatted like "auth0|6a6dc0f3aba7f2e4aca9ea3f", which
    every call site here uses directly as user_id. Applied identically
    in recall_memory/save_memory so a user's saved events and later
    recall lookups resolve to the same namespace."""
    return user_id.replace("|", "-")


def _get_store() -> AgentCoreMemoryStore | None:
    global _store
    if _store is not None:
        return _store
    if not settings.AGENTCORE_MEMORY_ID:
        return None
    _store = AgentCoreMemoryStore(memory_id=settings.AGENTCORE_MEMORY_ID, region_name=settings.AWS_REGION)
    return _store


def _get_templates() -> list[str]:
    """Namespace templates of every strategy on the memory resource, with
    {memoryStrategyId} already filled in. Cached after the first
    successful lookup; a failure is not cached, so it is retried on the
    next question."""
    global _templates
    if _templates is None:
        control = boto3.client("bedrock-agentcore-control", region_name=settings.AWS_REGION)
        memory = control.get_memory(memoryId=settings.AGENTCORE_MEMORY_ID)["memory"]
        templates = [
            template.replace("{memoryStrategyId}", strategy["strategyId"])
            for strategy in memory.get("strategies", [])
            for template in strategy.get("namespaceTemplates") or strategy.get("namespaces") or []
        ]
        if not templates:
            logger.warning("AgentCore Memory has no strategies, so nothing can be recalled")
            return []
        _templates = templates
    return _templates


def recall_memory(user_id: str, query: str) -> str:
    """Fetch this user's AgentCore long-term memory records relevant to
    the query. Returns an empty string if AgentCore Memory isn't
    configured or errors out — memory is an enhancement, never a
    blocker for the RAG answer."""
    store = _get_store()
    if store is None:
        return ""

    # save_memory() uses the user id as both actor and session
    actor_id = _sanitize_id(user_id)
    try:
        results = []
        for template in _get_templates():
            namespace = template.replace("{actorId}", actor_id).replace("{sessionId}", actor_id)
            # The store adds the leading "/" itself when it joins the tuple
            found = store.search((namespace.removeprefix("/"),), query=query, limit=5)
            logger.info("AgentCore Memory search(namespace=%s) -> %d record(s)", namespace, len(found))
            results.extend(found)
        return "\n".join(item.value.get("content", "") for item in results)
    except Exception:
        logger.exception("AgentCore Memory search failed (user=%s)", actor_id)
        return ""


def save_memory(user_id: str, question: str, answer: str) -> None:
    """Store this exchange as short-term events; AgentCore Memory
    asynchronously extracts long-term facts/summaries from accumulated
    events per its own configured extraction strategy. Fails silently —
    memory storage never blocks the user from seeing their answer."""
    store = _get_store()
    if store is None:
        return

    namespace = (_sanitize_id(user_id), _sanitize_id(user_id))
    try:
        store.put(namespace, str(uuid.uuid4()), {"message": HumanMessage(content=question)})
        store.put(namespace, str(uuid.uuid4()), {"message": AIMessage(content=answer)})
        logger.info("AgentCore Memory put succeeded (namespace=%s)", namespace)
    except Exception:
        logger.exception("AgentCore Memory put failed (namespace=%s)", namespace)
