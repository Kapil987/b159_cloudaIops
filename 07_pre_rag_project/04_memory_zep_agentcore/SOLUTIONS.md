# Solutions — Memory: Zep vs. AgentCore

## ex1_random_key_never_persists.py

```python
import uuid

def _get_key_for(user_id: str) -> str:
    return str(uuid.uuid4())
```

Running the file prints `recall_memory returns: ''` — empty — right
after `save_memory` wrote an entry, because `save_memory`'s call to
`_get_key_for` and `recall_memory`'s call to `_get_key_for` each
generate a DIFFERENT random uuid, so they write to and read from two
different dict keys that happen to share nothing. `_store` ends up with
one key per call, not one key per user — after N calls it has N keys,
regardless of how many distinct users made them.

## ex2_deterministic_key_fixes_it.py

```python
import hashlib

def _get_key_for(user_id: str) -> str:
    return "user-" + hashlib.sha256(user_id.encode()).hexdigest()[:24]
```

Now `_get_key_for(alice)` returns the identical string every time it's
called, so `save_memory(alice, ...)` and `recall_memory(alice, ...)`
land on the same dict key. After 2 saves for Alice and 1 for Bob,
`_store` has exactly 2 keys — one per distinct user, matching real usage
regardless of how many messages each user sends.

## ex3_swappable_backends.py

```python
def recall_memory(user_id: str, query: str) -> str:
    if MEMORY_BACKEND == "jsonfile":
        return jsonfile_backend.recall_memory(user_id, query)
    return dict_backend.recall_memory(user_id, query)


def save_memory(user_id: str, question: str, answer: str) -> None:
    if MEMORY_BACKEND == "jsonfile":
        jsonfile_backend.save_memory(user_id, question, answer)
    else:
        dict_backend.save_memory(user_id, question, answer)
```

Also needed — `jsonfile_backend.py`'s TODOs:

```python
import hashlib
import json
import os

def _key_for(user_id: str) -> str:
    return "user-" + hashlib.sha256(user_id.encode()).hexdigest()[:24]


def _load_all() -> dict[str, list[str]]:
    if not os.path.exists(_FILE_PATH):
        return {}
    try:
        with open(_FILE_PATH, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def _save_all(data: dict[str, list[str]]) -> None:
    with open(_FILE_PATH, "w") as f:
        json.dump(data, f, indent=2)


def recall_memory(user_id: str, query: str) -> str:
    data = _load_all()
    entries = data.get(_key_for(user_id), [])
    return "\n---\n".join(entries)


def save_memory(user_id: str, question: str, answer: str) -> None:
    data = _load_all()
    key = _key_for(user_id)
    data.setdefault(key, []).append(f"Q: {question}\nA: {answer}")
    _save_all(data)
```

Running with `MEMORY_BACKEND=dict` twice in a row shows only ONE saved
Q/A each time (the dict resets every process). Running with
`MEMORY_BACKEND=jsonfile` twice shows the second run's recall including
BOTH the first and second run's entries — `memory_data.json` persisted
between the two separate process runs.

## ex4_memory_vs_resending_history.py

```python
def _append_and_read_full_history(new_line: str) -> str:
    with open(_FULL_HISTORY_FILE, "a") as f:
        f.write(new_line + "\n")
    with open(_FULL_HISTORY_FILE, "r") as f:
        return f.read()


def chat_with_memory(question: str) -> str:
    memory_context = jsonfile_backend.recall_memory(USER_ID, question)

    prompt = question
    if memory_context:
        prompt = f"What you remember about this user:\n{memory_context}\n\n{question}"

    response = _client.chat.completions.create(
        model=_MODEL,
        max_tokens=150,
        messages=[{"role": "user", "content": prompt}],
    )
    answer = response.choices[0].message.content

    jsonfile_backend.save_memory(USER_ID, question, answer)
    return answer
```

Running this 5 times in a row: `full_history_so_far` grows by roughly
one fixed-size line per run, unbounded, forever — while the
`memory_context` size grows too, but is a compressed/appended summary of
past Q/A pairs (in this toy version) rather than every raw message ever
exchanged plus every prior *model-generated* answer appended back into
itself, which is what "resend everything" actually means once you
account for the model's own prior responses becoming part of the next
prompt.
