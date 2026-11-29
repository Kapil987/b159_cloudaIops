# Chapter 3: a chatbot

**Notebook:** [3_chatbot.ipynb](../3_chatbot.ipynb) · **Needs `GROQ_API_KEY`**

**Before this:** [Chapter 2, a graph that chooses](../2_graph_with_condition/README.md)

## The story

So far every node has been plain arithmetic. Priya wants to *ask* things in her own words: "who wrote Romeo and Juliet?", "what was my last question?". For that a node has to think and reply in natural language, which means putting a language model inside a node.

A useful picture: the model is a **helpful stranger with no memory**. Each time you speak to them, they know only what you say in that moment. Whatever you want them to remember, you must say again. The list of messages you hand them is everything they know about the conversation.

## What you will learn

- A node can call a chat model. The node takes the `messages` list and returns the model's reply.
- The state is now a list of messages, not a few numbers: `messages: Annotated[list, add_messages]`.
- **`add_messages` is a reducer.** It tells LangGraph how to merge a node's return into the state. Without it, the key is overwritten. With it, new messages are appended.

  | Setup | After a node returns `{"messages": [AIMessage("Hello!")]}` |
  |---|---|
  | `list` | `[AIMessage("Hello!")]`, the history is lost |
  | `Annotated[list, add_messages]` | `[HumanMessage("Hi"), AIMessage("Hello!")]` |

- Each `graph.invoke()` starts fresh. If you want the model to know what was said before, **you** send the earlier messages again.

## Run it

```bash
uv run streamlit run 3_chatbot/app.py
```

Run from the `06_Langraph` folder, with `GROQ_API_KEY` in your `.env`. Without a key the app tells you so and stops.

## What to watch for

- **The switch in the sidebar.** Off: each question goes to the graph alone. On: the app sends the whole conversation each time, like the notebook's `while` loop.
- **"What the model was sent."** The exact list of messages for the last question. This is the whole of the model's knowledge. Ask "What was my last question?" with the switch off and read what it was sent.
- **The reducer panel.** Two numbers: how many messages are in the state afterwards with `add_messages`, and how many there would be if the node's return simply replaced the list.

## The code, side by side with the notebook

[graph.py](graph.py) is the notebook's code. One change: the model is created in `make_llm()` and passed into `build_graph(llm)`, so the app can show a clear message when your key is missing. The node, the state and the two edges are the same.

## Good to know

- Here the **app** keeps the conversation and decides whether to send it back. The graph remembers nothing. Chapter 6 moves that job into the graph itself.
- Sending the whole conversation each time costs more as it grows.

## Try this

1. With the switch **off**, ask question 1, then 2. Why can't it say what you asked?
2. Turn the switch **on** and try again. What changed in "What the model was sent"?
3. Ask question 3, the MSFT price. A real answer needs live data. What does the model do instead?
4. In `graph.py`, change `Annotated[list, add_messages]` to a plain `list`, turn the switch on, and ask two questions. What does the state look like?

## The limit you just hit, and what to study next

This chatbot only knows what the model already knows. It cannot look up today's MSFT price, because nothing in the graph can call a function. How do you let a node ask your code for live data?

**Next: [Chapter 4, tool calls](../4_tool_call/README.md).**
