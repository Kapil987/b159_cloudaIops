"""
Exercise 1 — call a "provider" through the gateway, by alias only.

Scenario: `gateway.py` is running in another terminal
(`uv run uvicorn gateway:app --port 8080 --reload`) and is standing in
for Bifrost. It has its own ALIAS_MAP mapping "bedrock/generation_model"
-> a real Groq model. You are writing APPLICATION code — exactly the
role `38_rag_selfhosted_stack/app/generation/llm.py` plays for real.

The key thing to notice: you're about to use the plain `openai` SDK
(the same package you'd use to call api.openai.com) and the only
difference from a "normal" OpenAI call is `base_url`. You will pass
`model="bedrock/generation_model"` — a made-up alias string, not any
real provider's model ID. Your code has ZERO knowledge that the actual
backend is Groq (in this mock) or Bedrock (in the real project).

Run (with gateway.py already running in another terminal):
    uv run python ex1_call_through_gateway.py
"""
from openai import OpenAI

GATEWAY_URL = "http://localhost:8080/v1"
ALIAS = "bedrock/generation_model"


def ask_through_gateway(question: str) -> str:
    # TODO: construct an OpenAI client pointed at GATEWAY_URL as its
    # base_url. api_key can be any non-empty placeholder string — our
    # mock gateway.py doesn't check it (real Bifrost also often runs
    # with auth disabled locally; see its own config for how to turn
    # auth on).
    client = None  # TODO

    # TODO: call client.chat.completions.create(model=ALIAS, ...) with a
    # single user message containing `question`, and return
    # response.choices[0].message.content.
    raise NotImplementedError


if __name__ == "__main__":
    answer = ask_through_gateway("In one short sentence, what is a load balancer?")
    print(f"Answer: {answer}")


# --- Reflection ---------------------------------------------------------
# 1. You never told this script which real model or provider answered
#    the question. Open gateway.py's ALIAS_MAP and find out. If your app
#    called Groq/Bedrock directly instead of through a gateway, what
#    line(s) of THIS file would you have had to change to switch
#    providers? How many lines did you actually just change (hint: zero)?
# 2. This script would behave identically pointed at real Bifrost
#    instead of gateway.py, or even at api.openai.com with a real model
#    name swapped in for ALIAS. What specifically about the OpenAI SDK's
#    design makes that swap possible without touching this file?
