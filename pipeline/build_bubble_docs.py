"""Build Bubble ingest docs from the local RFI records (records.json + qabank_records.json).

Writes two files next to this script's --out dir:
  stack_docs.json  one markdown doc per stack_name (2 today), each Q&A a "## question" section
  qa_docs.json     one markdown doc per Q&A record (788 today)
Also prints an eval set for retrieval testing: see evals/retrieval/.

Usage: python3 pipeline/build_bubble_docs.py --out /some/dir
"""
import collections, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ["records.json", "qabank_records.json"]


def md(r):
    m = r["metadata"]
    tags = ", ".join(m.get("tags") or [])
    return (f"## {m['question'].strip()}\n\n{m['answer_plain'].strip()}\n\n"
            f"_id: {r['id']} · stack: {m.get('stack_name')} · "
            f"updated: {str(m.get('last_updated_date', ''))[:10]} · tags: {tags}_\n")


def main(out):
    recs = []
    for f in FILES:
        for r in json.load(open(os.path.join(HERE, f))):
            r["_file"] = f
            recs.append(r)
    by = collections.defaultdict(list)
    for r in recs:
        by[r["metadata"].get("stack_name") or "Unstacked"].append(r)
    stacks = [{"stack": k, "title": f"RFI Library — {k}", "n": len(v),
               "content": f"# RFI Library — {k}\n\n" + "\n".join(md(r) for r in v)}
              for k, v in sorted(by.items())]
    qas = []
    for r in recs:
        d = str(r["metadata"].get("last_updated_date") or "")[:10]
        qas.append({"id": r["id"], "title": r["metadata"]["question"].strip()[:200],
                    "content": md(r).replace("## ", "# ", 1),
                    "stack": r["metadata"].get("stack_name"), "file": r["_file"],
                    "date": (d if len(d) == 10 else "2026-11-11") + "T00:00:00Z"})
    os.makedirs(out, exist_ok=True)
    json.dump(stacks, open(os.path.join(out, "stack_docs.json"), "w"))
    json.dump(qas, open(os.path.join(out, "qa_docs.json"), "w"))
    print(f"{len(recs)} records -> {len(stacks)} stack docs, {len(qas)} Q&A docs in {out}")
    assert len({r['id'] for r in recs}) == len(recs), "duplicate record ids"


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(HERE, "..", "build"))
