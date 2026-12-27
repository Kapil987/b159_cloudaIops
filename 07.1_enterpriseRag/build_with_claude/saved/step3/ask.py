"""
uv run ask.py --no-rag "DX-407"           the model alone
uv run ask.py --meaning-only "DX-407"     step 1 search
uv run ask.py "DX-407"                    meaning + exact words
"""
import argparse
import re

from app.answer import ask
from app.models import chat

parser = argparse.ArgumentParser()
parser.add_argument("question")
parser.add_argument("--no-rag", action="store_true", help="ask the model without our documents")
parser.add_argument("--meaning-only", action="store_true", help="switch off the exact word search")
args = parser.parse_args()

if args.no_rag:
    print(chat("You are a helpful airline assistant.", args.question))
else:
    result = ask(args.question, args.meaning_only)
    for c in result["found"]:
        print("found ", c["source"], *re.findall(r"DX-\d+", c["text"]))
    print("\n" + result["answer"])
