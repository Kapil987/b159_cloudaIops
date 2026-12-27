"""
Exercise 4 — put memory in front of a real LLM call, and compare it
against the "just resend everything" alternative.

Scenario: `38_rag_selfhosted_stack/app/generation/llm.py`'s
`general_chat(question, memory_context)` prepends a short block of
remembered context to the prompt, instead of the conversation's full
raw message history:

    def general_chat(question: str, memory_context: str = "") -> str:
        prompt = question
        if memory_context:
            prompt = f"What you remember about this user:\n{memory_context}\n\n{question}"
        return chat_completion(_GENERAL_CHAT_SYSTEM_PROMPT, prompt, ...)

This exercise builds a miniature version of that loop against
`jsonfile_backend.py` (so memory survives between the two separate runs
below, unlike `dict_backend.py`), using a real Groq call, and puts a
number on why "just re-send the entire chat history every time" doesn't
hold up.

Run this TWICE, as two separate process runs (simulating two separate
user sessions days apart):
    uv run python ex4_memory_vs_resending_history.py
    uv run python ex4_memory_vs_resending_history.py
"""
import os

from dotenv import load_dotenv
from openai import OpenAI

import jsonfile_backend

load_dotenv()

_client = OpenAI(api_key=os.environ["GROQ_API_KEY"], base_url="https://api.groq.com/openai/v1")
_MODEL = "llama-3.1-8b-instant"

USER_ID = "auth0|returning-user-789"

# A pretend FULL raw conversation history, growing every "session" — the
# alternative to memory this exercise argues against. In a real app this
# would be every single message ever exchanged with this user, forever.
_FULL_HISTORY_FILE = os.path.join(os.path.dirname(__file__), "full_history.txt")


def _append_and_read_full_history(new_line: str) -> str:
    # TODO: append new_line (plus a newline) to _FULL_HISTORY_FILE, then
    # read and return the ENTIRE file's contents. This simulates "just
    # keep resending the whole raw transcript" — every run makes the
    # file (and therefore the prompt) longer, forever.
    raise NotImplementedError


def chat_with_memory(question: str) -> str:
    # TODO:
    #   1. Call jsonfile_backend.recall_memory(USER_ID, question) to get
    #      a short memory_context string.
    #   2. Build a prompt: if memory_context is non-empty, prepend
    #      "What you remember about this user:\n{memory_context}\n\n"
    #      before `question` (mirroring general_chat's shape above);
    #      otherwise just use `question` alone.
    #   3. Call _client.chat.completions.create(model=_MODEL, ...) with
    #      that prompt as the user message, return the answer text.
    #   4. Call jsonfile_backend.save_memory(USER_ID, question, answer)
    #      so this turn is available to recall_memory on the NEXT run.
    raise NotImplementedError


if __name__ == "__main__":
    question = "Given what you know about me, remind me what we've talked about."

    memory_prompt_size = len(jsonfile_backend.recall_memory(USER_ID, question))
    full_history_so_far = _append_and_read_full_history(f"User asked: {question}")

    print(f"Memory-based context going into this prompt: {memory_prompt_size} chars")
    print(f"Full-raw-history alternative would send:      {len(full_history_so_far)} chars")

    answer = chat_with_memory(question)
    print(f"\nAnswer: {answer}")

    print(
        "\nRun this file again (a new process, simulating a later session) "
        "and watch BOTH numbers above grow — but at very different rates. "
        "Delete jsonfile_backend.py's memory_data.json and full_history.txt "
        "to reset both back to zero."
    )


# --- Reflection ---------------------------------------------------------
# 1. Why not just re-send the entire raw chat history on every request
#    instead of bothering with a memory service at all? Run this file 5
#    times in a row and compare how fast the two char counts above grow.
#    At what point does resending everything become a real cost (hint:
#    LLM providers bill by input tokens, and every model has a hard
#    context-window ceiling)?
# 2. general_chat's docstring in llm.py explicitly warns memory should
#    NEVER be used as a source of facts/figures, only for "conversational
#    continuity" — see generate_answer()'s comment about why it takes no
#    memory_context at all. Why is that distinction (memory for tone/
#    context vs. documents for facts) necessary? What could go wrong if
#    an old, stale memory fact (e.g. last year's salary band) competed
#    with a freshly retrieved document during answer generation?
# 3. Why bother with a memory SERVICE (Zep/AgentCore, or even this
#    exercise's toy JSON file) instead of a plain Python dict that lives
#    in your API process's memory? You already answered part of this in
#    exercise 1/2 — now extend it: what happens to a plain in-process
#    dict the moment you run TWO instances of the API behind a load
#    balancer, or redeploy the container?
