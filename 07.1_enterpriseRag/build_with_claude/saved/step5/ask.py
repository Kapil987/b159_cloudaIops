"""
uv run ask.py --role public "your question"
uv run ask.py --role manager "your question"
"""
import argparse

from app.access import CAN_READ
from app.answer import ask

parser = argparse.ArgumentParser()
parser.add_argument("question")
parser.add_argument("--role", choices=CAN_READ, default="public")
args = parser.parse_args()

result = ask(args.question, args.role)
print(f"role: {args.role}")
for c in result["found"]:
    print(f"found  {c['access']:8} {c['source']}")
print("\n" + result["answer"])
