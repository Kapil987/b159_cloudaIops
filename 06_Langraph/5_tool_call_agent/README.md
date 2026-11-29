# Chapter 5: the tool-calling agent

**Notebook:** [5_tool_call_agent.ipynb](../5_tool_call_agent.ipynb) · **Needs `GROQ_API_KEY`**

**Before this:** [Chapter 4, tool calls](../4_tool_call/README.md)

## The story

Priya asks: "I'd like 20 AMZN and 15 MSFT shares at today's prices. What's the total?"

That needs two prices *and* some arithmetic. In Chapter 4 the graph stopped as soon as the tool ran, so she got a lone number back. The receptionist from last chapter wrote the slip, the runner brought back the answer, and then... nobody gave it to the receptionist.

The fix is one arrow. The runner hands the result **back to the receptionist**, who reads it and either writes another slip or gives Priya the final answer. That loop is what people mean by an **agent**.

## What you will learn

- One extra edge, `builder.add_edge("tools", "chatbot")`, turns a straight line into a loop.
- The **model** decides when the loop ends: it keeps asking for tools until it has what it needs, then answers in plain text. Your code does not count steps.
- The same graph handles a question with no tool (the loop never starts), one tool, or several.
- A loop that never ends would be a problem. LangGraph stops a run that goes past a step limit (`recursion_limit` in the config) with a `GraphRecursionError`, a safety net worth knowing about.

## Run it

```bash
uv run streamlit run 5_tool_call_agent/app.py
```

Run from the `06_Langraph` folder, with `GROQ_API_KEY` in your `.env`. Without a key the app tells you so and stops.

## What to watch for

- **The switch.** "Close the loop" is on by default. Turn it off and run the same question: you are back in Chapter 4, with a bare tool result. The picture changes too, because the graph is built without that edge.
- **Three numbers.** How many times the model was called, how many times the tools node ran, and the steps in all. A plain question is 1, 0, 1. A one-tool question is usually 2, 1, 3.
- **The steps list.** Each model call and tool result in order. Look at the last step: it is the model *writing* the answer from what the tools returned.
- **The two-price question.** The model may ask for both prices at once (one tools step) or one after the other (two). The numbers show which it chose.

## The code, side by side with the notebook

[graph.py](graph.py) is the notebook's graph. Two changes: the model is passed into `build_graph(llm, loop=True)`, and the one new line is wrapped in `if loop:` so the app can build the Chapter 4 version for comparison. With the default `loop=True`, it is exactly the notebook's graph. The new line has a comment on it.

## Try this

1. Run the two-price question with the loop **off**, then **on**. What is the final message each time?
2. With the loop on, how many times was the model called for the two-price question? Why more than for the plain question?
3. Run the general question. The loop is there, but does it ever start?
4. Why is a step limit a good safety net for agents? What could go wrong without one?

## The limit you just hit, and what to study next

This agent can look up prices, loop over tools and write a real answer. But every run starts blank. Ask for a total, then say "add 10 RIL to the previous total", and it has no idea what "previous" means. How do you make the agent remember, separately for each person?

**Next: [Chapter 6, memory](../6_memory/README.md).**
