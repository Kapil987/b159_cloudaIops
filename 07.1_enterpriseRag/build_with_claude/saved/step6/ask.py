"""
uv run ask.py --user priya "Hi, I am Priya"
uv run ask.py --user priya --role staff "DX-471"
uv run ask.py --user priya "What is my name?"
"""
import argparse

from app.access import CAN_READ
from app.graph import ask

parser = argparse.ArgumentParser()
parser.add_argument("question")
parser.add_argument("--role", choices=CAN_READ, default="public")
parser.add_argument("--user", default="guest")
args = parser.parse_args()


def show(name: str, update: dict) -> None:
    print(f"  {name:12} {update.get('route', '')}{', '.join(c['source'] for c in update.get('found', []))}")


print("\n" + ask(args.question, args.role, args.user, show)["answer"])
