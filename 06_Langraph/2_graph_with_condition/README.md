# Chapter 2: a graph that chooses a path

**Notebook:** [2_graph_with_condition.ipynb](../2_graph_with_condition.ipynb) · **No API key needed**

**Before this:** [Chapter 1, a simple graph](../1_simple_graph/README.md)

## The story

Last chapter, Priya's payout took one fixed road: add the bonus, convert to INR, done. Then she moved. Now she wants her money in euros.

You could write two graphs. You could add an `if` inside one node. Or you could let the **graph itself** decide, which is the better idea once there are more than two currencies.

Think of a railway junction. A train (the state) arrives. An operator (the routing function) looks at the ticket, `target_currency`, and throws the switch. The train goes down one track. The other track stays empty.

## What you will learn

- `add_conditional_edges(source, routing_function, mapping)`: after `source` runs, call the routing function and follow the edge it points to.
- A routing function is ordinary Python. It reads the state and returns a **string**.
- The mapping turns that string into a node name. `{"INR": "convert_to_inr_node", "EUR": "convert_to_eur_node"}`.
- Only **one** branch runs. The other node never starts.

## Run it

```bash
uv run streamlit run 2_graph_with_condition/app.py
```

Run from the `06_Langraph` folder. No Groq key needed, because no language model is involved yet.

## What to watch for

- **The picture.** The coloured boxes and arrows are the path this run took. The branch that did not run goes grey. Dashed lines are a choice the routing function makes.
- **The sentence under the result.** It names the routing function, what it returned, and which node that led to.
- **Step by step.** Each node gets a before / after table. Changed fields are in bold, so you can see exactly what `calc_total_node` and then `convert_to_eur_node` each did.
- **GBP.** Pick it and the graph fails with `KeyError: 'GBP'`. The routing function happily returned `"GBP"`, and the mapping has no such key. The app shows how far the graph got before it stopped.

## The code, side by side with the notebook

[graph.py](graph.py) is the notebook's code. The notebook's cells map like this:

| Notebook cell | In `graph.py` |
|---|---|
| `PortfolioState` | the same class |
| `calc_total`, `convert_to_inr`, `convert_to_eur`, `choose_conversion` | the same four functions |
| the dictionary inside `add_conditional_edges` | pulled out and named `ROUTES`, so the app can show it |
| the rates `92` and `0.9`, written inside the two convert functions | named `INR_PER_USD` and `EUR_PER_USD`, so the app can show them |
| builder, nodes, edges, `compile` | the same |

One quirk worth knowing. The notebook ends both branches with a single list-form edge, `add_edge(["convert_to_inr_node", "convert_to_eur_node"], END)`. In LangGraph a list as the first argument means "wait for all of these". Only one branch ever runs, yet the graph still finishes with the right answer, because nothing is left to run. Two separate `add_edge` calls would say what you mean. It is kept as written so you can compare with the notebook.

## Good to know

The bonus is **500** and the INR rate is **92** here, the same as in chapter 1, and the app starts with the same balance (42,000), so both chapters give the same rupee amount for the same input (3,910,000). The EUR rate is 0.9 (chapter 1 has no EUR). The app's "How this number is made" shows the numbers it used.

## Try this

1. Switch between INR and EUR. Which node goes grey?
2. Pick GBP. Which step finished, and which function raised the error?
3. In `graph.py`, add `"GBP": "convert_to_gbp_node"` to `ROUTES` and write that node. What else has to change? (Hint: look at the `Literal` in the state.)
4. `Literal["INR", "EUR"]` says only two values are allowed. Why did Python still let `"GBP"` through? Chapter 0 has the answer.

## The limit you just hit, and what to study next

Every node in this graph is a plain function. The same input always gives the same output, and nothing in it can read a sentence or write one. What if a node had to *think* and reply in natural language? That means putting a language model inside a node.

**Next: [Chapter 3, the chatbot](../3_chatbot/README.md).**
