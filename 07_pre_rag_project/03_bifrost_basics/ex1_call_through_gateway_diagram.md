# ex1: Call a model through the gateway by alias

Diagrams for `ex1_call_through_gateway.py`.

## Problem we are solving

A team calls a provider directly, with a real model ID hardcoded in the app. When they want to change provider, every call site has to be edited and redeployed.
In this exercise you point the plain `openai` SDK at the gateway's `base_url` and ask for the alias `bedrock/generation_model`, never a real model name.
Done when: you get an answer back, and your script never named the real model or provider.

## Call path

The only difference from a normal OpenAI call is `base_url`. The gateway looks the alias up in `ALIAS_MAP` and calls the real backend.

```mermaid
sequenceDiagram
    participant App as ex1 script
    participant GW as gateway.py (port 8080)
    participant Backend as Real model (Groq)

    App->>GW: POST /v1/chat/completions, model = "bedrock/generation_model"
    GW->>GW: ALIAS_MAP lookup gives "llama-3.1-8b-instant"
    GW->>Backend: chat completion with the real model name
    Backend-->>GW: answer
    GW-->>App: OpenAI-shaped response
    App->>App: return choices[0].message.content
```

The app only knows the alias and the gateway URL. Changing the real model is a gateway-side edit, not a change to this file.
