# Chapter 0: three ways to shape data

**Notebook:** [0_typeddict_vs_dataclass_vs_pydantic.ipynb](../0_typeddict_vs_dataclass_vs_pydantic.ipynb) · **No API key needed** · There is no graph in this chapter

## The story

Priya's team keeps her portfolio numbers in a shared sheet. One morning someone types `"not a number"` into the balance column. Nothing complains. The sheet carries on, passes the value to the next step, and an hour later a payout comes out as nonsense.

Before you build anything that passes data from step to step, you should know what each way of describing that data actually does when the data is wrong. There are three, and the notebook explains them with a relay race:

- **`TypedDict`** is the baton. It is handed from runner to runner at speed. Nobody opens it. It is a label so *you* remember what should be inside.
- **`dataclass`** is your personal training log. Neat and easy to fill in, but nobody audits it.
- **Pydantic's `BaseModel`** is passport control. Every value is checked before it is let through, because it crosses a border where you don't yet trust what arrives.

## What you will learn

- A `TypedDict` is only a hint for your editor. Python does not check it while the program runs.
- A `dataclass` gives you a real object with defaults, but it does not check types either.
- Pydantic checks on the way in, can convert (`"6200"` becomes `6200.0`), and gives you a JSON schema for free.
- A one-line rule: **does this data cross a boundary where you don't already trust it?** Yes: Pydantic. No, but a framework wants a plain mapping: `TypedDict`. No, and it's just your own bookkeeping: `dataclass`.
- LangGraph's state is a `TypedDict`, and now you know why: nodes run many times per call, so there is no checking cost on each one.

## Run it

```bash
uv run streamlit run 0_typeddict_vs_dataclass_vs_pydantic/app.py
```

Run from the `06_Langraph` folder.

## What to watch for

- **One input, three verdicts.** Pick an example and the same data goes into all three shapes.
- **"Accepted, without a word."** The yellow box. This is the thing to notice: the data was wrong and the shape said nothing.
- **"Rejected."** Pydantic's box lists each problem with the field name.
- **The data is editable.** Break it your own way. Invalid JSON gets a friendly message, not a crash.
- **"Which one do I use?"** A three-way question that gives the notebook's advice.

## The code, side by side with the notebook

[shapes.py](shapes.py) holds the notebook's classes: `PortfolioState` (TypedDict), `JobState` (dataclass) and `PortfolioRequest` (Pydantic). One class is new: `PortfolioRecord`, the same three fields as `PortfolioState` but as a dataclass, so the app can hand one input to all three shapes and compare. The notebook uses a different dataclass (`JobState`) for its example, so the app could not compare like with like.

## Good to know

- Pydantic's default is to **ignore** fields it does not know, which is why the extra `colour` field vanishes from its result. A `dataclass` raises an error for it. A `TypedDict` keeps it.
- Pydantic's conversion is "lax" by default. It accepts `"6200"` for a `float`. Whether that is helpful or risky depends on where the data comes from.

## Try this

1. Pick **Wrong type**. Which shapes noticed? Which let `"not a number"` through?
2. Pick **A number written as text**. Pydantic hands back `6200.0`. Would you want that from a user's form? From a language model's tool call?
3. Pick **A field is missing**. Which shape complains, and which does not?
4. Edit the JSON and type your own mistake. Can you find one that all three accept?

## The limit you just hit, and what to study next

Now you know what state is made of: a dictionary with a shape, passed along unchecked. But a dictionary on its own does nothing. How do you run steps over it, one after another, in a way you can see and test?

**Next: [Chapter 1, a simple graph](../1_simple_graph/README.md).**
