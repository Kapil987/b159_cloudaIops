# ex4: Ask for an alias the gateway does not know

Diagrams for `ex4_break_it_unknown_alias.py`.

## Problem we are solving

Someone typos a model setting, `generaton_model` instead of `generation_model`. The app starts failing, and the team has to work out whether the gateway or the provider is at fault.
In this exercise you call one good alias and one typo'd alias, catch `APIStatusError`, and print the status code and message the gateway sent back.
Done when: the good alias answers, and the typo'd one fails with an error that names the unknown alias.

## Good alias vs typo'd alias

The typo'd alias is rejected inside the gateway. In `gateway.py` that is the `ValueError` from `_resolve_and_call`, and no backend call is made for it.

```mermaid
flowchart TB
    S["try_alias(client, alias)"] --> G["gateway ALIAS_MAP lookup"]
    G -->|"bedrock/generation_model found"| B["call real backend"]
    B --> OK["print: Success, answered by response.model"]
    G -->|"bedrock/generaton_model not found"| ERR["gateway raises 'Unknown model alias'"]
    ERR --> E["SDK raises APIStatusError"]
    E --> P["print status_code and message"]
```

The gateway turns the failure into an HTTP error, and the OpenAI SDK raises `APIStatusError`. The printed message is the only clue to where it came from, so it is worth reading.
