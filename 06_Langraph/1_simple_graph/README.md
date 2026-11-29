# Chapter 1: a simple graph

**Notebook:** [1_simple_graph.ipynb](../1_simple_graph.ipynb) · **No API key needed**

**Before this:** [Chapter 0, data shapes](../0_typeddict_vs_dataclass_vs_pydantic/README.md)

## The story

Priya's brokerage account holds a USD balance. Before it is wired to her Indian bank, two things must happen, in this order: add her year-end performance bonus, then convert the total to INR. Do them in the wrong order, or skip one, and the wire is wrong.

Picture a form that travels from desk to desk. The form is the **state**. Each desk is a **node**: it reads the form, writes one thing on it, and passes it on. The arrows between desks are **edges**. A graph is just the floor plan.

## What you will learn

- **State:** one dictionary that every step can read and add to. Here it is a `TypedDict` (Chapter 0).
- **Node:** a plain Python function that takes the state and returns it.
- **Edge:** an arrow saying which node runs next. `START` and `END` mark the ends.
- **`compile()`** turns the plan into something you can run. **`invoke()`** runs it.
- Every run takes the same path, because the edges are fixed.

## Run it

```bash
uv run streamlit run 1_simple_graph/app.py
```

Run from the `06_Langraph` folder.

## What to watch for

- **The slider.** Move it from "Input" to the last stop. The picture shows how far the run has got, and the state box shows the dictionary at that moment. You can literally watch `total_usd` appear, then `total_inr`.
- **The step tables.** Each node's before and after, with the field it changed in bold.
- **The picture is the code.** The boxes and arrows are exactly the `add_node` and `add_edge` lines in `graph.py`.

## The code, side by side with the notebook

[graph.py](graph.py) is the notebook's code: the state class, `calc_total`, `convert_to_inr`, and the builder with two nodes and three edges. One small change: the notebook writes the rate `92` inside `convert_to_inr`. Here it has a name, `INR_PER_USD`, next to `BONUS_USD`, so the page can show both numbers in "How this number is made".

## Good to know

The notebook's saved output shows `total_usd: 42050`, which looks like it came from an older run with a bonus of 50. The code now says `BONUS_USD = 500`, so 42,000 becomes 42,500, and the INR wire is 3,910,000. If your number differs from the notebook's printed one, that is probably why. [Chapter 2](../2_graph_with_condition/README.md) uses the same bonus (500) and the same INR rate (92), so the same balance gives the same rupee amount in both chapters.

## Try this

1. Move the slider through all three stops. Which node fills in which field?
2. In `graph.py`, change `BONUS_USD`. Which stop of the slider changes first?
3. Swap the two middle edges so `convert_to_inr_node` runs first. What error do you get, and which field is missing?
4. Add a third node that takes a 2% fee. What do you have to touch: the state, the node, the edges?

## The limit you just hit, and what to study next

This graph is a straight line. `calc_total_node` always leads to `convert_to_inr_node`, whatever the data says. What if the next step should depend on the data, say INR for one person and EUR for another?

**Next: [Chapter 2, a graph that chooses](../2_graph_with_condition/README.md).**
