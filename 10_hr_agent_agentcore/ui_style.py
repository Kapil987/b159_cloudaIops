"""Only the looks of app.py: colours and small HTML pieces. No logic here.

You can skip this file when you teach the project.
"""
from html import escape  # names and skills come from resumes, so never put them in HTML as they are

import streamlit as st

GREEN, ORANGE, RED = "#34d399", "#ff9f43", "#fb7185"
AGENT_COLORS = {"ready": GREEN, "working": ORANGE, "done": GREEN, "error": RED}
COLORS = {"selected": GREEN, "review": ORANGE, "rejected": RED}

CSS = """
<style>
.stApp { background: radial-gradient(1000px 420px at 0% 0%, #1a2645 0%, transparent 60%),
                     radial-gradient(900px 380px at 100% 0%, #2d1f2f 0%, transparent 55%), #0b1020; }
.block-container { max-width: 1400px; padding-top: 5rem; }
button[kind="primary"] { background: linear-gradient(135deg, #ff6f3c, #ff3b3f); border: none; font-weight: 600; }
button[kind="primary"]:disabled { background: #1a2440; color: #a9b8d6; }

.title { font-size: 2.2rem; font-weight: 700; line-height: 1.2; }
.muted { color: #a9b8d6; }

.steps { display: flex; align-items: center; overflow-x: auto; gap: .7rem; margin: 1.4rem 0 1.2rem; }
.step { display: flex; align-items: center; gap: .5rem; color: #a9b8d6; white-space: nowrap; }
.dot { width: 28px; height: 28px; border-radius: 50%; border: 2px solid #2a3550; font-size: .85rem;
       display: flex; align-items: center; justify-content: center; }
.step.now { color: #e8eefc; font-weight: 600; }
.step.now .dot { border-color: #ff9f43; color: #ff9f43; }
.step.done .dot { border-color: #34d399; background: #34d399; color: #0b1020; }
.line { flex: 1; min-width: 14px; border-top: 2px solid #2a3550; }
.line.done { border-color: #34d399; }

.agent { display: flex; align-items: flex-start; gap: 1.1rem; padding: 1rem 1.3rem; margin-bottom: 1rem;
         position: relative; overflow: hidden; border-radius: 14px; border: 1px solid #2d436d;
         background: linear-gradient(160deg, #101b34, #182947); box-shadow: 0 12px 26px #05102155; }
.face { font-size: 1.7rem; width: 54px; height: 54px; border-radius: 50%; background: #0b1020; flex: none;
        display: flex; align-items: center; justify-content: center; border: 2px solid var(--c);
        animation: glow 2.4s infinite; }
.agent-text { flex: 1; }
.agent-text b { font-size: 1.15rem; }
.agent .state { color: var(--c); font-weight: 600; }
.trace { font-size: .88rem; color: #a9b8d6; line-height: 1.65; }
.trace:last-child { color: #e8eefc; animation: slide .35s ease-out; }
.pulse { display: flex; gap: .4rem; padding-top: .6rem; }
.pulse i { width: 11px; height: 11px; border-radius: 50%; background: var(--c); animation: jump 1.2s infinite ease-in-out; }
.pulse i:nth-child(2) { animation-delay: .15s; }
.pulse i:nth-child(3) { animation-delay: .3s; }
.agent.working .face { animation: glow 1s infinite, work 1s infinite ease-in-out; }
.agent.working::after { content: ""; position: absolute; left: 0; bottom: 0; height: 3px; width: 35%;
                        background: linear-gradient(90deg, transparent, var(--c), transparent);
                        animation: scan 1.5s infinite linear; }
@keyframes glow { 0% { box-shadow: 0 0 0 0 color-mix(in srgb, var(--c) 55%, transparent); }
                  80%, 100% { box-shadow: 0 0 0 14px transparent; } }
@keyframes jump { 0%, 100% { opacity: .35; transform: translateY(0); } 50% { opacity: 1; transform: translateY(-4px); } }
@keyframes work { 0%, 100% { transform: rotate(-7deg); } 50% { transform: rotate(7deg); } }
@keyframes slide { from { opacity: 0; transform: translateX(-8px); } to { opacity: 1; transform: none; } }
@keyframes scan { from { left: -35%; } to { left: 100%; } }

.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: .8rem; margin: .6rem 0 1rem; }
.tile { background: #121a2f; border: 1px solid #2a3550; border-radius: 14px; padding: .8rem 1.1rem; }
.tile b { display: block; font-size: 1.8rem; line-height: 1.3; }

.table { overflow-x: auto; border: 1px solid #2a3550; border-radius: 14px; margin-bottom: 1rem; }
.table table { width: 100%; border-collapse: collapse; margin: 0; }
.table th, .table td { text-align: left; vertical-align: top; padding: .7rem .9rem; border: none; border-top: 1px solid #2a3550; }
.table th { color: #a9b8d6; font-weight: 500; background: #121a2f; border-top: none; }
.table td:first-child, .table td:last-child { white-space: nowrap; }
.table .chip { margin-bottom: .3rem; }
.table .match { display: flex; align-items: center; gap: .7rem; min-width: 150px; }
.table .bar { flex: 1; margin: 0; }

.name { font-size: 1.15rem; font-weight: 600; }
.percent { float: right; font-size: 1.15rem; font-weight: 700; }
.bar { height: 7px; border-radius: 9px; background: #2a3550; margin: .5rem 0 .7rem; overflow: hidden; }
.bar div { height: 100%; border-radius: 9px; }
.chip { display: inline-block; padding: .12rem .65rem; margin: 0 .35rem .35rem 0; border-radius: 99px;
        font-size: .82rem; border: 1px solid; }
.chip.have { color: #34d399; background: #34d3991a; border-color: #34d39955; }
.chip.have::before { content: "✓ "; }
.chip.need { color: #a9b8d6; border-color: #3b4866; border-style: dashed; }
</style>
"""


def html(text: str) -> None:
    st.markdown(text, unsafe_allow_html=True)


def show_header(subtitle: str) -> None:
    html(CSS + f'<div class="title">HR Agent</div><div class="muted">{escape(subtitle)}</div>')


def show_steps(box, names: list[str], done: int) -> None:
    """done = how many steps are finished. The next one is highlighted."""
    parts = []
    for i, name in enumerate(names):
        state = "done" if i < done else "now" if i == done else ""
        if i:
            parts.append(f'<div class="line {"done" if i <= done else ""}"></div>')
        parts.append(f'<div class="step {state}"><span class="dot">{"✓" if i < done else i + 1}</span>{escape(name)}</div>')
    box.markdown(f'<div class="steps">{"".join(parts)}</div>', unsafe_allow_html=True)


def show_agent(box, mode: str, checkpoint: str, traces: list[str], percent: int | None = None) -> None:
    """The animated panel. box is an st.empty(), so we can draw it again and again."""
    rows = "".join(f'<div class="trace">› {escape(t)}</div>' for t in traces[-5:])  # the 5 newest
    bar = "" if percent is None else f'<div class="bar"><div style="width:{percent}%; background:var(--c)"></div></div>'
    box.markdown(
        f'<div class="agent {mode}" style="--c:{AGENT_COLORS[mode]}"><div class="face">🤖</div>'
        f'<div class="agent-text"><b>Agent Runtime</b>'
        f'<div class="muted">State: <span class="state">{mode}</span> &nbsp;·&nbsp; Checkpoint: {escape(checkpoint)}</div>'
        f'{bar}<div class="traces">{rows}</div></div>'
        '<div class="pulse"><i></i><i></i><i></i></div></div>',
        unsafe_allow_html=True,
    )


def show_tiles(numbers: dict[str, int]) -> None:
    tiles = [
        f'<div class="tile"><b style="color:{COLORS.get(label, "#e8eefc")}">{number}</b>'
        f'<span class="muted">{escape(label)}</span></div>'
        for label, number in numbers.items()
    ]
    html(f'<div class="tiles">{"".join(tiles)}</div>')


def chips(skills: list[str], kind: str) -> str:
    """kind is "have" (green) or "need" (dashed)."""
    return "".join(f'<span class="chip {kind}">{escape(s)}</span>' for s in skills)


def show_table(people: list[dict]) -> None:
    """All candidates in one table. The skills go to a new line when there is no space."""
    rows = ""
    for p in people:
        color, percent = COLORS[p["decision"]], p["match_percent"]
        rows += (
            f'<tr><td>{escape(p["name"] or p["file"])}</td>'
            f'<td><div class="match"><div class="bar"><div style="width:{percent}%; background:{color}"></div></div>{percent}%</div></td>'
            f'<td>{chips(p["matched"], "have")}</td><td>{chips(p["missing"], "need")}</td>'
            f'<td style="color:{color}">{p["decision"]}</td></tr>'
        )
    head = "".join(f"<th>{h}</th>" for h in ["Name", "Match", "Matched skills", "Missing skills", "Decision"])
    html(f'<div class="table"><table><tr>{head}</tr>{rows}</table></div>')


def show_score(candidate: dict, color: str) -> None:
    percent = candidate["match_percent"]
    html(
        f'<span class="percent" style="color:{color}">{percent}%</span>'
        f'<span class="name">{escape(candidate["name"] or candidate["file"])}</span>'
        f'<div class="bar"><div style="width:{percent}%; background:{color}"></div></div>'
        + chips(candidate["matched"], "have") + chips(candidate["missing"], "need")
    )
