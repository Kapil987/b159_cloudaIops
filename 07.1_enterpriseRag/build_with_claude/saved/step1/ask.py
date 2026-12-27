"""
uv run ask.py --no-rag "your question"    the model alone
uv run ask.py "your question"             with our documents
"""
import argparse

from app.answer import ask
from app.models import chat

parser = argparse.ArgumentParser()
parser.add_argument("question")
parser.add_argument("--no-rag", action="store_true", help="ask the model without our documents")
args = parser.parse_args()

if args.no_rag:
    print(chat("You are a helpful airline assistant.", args.question))
else:
    result = ask(args.question)
    for c in result["found"]:
        print("found ", c["source"])
    print("\n" + result["answer"])
