"""Export every record (id + metadata, no vectors) from the loopio-library-2 Pinecone index.

Needed to move the ~1,509 Loopio-only records into Bubbles: they exist nowhere else.
Key: PINECONE_API_KEY in ~/.config/rfi-system-helper/keys.env. A key only opens indexes in its
own Pinecone project, so set PINECONE_INDEX_HOST to the copy that key belongs to.

Usage: PINECONE_INDEX_HOST=https://<index-host> python3 pipeline/export_pinecone.py out.json
"""
import json, os, sys, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import query  # INDEX_HOST (honours PINECONE_INDEX_HOST) and NAMESPACE

key = next(l.split("=", 1)[1].strip().strip('"')
           for l in open(os.path.expanduser("~/.config/rfi-system-helper/keys.env"))
           if l.startswith("PINECONE_API_KEY"))
H = {"Api-Key": key, "X-Pinecone-API-Version": "2025-04"}


def get(path):
    req = urllib.request.Request(query.INDEX_HOST.rstrip("/") + path, headers=H)
    return json.load(urllib.request.urlopen(req))


ids, tok = [], None
while True:
    q = {"namespace": query.NAMESPACE, "limit": 100} | ({"paginationToken": tok} if tok else {})
    r = get("/vectors/list?" + urllib.parse.urlencode(q))
    ids += [v["id"] for v in r.get("vectors", [])]
    tok = (r.get("pagination") or {}).get("next")
    if not tok:
        break
recs = []
for i in range(0, len(ids), 100):
    q = urllib.parse.urlencode([("ids", x) for x in ids[i:i + 100]] + [("namespace", query.NAMESPACE)])
    recs += [{"id": k, "metadata": v.get("metadata", {})} for k, v in get("/vectors/fetch?" + q)["vectors"].items()]
json.dump(recs, open(sys.argv[1], "w"))
print("ids:", len(ids), "fetched:", len(recs))
