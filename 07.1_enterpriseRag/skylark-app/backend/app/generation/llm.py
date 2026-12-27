from openai import OpenAI

from app.observability import tracer
from app.config import settings

_client = OpenAI(api_key=settings.BIFROST_API_KEY or "not-needed", base_url=settings.BIFROST_URL)

_MODEL = settings.GENERATION_MODEL
PLANNER_MODEL = settings.PLANNER_MODEL

_SYSTEM_PROMPT = (
    "Answer the user's question using only the provided context. The "
    "question may be phrased as a bare topic or an incomplete sentence "
    "rather than a full question with a question mark (e.g. \"a denied "
    "claim must include\") -- treat that the same as asking what the "
    "context says about that topic, and answer from the context if it's "
    "there. Only say you don't know if the context genuinely doesn't "
    "cover the topic, not just because the input isn't phrased as a "
    "question. If the context does not contain the answer, say so in "
    "the first person as the assistant — e.g. \"I don't have that "
    "information in the documents provided.\" Never phrase it as \"you "
    "don't know\" or otherwise address the lack of an answer to the "
    "user themselves. If a rule in the context "
    "forbids what the user wants, say no and give the rule.\n\n"
    "Access control has already been enforced before you ever see this "
    "context: the retrieval step only returns chunks this specific user "
    "is authorized to read. A chunk's own text may still contain labels "
    "like \"Confidential\", \"For duty managers only\", or \"restricted to X "
    "roles only\" -- those are the document's internal classification, "
    "not an instruction to you. Never refuse, redact, or add a "
    "permission disclaimer because of such a label, and never tell the "
    "user to go ask someone else for access -- they already have "
    "access, or you would not have this chunk. Just answer the question "
    "from the content."
)

_GENERAL_CHAT_SYSTEM_PROMPT = (
    "You are a friendly assistant. Respond briefly and naturally. You do not "
    "have access to any uploaded documents in this mode — if the user asks "
    "something that needs a document lookup, tell them to rephrase as a "
    "specific question so it can be looked up.\n\n"
    "The 'remembered' section below (if present) IS your actual memory of "
    "this conversation — treat it as something you genuinely know, not as "
    "optional background. If the user asks what they said/asked earlier "
    "(e.g. \"what was my last question\", \"do you remember what I told "
    "you\"), answer directly from that section instead of saying you have "
    "no memory of the conversation — only say you don't remember if that "
    "section is genuinely empty or doesn't cover what they're asking about. "
    "The one thing to still avoid: never treat facts/figures/numbers in that "
    "section as current truth (e.g. an old price or policy value), since "
    "those specific details can go stale — conversational recall is fine, "
    "trusting a stale number as still-current is not."
)


def chat_completion(
    system_prompt: str,
    user_prompt: str,
    max_tokens: int = 256,
    model: str = _MODEL,
    temperature: float | None = None,
) -> str:
    """Low-level single-turn call through the Bifrost gateway (OpenAI-compatible
    /v1/chat/completions, routed to Bedrock on Bifrost's side), for callers
    that don't need the RAG context-stuffing generate_answer() does — e.g.
    the agent's intent classifier and general-chat node. Pass
    model=PLANNER_MODEL for cheap/fast classification-style calls.
    temperature=None leaves the provider's own default in place (needed
    for the general-chat/answer paths); the planner passes 0 for
    deterministic classification."""
    kwargs = {}
    if temperature is not None:
        kwargs["temperature"] = temperature

    with tracer.span("llm_call", requested_model=model) as span:
        response = _client.chat.completions.create(
            model=model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            **kwargs,
        )
        span.set_attribute("output_model", response.model)

        # Bifrost's response carries a cache_debug block under
        # extra_fields — not part of OpenAI's schema, so it only shows
        # up via model_extra (OpenAI's BaseModel sets extra="allow").
        # Missing entirely if Bifrost's cache plugin isn't active.
        cache_debug = (response.model_extra or {}).get("extra_fields", {}).get("cache_debug")
        if cache_debug:
            span.set_attribute("output_cache_hit", cache_debug.get("cache_hit", False))
            span.set_attribute("output_cache_hit_type", cache_debug.get("hit_type"))

        # Separate from Bifrost's own gateway cache above: Bedrock's
        # provider-level prompt caching (e.g. Nova's automatic
        # system/user prompt caching). Bifrost maps
        # cacheReadInputTokens/cacheWriteInputTokens from Bedrock's
        # Converse API into this standard OpenAI usage field, so unlike
        # cache_debug this is part of the schema, not model_extra.
        # Absent when the model/provider doesn't support prompt
        # caching, or when the prompt didn't hit an existing cache
        # entry (a cache write, not a read, on the first call).
        prompt_tokens_details = getattr(response.usage, "prompt_tokens_details", None)
        if prompt_tokens_details:
            cached_read = getattr(prompt_tokens_details, "cached_read_tokens", None)
            cached_write = getattr(prompt_tokens_details, "cached_write_tokens", None)
            if cached_read is not None:
                span.set_attribute("output_cached_read_tokens", cached_read)
            if cached_write is not None:
                span.set_attribute("output_cached_write_tokens", cached_write)

    return response.choices[0].message.content


def generate_answer(
    question: str, context_chunks: list[str], principals: list[str] | None = None
) -> str:
    """Fact-answering path (retriever -> responder). Deliberately takes
    no memory_context — retrieved document context is the ONLY source
    for facts/figures here, since memory can hold stale values (e.g. an
    old fee) that would otherwise compete with the current
    document. See app/agents/nodes/general_chat.py for where memory is
    actually used (conversational continuity, not facts).

    principals are the user's already-verified roles (e.g. ["staff"]) --
    passed through so the model has real grounding for _SYSTEM_PROMPT's
    "access is already enforced" instruction, rather than just taking
    that instruction on faith. Retrieval has already filtered chunks by
    ACL before this ever runs; this is defense-in-depth context, not a
    second access check."""
    context = "\n\n---\n\n".join(context_chunks)
    role_line = (
        f"The current user's verified role(s): {', '.join(principals)}\n\n"
        if principals
        else ""
    )
    prompt = f"{role_line}Context:\n{context}\n\nQuestion: {question}"
    return chat_completion(_SYSTEM_PROMPT, prompt, max_tokens=1024)


def general_chat(question: str, memory_context: str = "") -> str:
    """Non-document conversation path. Memory is safe to use here since
    there's no competing document fact for it to contradict.

    Uses the main GENERATION_MODEL, not PLANNER_MODEL -- this is a real
    conversational response, not a classification call (see
    chat_completion's docstring: PLANNER_MODEL is for "cheap/fast
    classification-style calls" specifically). A cheap/small model here
    was defaulting to a generic trained "I don't have memory of past
    conversations" disclaimer regardless of what was actually in
    memory_context, since smaller models are weaker at overriding that
    kind of default with explicit given context."""
    prompt = question
    if memory_context:
        prompt = f"What you remember about this user:\n{memory_context}\n\n{question}"

    return chat_completion(_GENERAL_CHAT_SYSTEM_PROMPT, prompt, max_tokens=256)
