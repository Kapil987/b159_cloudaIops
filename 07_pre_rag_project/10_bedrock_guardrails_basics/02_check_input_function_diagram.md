# 02: Wrap apply_guardrail into check_input()

Diagrams for `02_check_input_function.py`.

## Problem we are solving

The app code that handles a user question does not want to read a nested AWS response. It needs a simple answer: stop here and show this message, or carry on to retrieval. If every caller parses the raw response on its own, each one will do it a little differently.
In this exercise you write `check_input(query)` that calls `apply_guardrail` and returns `(blocked, message)`. It is the same shape as the real project's input gate.
Done when: the five test questions print `ALLOWED` or `BLOCKED`, and blocked ones show the guardrail's message.

## Inside check_input

```mermaid
flowchart TB
    Q["query"] --> C["apply_guardrail with source INPUT"]
    C --> D{"action is GUARDRAIL_INTERVENED?"}
    D -->|yes| J["Join outputs text with a space"]
    J --> E{"text empty?"}
    E -->|yes| G["Use a generic message"]
    E -->|no| M["Use guardrail message"]
    G --> T["return True, message"]
    M --> T
    D -->|no| F["return False, None"]
```

The rich `assessments` data is dropped. The caller only gets a bool and a message.

## How a caller uses it

```mermaid
sequenceDiagram
    participant Main as main()
    participant Check as check_input
    participant Bedrock as Bedrock guardrail

    loop each of 5 TEST_INPUTS
        Main->>Check: text
        Check->>Bedrock: apply_guardrail INPUT
        Bedrock-->>Check: response
        Check-->>Main: blocked, message
        Main->>Main: print ALLOWED or BLOCKED, plus message if blocked
    end
```

In the real app, `blocked=True` means show the message and stop. `blocked=False` means continue to retrieval. There is no try/except here, which is what reflection question 2 asks about.
