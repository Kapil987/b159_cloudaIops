# Chapter 4: tool calls

**Notebook:** [4_tool_call.ipynb](../4_tool_call.ipynb) · **Needs `GROQ_API_KEY`**

**Before this:** [Chapter 3, a chatbot](../3_chatbot/README.md)

## The story

Priya asks: "What is the price of AAPL right now?" The chatbot from Chapter 3 can only guess, because the model has no live data.

Think of a receptionist who cannot leave the desk. They cannot fetch anything, but they can write a **request slip**: "please get the price of AAPL". A runner takes the slip, does the errand, and brings back the result. The receptionist never leaves the desk. In LangGraph, the model is the receptionist, the slip is a **tool call**, and your Python function is the errand.

The important part: **the model does not run your code.** It only asks. Your program decides whether to run it.

## What you will learn

- `@tool` turns a Python function into something a model can ask for. The function's **name, docstring and type hints** become the description the model reads.
- `llm.bind_tools(tools)` tells the model which tools exist.
- The model answers either with text, or with a **tool call**: a function name and its arguments.
- `ToolNode(tools)` is a graph node that runs the requested function and adds the result as a `ToolMessage`.
- `tools_condition` is a ready-made routing function: tool call goes to `"tools"`, otherwise it goes to `END`.

## Run it

```bash
uv run streamlit run 4_tool_call/app.py
```

Run from the `06_Langraph` folder, with `GROQ_API_KEY` in your `.env`. Without a key the app tells you so and stops.

## What to watch for

- **Pick a notebook question and press Run.** The steps show the model's *request* ("asks to run `get_stock_price(symbol='AAPL')`") and then the tool's result.
- **The yellow warning.** After the tool runs, the graph stops, and the last message is the raw output of your function, not an answer the model wrote. That is the lesson, and the reason for Chapter 5.
- **"What the model is told about your tool."** The JSON the model actually sees. It never sees your Python.
- **"Your tool is just a function."** Call it yourself and see the same number the graph got.

## The code, side by side with the notebook

[graph.py](graph.py) is the notebook's code. One change: the model is passed into `build_graph(llm)` instead of being created at the top. The tool, the two nodes and the edges are the same. Look at the end of the graph: nothing leads from `tools` back to `chatbot`.

## Good to know

- The notebook's price table has RIL at 91.2. Chapters 5 to 7 use 87.6. Each chapter keeps its own notebook's values.
- A model may ask for several tools in one go (two prices at once). `ToolNode` runs them all in the same step.
- A model can ask for a tool that makes no sense, or pass odd arguments. The description you write is your main defence.

## Try this

1. Run all three notebook questions. In which one does the model ask for no tool? How can you tell from the steps?
2. Run the third question. How many tool calls came back in one go? What does the graph hand you as the "answer"?
3. In `graph.py`, change the docstring of `get_stock_price` to something misleading and ask for a price. Does the model still pick the tool? What does that say about who writes the description?
4. Ask for `TSLA`. The table has no TSLA, so the function returns `0.0`. Would the model notice?

## The limit you just hit, and what to study next

After a tool runs, the graph ends and the person gets a bare number. What single edge would send the result back to the model, so it can write a proper answer, or ask for another tool first?

**Next: [Chapter 5, the tool-calling agent](../5_tool_call_agent/README.md).**
