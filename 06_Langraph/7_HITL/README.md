# Chapter 7: human in the loop

**Script:** [7_HITL.py](../7_HITL.py) (a script, not a notebook) · **Needs `GROQ_API_KEY`**

**Before this:** [Chapter 6, memory](../6_memory/README.md)

## The story

Priya's agent can look up prices, loop over tools and remember each client. Now she gives it a new tool: `buy_stocks`.

Looking up a price is harmless. Buying stock moves real money, and a language model can misread a request, mishear a quantity or be talked into something. Compliance rules say the same thing most banks do: above a certain size, **a second person must sign off**. The agent prepares the order, then stops and waits.

Think of a bank teller who needs a manager's countersignature. The teller fills in the form, and everything freezes at the counter until the manager signs, crosses something out, or tears it up. Nobody has to stand there. The form just waits.

## What you will learn

- **`interrupt(payload)`** pauses the whole graph at that point. It saves the state and hands `payload` (the question) to the outside world.
- A paused graph needs a **checkpointer and a `thread_id`**, because the state has to be saved somewhere and found again.
- The run returns early, carrying the question. Nothing after the pause has happened yet.
- **`Command(resume=answer)`**, sent with the same `thread_id`, continues the run. Whatever you pass becomes the **return value of `interrupt(...)`**.
- The person has three answers here: **confirm**, **edit** (change the quantity or price), or **cancel**. The tool turns each into a different outcome.
- When the graph resumes, **the node that paused runs again from the top**, and this time `interrupt(...)` returns the answer instead of pausing. So anything written before `interrupt(...)` runs twice. Keep it free of side effects.

## Run it

```bash
uv run streamlit run 7_HITL/app.py
```

Run from the `06_Langraph` folder, with `GROQ_API_KEY` in your `.env`. Without a key the app tells you so and stops.

## What to watch for

- **Ask the two questions in the sidebar, in order.** The first (a price) simply answers. The second (buy) makes the graph pause.
- **The amber node.** In the picture, `tools` turns amber: the graph is stopped inside it. Nothing has been bought.
- **The approval card.** It shows what the agent wants to do, and lets you change the quantity and price before you decide.
- **The locked chat box and sidebar.** While an order waits, you can't ask anything else. The graph is in the middle of something.
- **The audit trail.** Every decision, next to what the agent asked for. In real systems this is the part regulators ask for first.
- **"What happens when you click."** The four steps from click to resume, in plain words.

## The code, side by side with the script

[graph.py](graph.py) is the script's code with two changes. The model and the checkpointer are passed into `build_graph(llm, checkpointer)`, and the console `input()` prompts at the bottom are replaced by the app's buttons. The tools, including `buy_stocks` with its `interrupt(...)`, and the graph are as in the script.

The script also adds a `chatbot → END` edge next to the conditional edges. It is redundant, since the conditional edge already ends the run when the model asks for no tool. We ran it and it does no harm, so it is kept as written.

## Good to know

- **`MemorySaver` lives in the program's memory.** Restart the app while an order waits and it is gone. A real system stores the paused state in a database, so the approval can arrive minutes or days later, from another person on another machine.
- **The `thread_id` finds the paused run.** Resume with a different one and you resume nothing.
- **This is one person on one machine.** No login, no remote reviewer, an audit trail that vanishes when the app stops.

## Try this

1. Ask the buy question and **Confirm**. Then ask it again and **Cancel**. Compare the two audit rows.
2. Ask again and use **Save my edit** with a smaller quantity. Which quantity did the agent buy, yours or the model's?
3. While the graph is paused, open **What is saved while the graph waits**. What would be lost if the app restarted now?
4. In `graph.py`, add a `print("checking order")` above the `interrupt(...)` line in `buy_stocks`. How many times does it print per order, and why?

## The limit you just hit, and what to study next

The pause works, but it is a demo: no real authentication, no durable audit trail, and no way for a second person to review the order remotely. How would you put the same approve, edit or cancel flow behind a real API, with proper auth and full tracing? The script's own closing note points to [07_Observability_Evaluation_Authentication](../../07_Observability_Evaluation_Authentication).

To see all of these pieces working together, go to the two complete projects: the [trip planner](../8_tripadvisor_project/README.md) (Chapter 8) and the [law firm contract assistant](../09_law_firm_contract/README.md) (Chapter 9).
