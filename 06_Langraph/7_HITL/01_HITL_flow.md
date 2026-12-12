# HITL Stock Buying: Code Flow

## 1. Execution order (top to bottom)

| # | What runs | Purpose |
|---|-----------|---------|
| 1 | `load_dotenv()` and set `GROQ_API_KEY` | Load the API key |
| 2 | `class State` | Graph state: a list of messages (`add_messages` appends rather than overwrites) |
| 3 | `@tool get_stock_price` | Looks up the price in a dict |
| 4 | `@tool buy_stocks` | Calls `interrupt()` to pause for human approval |
| 5 | `init_chat_model(...).bind_tools(tools)` | LLM that can call the tools |
| 6 | `chatbot_node` | Calls the LLM with the message history |
| 7 | `MemorySaver()` and `StateGraph` build, then `compile()` | Wires the graph. The checkpointer is what makes pause/resume possible |
| 8 | `config = {thread_id}` | Identifies the saved conversation |
| 9 | **Step 1** `graph.invoke(...)` | Price query |
| 10 | **Step 2** `graph.invoke(...)` | Buy request, which **pauses** at `interrupt` |
| 11 | `input()` | Human decides confirm/edit/cancel |
| 12 | **Step 3** `graph.invoke(Command(resume=...))` | Graph **resumes** and finishes |

## 2. Graph structure

```mermaid
flowchart TD
    A[User message] --> B[chatbot node<br/>LLM decides]
    B -->|needs tool| C[tools node]
    B -->|no tool needed| E[END]
    C -->|get_stock_price| B
    C -->|buy_stocks| D{{interrupt: PAUSE}}
    D -->|Command resume| F[confirm / edit / cancel]
    F --> B
```
## 3. Runtime flow

```mermaid
sequenceDiagram
    actor U as User
    participant G as Graph
    participant L as LLM
    participant T as Tools
    participant M as MemorySaver

    Note over U,M: Step 1: price query
    U->>G: "Price of 10 MSFT?"
    G->>L: messages
    L-->>G: tool_call get_stock_price(MSFT)
    G->>T: run tool
    T-->>G: 200.3
    G->>L: messages + result
    L-->>U: final answer

    Note over U,M: Step 2: buy (PAUSE)
    U->>G: "Buy 10 MSFT"
    G->>L: messages
    L-->>G: tool_call buy_stocks(MSFT, 10, 2003)
    G->>T: run buy_stocks
    T->>T: interrupt({...})
    T-->>M: save state
    G-->>U: __interrupt__ payload

    Note over U,M: Step 3: human decision (RESUME)
    U->>G: Command(resume={action: ...})
    G->>M: load state (same thread_id)
    M-->>T: interrupt() returns the payload
    T-->>G: "You bought..." / "cancelled"
    G->>L: messages + result
    L-->>U: final answer
```

## 4. Key concepts

- **`interrupt(payload)`** pauses the graph and sends `payload` to the caller.
- **`Command(resume=value)`** continues the graph; `value` becomes the return value of `interrupt()`.
- **`thread_id` and `MemorySaver`** let the graph find its saved state again. Without them, resume fails.
- On resume, the paused node **re-runs from its start**, and `interrupt()` returns the resume value instead of pausing.

# How `interrupt()` makes this work

The key is that `interrupt()` **pauses the graph** at that line, and on resume the node **re-runs from the top**, with `interrupt()` returning the human's response instead of pausing.

## Flow

```
1st run:  buy_stocks() starts
            └─ interrupt({...})  → raises GraphInterrupt → execution STOPS
                                   (Payload sent to the client human side --> {prompt,symbol,quantity,total_price }, 
                                   not the LLM, state checkpointed)

   ...human reviews...

2nd run:  Command(resume={"action": "confirm"})
          buy_stocks() starts again from the top
            └─ interrupt({...})  → now RETURNS {"action": "confirm"}
            └─ review = {"action": "confirm"}
            └─ action = review.get("action")  → "confirm"
            └─ if/elif/else runs → returns result
```

So `review.get("action")` **doesn't run in the first pass**. It only executes after you resume.

## Mermaid view

```mermaid
sequenceDiagram
    participant Agent
    participant Tool as buy_stocks
    participant Human
    Agent->>Tool: call(symbol, qty, price)
    Tool->>Tool: interrupt(payload)
    Tool-->>Human: pause, show prompt (checkpoint saved)
    Human->>Agent: Command(resume={"action": "edit", "quantity": 5})
    Agent->>Tool: re-run from top
    Tool->>Tool: interrupt() returns the resume value
    Tool->>Tool: review.get("action") → "edit"
    Tool-->>Agent: "You bought 5 shares..."
```

## Resume example

```python
from langgraph.types import Command

# After the interrupt, resume with the human's decision:
graph.invoke(
    Command(resume={"action": "edit", "quantity": 5, "total_price": 500.0}),
    config={"configurable": {"thread_id": "abc"}},  # same thread_id!
)
```

## Things to remember

- **Checkpointer required** (e.g., `InMemorySaver`), and the **same `thread_id`** must be used on resume.
- **Code before `interrupt()` re-runs** on resume, so keep it side-effect-free (no DB writes or API calls before it).
- The value passed to `resume=` becomes the return value of `interrupt()`, which is why `review` is a dict here.


# Why it's flaky

The error is from the **LLM, not your graph**:

```
tool call validation failed: attempted to call tool 'run_shell_command'
which was not in request.tools
```

The model **hallucinated a tool** (`run_shell_command`) that you never gave it. Groq validates the tool call, rejects it, and raises a 400. LLM output is non-deterministic, so it works on some runs and fails on others.

Your interrupt flow works fine (the second run shows the payload printing correctly).

## Fixes when model hallucinates

**1. Lower the temperature (most effective)**

```python
llm = init_chat_model("groq:qwen/qwen3.8-27b", temperature=0)
```

**2. Add a system prompt that restricts tools**

```python
from langchain_core.messages import SystemMessage

SYSTEM = SystemMessage(
    "You are a stock assistant. Use ONLY get_stock_price and buy_stocks. "
    "Never call any other tool. To buy, call buy_stocks with total_price = price * quantity."
)

def chatbot_node(state: State):
    msg = llm_with_tools.invoke([SYSTEM] + state["messages"])
    return {"messages": [msg]}
```

**3. Retry on tool-call failures**

```python
llm_with_tools = llm.bind_tools(tools).with_retry(stop_after_attempt=3)
```

**4. Switch to a more reliable tool-calling model**

Qwen on Groq is known for this XML-style tool-call format issue. Try a model with better function calling, e.g. `groq:llama-3.3-70b-versatile`.

## Recommended combo

`temperature=0` + system prompt + `with_retry`. If it still fails often, change the model.
