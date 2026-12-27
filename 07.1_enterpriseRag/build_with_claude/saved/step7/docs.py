"""
uv run docs.py samples                                       load the sample documents, except the refund policy
uv run docs.py upload FILE --access public --role staff
uv run docs.py approve 4 --role manager
uv run docs.py reject 4 --role manager
uv run docs.py list
"""
import argparse

from app.documents import decide, upload
from app.store import database

SAMPLES = {
    "sample_docs/public/baggage_policy.txt": "public",
    "sample_docs/staff/disruption_codes.txt": "staff",
    "sample_docs/manager/compensation_limits.txt": "manager",
}

parser = argparse.ArgumentParser()
parser.add_argument("action", choices=["samples", "upload", "approve", "reject", "list"])
parser.add_argument("target", nargs="?", help="a file or a document number")
parser.add_argument("--access", default="public")
parser.add_argument("--role", default="staff")
args = parser.parse_args()

if args.action == "samples":
    for path, access in SAMPLES.items():
        print(upload(path, access, "manager"))
elif args.action == "upload":
    print(upload(args.target, args.access, args.role))
elif args.action in ("approve", "reject"):
    print(decide(int(args.target), args.role, args.action == "approve"))
else:
    with database() as db:
        for d in db.execute("SELECT * FROM documents ORDER BY id"):
            print(f"{d['id']:3}  {d['name']:26} v{d['version']}  {d['access']:8} {d['status']}")
