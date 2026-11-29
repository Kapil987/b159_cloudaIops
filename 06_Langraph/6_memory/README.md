# Chapter 6: memory

**Notebook:** [6_memory.ipynb](../6_memory.ipynb) · **Needs `GROQ_API_KEY`**

**Before this:** [Chapter 5, the tool-calling agent](../5_tool_call_agent/README.md)

## The story

Priya asks the agent for the cost of 20 AMZN and 15 MSFT shares. It looks up both prices and answers. A minute later she says: *"Now add 10 RIL to the previous total."*

Which previous total?

In chapter 5 every `graph.invoke(...)` started from nothing. The agent had no idea there was a "previous". And the agent serves more than one person. Arjun, on the same system, is asking about AAPL. His numbers must never leak into Priya's.

Think of a front desk with a filing cabinet. Each client has a folder, labelled with a name. When the client comes back, the clerk pulls the folder and carries on. The label is the **`thread_id`**. The cabinet is the **checkpointer**.

## What you will learn

- `compile(checkpointer=MemorySaver())` gives the graph a place to save its state after every step.
- `config = {"configurable": {"thread_id": "priya-portfolio"}}` tells the graph which folder to use.
- The same `thread_id` continues the conversation. A different `thread_id` starts a fresh one.
- Without a checkpointer, nothing is saved, and a follow-up like "the previous total" has nothing to refer to.

## Run it

```bash
uv run streamlit run 6_memory/app.py
```

Run from the `06_Langraph` folder, with `GROQ_API_KEY` in your `.env`. Without a key the app tells you so and stops.

## What to watch for

- **Two conversations, side by side**, each labelled with its `thread_id`.
- **The sidebar buttons** are the notebook's own questions. Click them in this order: Priya 1, Arjun 1, Priya 2. Priya 2 asks for "the previous total" and should find hers, not Arjun's.
- **The memory switch.** Turn it off and ask Priya 2 again. The same graph, built without a checkpointer, has no idea what "previous" means.
- **What happened on the last question.** The graph lights up the path taken. A price question loops `chatbot`, `tools`, `chatbot`. A follow-up that needs no tool goes straight from `chatbot` to the end. The steps list shows which messages each node added.
- **Inside the memory.** Open it to see what is saved for the thread: the messages, and how many checkpoints.

## The code, side by side with the notebook

[graph.py](graph.py) is the notebook's code with one change in shape. The notebook builds the graph once, at the top level. Here it sits inside `build_graph(llm, checkpointer=None)`, so the app can build **the same graph twice**, with and without memory, and let you compare.

| Notebook cell | In `graph.py` |
|---|---|
| `State` with `add_messages` | the same |
| the `get_stock_price` tool | the same |
| `init_chat_model(...)` and `bind_tools` | `make_llm()` and the first line of `build_graph` |
| `chatbot`, `ToolNode`, the edges | the same, inside `build_graph` |
| `graph = builder.compile(checkpointer=memory)` | `return builder.compile(checkpointer=checkpointer)` |
| `config1`, `config2` | the `THREADS` dictionary |

The only new idea in the whole file is the checkpointer argument on the last line.

## Good to know

- **Memory is not magic.** The saved messages are sent to the model again on every turn. A long conversation costs more and eventually hits the model's limit.
- **`MemorySaver` lives in the program's memory.** Restart the app and it is gone. Real systems use a checkpointer that stores to a database.
- **A `thread_id` is not a login.** Anyone who knows it can continue that thread. In a real product the server decides which `thread_id` belongs to which signed-in person, the same way `client_id` is decided in the [law firm project](../09_law_firm_contract/README.md).

## Try this

1. Ask Priya 1, then Arjun 1, then Priya 2. Does Priya's answer pick up Arjun's AAPL numbers?
2. Turn memory off and ask Priya 2 again. What does the agent do with "the previous total"?
3. Open **Inside the memory** for each person. How many messages did one price question add? Why more than two?
4. In `graph.py`, give Arjun the same thread id as Priya in `THREADS`, and restart the app. Ask Priya 1, then ask as Arjun: "what is the previous total?" What does he get, and why? (The two columns are only the chat display. The saved memory is what the agent actually reads.)

## The limit you just hit, and what to study next

The agent can now look up prices, loop over tools and remember each person. But today's only tool *reads* a price. A tool that **buys** stock changes the real world, and nobody should let a model do that on its own. What you need is a pause in the middle of the run, where a human can approve, edit or cancel.

**Next: [Chapter 7, human in the loop](../7_HITL/README.md).**
