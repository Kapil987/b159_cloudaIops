"""
uv run ask.py --role public "your question"
uv run ask.py --role manager "your question"
uv run ask.py --role public --no-filter "your question"    show the leak
"""
import argparse

from app.access import CAN_READ
from app.answer import ask

parser = argparse.ArgumentParser()
parser.add_argument("question")
parser.add_argument("--role", choices=CAN_READ, default="public")
parser.add_argument("--no-filter", action="store_true", help="search everything, like step 3 did")
args = parser.parse_args()

result = ask(args.question, "manager" if args.no_filter else args.role)
print(f"role: {args.role}   filter: {'OFF' if args.no_filter else 'on'}")
for c in result["found"]:
    print(f"found  {c['access']:8} {c['source']}")
print("\n" + result["answer"])
