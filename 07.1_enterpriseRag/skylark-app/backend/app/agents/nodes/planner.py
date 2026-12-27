from app.observability import tracer
from app.agents.state import AgentState
from app.generation.llm import chat_completion, PLANNER_MODEL

_PLANNER_PROMPT = """You classify a user's question into exactly one category.
Check these in order — STEP 1 always wins if it applies, even if the
wording also sounds domain-specific:

STEP 1 — is this asking about the user themselves, their own stated
plans/opinions/preferences, or this conversation's own history (what
they said/asked/decided earlier)? If yes, the answer is "general",
always — no uploaded document could ever answer something about what
THIS user personally said or plans to do, no matter how the words
sound. Examples of this case: their name, a plan or decision they
just told you, what they asked previously, their preferences.

STEP 2 — only if STEP 1 doesn't apply: could this be answered by
looking up an uploaded document — policy, procedure, a fact, a number,
a rule, a definition, or anything domain-specific (refunds, baggage,
disruption codes, compensation, or any other subject matter)? This includes bare
topic phrases with no question mark and no verb (e.g. "DX-471",
"baggage policy") — a terse phrase is still "document" if the topic
itself is domain-specific. If genuinely unsure at this step (and STEP 1
didn't already apply), prefer "document".

Otherwise: "general" (greetings, small talk, anything needing no
document lookup).

Examples:
Question: "Hi there"
general

Question: "How long after booking can I cancel for free?"
document

Question: "What is my name?"
general

Question: "baggage policy"
document

Question: "i will go to india i have decided"
general

Question: "What's our refund policy for damaged items?"
document

Question: "What did I just ask about?"
general

Question: "DX-471"
document

Question: "which location i was planning to in my last query"
general

Question: "what did I say my travel plans were"
general

Question: "What do I do for DX-407?"
document

Question: "{query}"

Output ONLY the single word "document" or "general" — nothing else.
"""


def planner_node(state: AgentState) -> dict:
    with tracer.span("planner", input_query=state["query"]) as span:
        raw = chat_completion(
            "You are an intent classifier. Follow the output format exactly.",
            _PLANNER_PROMPT.format(query=state["query"]),
            max_tokens=8,
            model=PLANNER_MODEL,
            temperature=0,  # classification should be deterministic, not
                             # sampled -- same query, same intent, every time
        )
        cleaned = raw.strip().lower()
        # exact match first; substring fallback absorbs trailing
        # punctuation/whitespace or an extra word the model might still
        # emit within the 8-token budget (e.g. "document." or "Document")
        # instead of silently defaulting to "general" for those.
        if cleaned in ("document", "general"):
            intent = cleaned
        elif "document" in cleaned:
            intent = "document"
        elif "general" in cleaned:
            intent = "general"
        else:
            intent = "general"  # fail safe: default to the no-retrieval path

        span.set_attribute("output_intent", intent)
        span.set_attribute("output_raw", raw)

    return {"intent": intent}
