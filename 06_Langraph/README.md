# Agentic AI with LangGraph: a visual guide

Priya works at a small brokerage. Her mornings are the same few chores. Work out what a client is owed. Convert it into the currency they want. Answer "what is AMZN trading at?". And never, ever place a trade without a second pair of eyes.

She wants software to do the chores. This folder is how that software grows, **one idea at a time**. Each chapter fixes the one thing the last chapter could not do, and ends by telling you what to learn next.

You can read the notebooks, but notebooks only show code and a final answer. The part that teaches, what happened *between* the steps, stays invisible. So each chapter also has a small app that shows it: which path the graph took, what each step changed, what the model asked for.

## How to use this folder

Every chapter gives you three ways in. Use them in this order:

| | What it is | Why |
|---|---|---|
| 1. **The notebook** | The concept, explained, with the code | The source of truth. Nothing in the notebooks has been changed |
| 2. **The app** | The same code, running, with the steps made visible | See it work, and break it on purpose |
| 3. **The chapter README** | The story, a map from notebook to code, things to try | Know what to watch for, and why the next chapter exists |

A chapter folder looks like this:

```
2_graph_with_condition.ipynb      the notebook (unchanged)
2_graph_with_condition/
    graph.py                      the notebook's graph, as a plain Python file
    app.py                        a Streamlit app that imports graph.py
    README.md                     the story and the exercises
visual_common/trace.py            helpers shared by every app (the path picture, the step tables)
```

Chapter 0 has no graph, so its code file is `shapes.py` instead of `graph.py`.

The app never contains the lesson. `graph.py` does, and it is the notebook's code. The app only draws what that code did.

## The path through the book

```mermaid
flowchart LR
    C0["0 · Data shapes<br/>TypedDict, dataclass, Pydantic"]
    C1["1 · Simple graph<br/>state, nodes, edges"]
    C2["2 · Conditional graph<br/>choose a path"]
    C3["3 · Chatbot<br/>an LLM inside a node"]
    C4["4 · Tool call<br/>the model asks, your code runs"]
    C5["5 · Tool-call agent<br/>the loop"]
    C6["6 · Memory<br/>one thread per person"]
    C7["7 · Human in the loop<br/>approve, edit, cancel"]
    C8["8 · Trip planner<br/>route, fan out, merge"]
    C9["9 · Law firm assistant<br/>RAG, Postgres, web app"]

    C0 -->|"state needs a shape"| C1
    C1 -->|"always the same path"| C2
    C2 -->|"nodes cannot think"| C3
    C3 -->|"cannot look anything up"| C4
    C4 -->|"stops after the tool runs"| C5
    C5 -->|"forgets every turn"| C6
    C6 -->|"risky actions need approval"| C7
    C7 -->|"put it all to work"| C8
    C8 -->|"real data, real users"| C9
```

The label on each arrow is the limit of the chapter before it. That limit is the reason the next chapter exists.

## What the finished agent is made of

Every idea in the book lives somewhere in this one picture. The chapter numbers show where you meet each piece.

```mermaid
flowchart TD
    Ask["A person asks a question"] --> State["State: the list of messages<br/>chapters 0, 1, 3"]
    State --> Bot["chatbot node: the language model<br/>chapter 3"]
    Bot --> Check{"Did the model ask for a tool?<br/>chapters 2, 4"}
    Check -->|"no"| Answer["Answer"]
    Check -->|"yes"| Tools["tools node runs your Python function<br/>chapter 4"]
    Tools -->|"result goes back to the model<br/>chapter 5"| Bot
    Tools -.->|"risky tool: pause here<br/>chapter 7"| Human["A human approves, edits or cancels"]
    Human -.-> Tools
    Memory[("Checkpointer: one saved conversation per thread_id<br/>chapter 6")] -.- State
```

## The chapters

### Part 1: Foundations

How data moves through a graph, and how a graph decides where to go.

| # | The question | The idea | Notebook | Visual app |
|---|---|---|---|---|
| 0 | What is "state" made of? | `TypedDict`, `dataclass` and Pydantic: three ways to shape data, and what each checks at run time | [0_typeddict_vs_dataclass_vs_pydantic.ipynb](0_typeddict_vs_dataclass_vs_pydantic.ipynb) | **[ready](0_typeddict_vs_dataclass_vs_pydantic/README.md)** |
| 1 | How do I run steps in order? | State, nodes, edges, `START`, `END`, `compile`, `invoke` | [1_simple_graph.ipynb](1_simple_graph.ipynb) | **[ready](1_simple_graph/README.md)** |
| 2 | How does the graph choose a path? | `add_conditional_edges` and a routing function | [2_graph_with_condition.ipynb](2_graph_with_condition.ipynb) | **[ready](2_graph_with_condition/README.md)** |

### Part 2: Giving the graph a brain

A language model inside a node, then the ability to act.

| # | The question | The idea | Notebook | Visual app |
|---|---|---|---|---|
| 3 | What if a node has to think? | A chat model in a node, `messages` state, the `add_messages` reducer | [3_chatbot.ipynb](3_chatbot.ipynb) | **[ready](3_chatbot/README.md)** |
| 4 | How does it look something up? | Tools, `bind_tools`, `ToolNode`, `tools_condition` | [4_tool_call.ipynb](4_tool_call.ipynb) | **[ready](4_tool_call/README.md)** |
| 5 | How does it use several tools in a row? | One extra edge, `tools` back to `chatbot`, makes a loop | [5_tool_call_agent.ipynb](5_tool_call_agent.ipynb) | **[ready](5_tool_call_agent/README.md)** |

### Part 3: Making it trustworthy

Remembering people, and not acting without permission.

| # | The question | The idea | Notebook | Visual app |
|---|---|---|---|---|
| 6 | How does it remember? | Checkpointer, `MemorySaver`, `thread_id` | [6_memory.ipynb](6_memory.ipynb) | **[ready](6_memory/README.md)** |
| 7 | How do I stop it acting alone? | `interrupt`, `Command`, approve / edit / cancel | [7_HITL.py](7_HITL.py) (a script, not a notebook) | **[ready](7_HITL/README.md)** |

### Part 4: Putting it to work

Two complete projects that combine the pieces.

| # | What it is | Where |
|---|---|---|
| 8 | A trip planner: one router, three specialists running in parallel, one merged answer | [8_tripadvisor_project](8_tripadvisor_project/README.md) |
| 9 | A law firm contract assistant: Bedrock Knowledge Base, Postgres, client isolation, and a web app. It has its own UI already, so it needs no visual app here | [09_law_firm_contract](09_law_firm_contract/README.md) |

## Setup

1. Copy `.env.example` to `.env` and put your Groq key in it:
   ```env
   GROQ_API_KEY=your_groq_key_here
   ```
   The course video on the codebasics YouTube channel shows how to get a key. Chapters 0 to 2 need no key. Chapters 3 to 7 do.
2. Install everything, from this folder:
   ```bash
   uv sync
   ```
   This project asks for Python 3.14. If you don't have it, `uv` can fetch it for you.

## Run a chapter's app

Always from this folder (`06_Langraph`), so the theme and the shared helpers are found. One command per chapter:

| Chapter | Command | Needs `GROQ_API_KEY` |
|---|---|---|
| 0 Data shapes | `uv run streamlit run 0_typeddict_vs_dataclass_vs_pydantic/app.py` | no |
| 1 Simple graph | `uv run streamlit run 1_simple_graph/app.py` | no |
| 2 Conditional graph | `uv run streamlit run 2_graph_with_condition/app.py` | no |
| 3 Chatbot | `uv run streamlit run 3_chatbot/app.py` | yes |
| 4 Tool call | `uv run streamlit run 4_tool_call/app.py` | yes |
| 5 Tool-call agent | `uv run streamlit run 5_tool_call_agent/app.py` | yes |
| 6 Memory | `uv run streamlit run 6_memory/app.py` | yes |
| 7 Human in the loop | `uv run streamlit run 7_HITL/app.py` | yes |

The app opens in your browser at http://localhost:8501. To run two at once, add `--server.port 8502` to the second. Stop an app with Ctrl+C in its terminal.

Three things you may want to know about the apps:

- **Graph size.** Every app with a graph picture has a **Graph size** slider at the top of the sidebar (50% to 200%). It zooms the picture, text included. The graph stays the same size when you resize the browser window.
- **Try this.** Each app has a **Try this** box in the left sidebar, under the Graph size slider, with things to do. The chapter's README has the same ideas.
- **Dark theme.** The apps follow your system's light or dark setting. To switch by hand, open the three dots at the top right, choose Settings, then Theme. The colours for both themes are in `.streamlit/config.toml`.

Each chapter's `graph.py` can also run on its own, without the app: for example `uv run python 2_graph_with_condition/graph.py`. Chapter 0's file is `shapes.py`.

## Status

| Chapter | Original (notebook, or script for 7) | `graph.py` + app + README |
|---|---|---|
| 0 to 7 | ready | **ready** |
| 8, 9 | n/a | they are full projects with their own READMEs |

## Ground rules

- **The notebooks are the source.** They are not edited when an app is added.
- **`graph.py` is the notebook's code.** Where it differs, the chapter README says exactly why. The differences are small:
  - Chapter 0 adds one class, `PortfolioRecord`, so one input can go to all three shapes.
  - Chapter 1 gives the rate `92` a name (`INR_PER_USD`) so the app can show where the result comes from.
  - Chapter 2 gives its routing table (`ROUTES`) and its two rates (`INR_PER_USD`, `EUR_PER_USD`) names so the app can show them. Its INR rate is 92, the same as chapter 1, and its app starts with the same balance, so both chapters agree.
  - Chapters 3 to 7 put the graph inside `build_graph(llm, ...)` and the model in `make_llm()`, so the app can show a clear message when your key is missing. Chapter 5 adds a `loop` switch, and chapters 6 and 7 take a checkpointer.
- **Each chapter's README ends with a limit and a pointer.** If you want what the next chapter offers, that README tells you what to study.
