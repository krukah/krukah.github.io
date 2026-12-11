"""Turn the extractor's raw declarations into atlas/data.json: sources, dependencies, and their closures."""
import json
import pathlib
import re
import subprocess
import sys

root = pathlib.Path(sys.argv[1])
raw = json.load(open(sys.argv[2]))
out = sys.argv[3]

AUXILIARY = {
    "casesOn", "rec", "recOn", "below", "brecOn", "binductionOn", "ibelow", "ind", "noConfusion", "noConfusionType",
    "ctorIdx", "ctorElim", "elim", "injEq", "inj", "sizeOf_spec", "ext_iff", "ext",
}
TYPES = ("structure", "class")


def read_review(path):
    """Chapters, file notes, headlines and the map, all from docs/review.md, so the atlas follows the guide."""
    text = path.read_text()
    chapters, notes, current, last = [], {}, None, None
    for line in text.split("\n"):
        if m := re.match(r"^## (\d+) · (.+)$", line):
            current = {"n": int(m[1]), "title": m[2], "files": []}
            chapters.append(current)
        elif line.startswith("## "):
            current = None
        elif current is not None and line.startswith("  ") and last is not None and line.strip():
            # A wrapped bullet: its text continues the note, and any file it links joins the chapter.
            notes[last] = (notes[last] + " " + line.strip()).strip()
            for link in re.findall(r"\]\(\.\./src/(Mccfr/[^)]+\.lean)\)", line):
                if link not in current["files"]:
                    current["files"].append(link)
                    notes.setdefault(link, "")
        elif current is not None:
            last = None
            for link, note in re.findall(r"\]\(\.\./src/(Mccfr/[^)]+\.lean)\)(?::\s*(.*))?", line):
                current["files"].append(link)
                notes[link] = (note or "").strip()
                last = link
    headlines = re.findall(r"^#print axioms (\S+)$", text, re.M)
    block = re.search(r"```mermaid\n(.*?)```", text, re.S)
    return chapters, notes, headlines, read_map(block[1] if block else "")


def read_map(source):
    """The review diagram as nested folders (subgraphs), file nodes, and edges between any of them."""
    parts, order, seen, edges, stack = {}, [], {}, [], []
    for line in source.split("\n"):
        line = line.strip()
        if m := re.match(r'^subgraph (\w+)\["?(.+?)"?\]$', line):
            parent = stack[-1] if stack else None
            parts[m[1]] = {"id": m[1], "title": m[2], "parent": parent, "items": []}
            if parent:
                parts[parent]["items"].append(m[1])
            stack.append(m[1])
            continue
        if line == "end":
            stack.pop()
            continue
        if not line or line.startswith("flowchart"):
            continue
        stages = []
        for stage in line.split("-->"):
            ids = []
            for item in stage.split(" & "):
                m = re.match(r'^\s*(\w+)(?:\["?(.+?)"?\])?\s*$', item)
                if not m:
                    continue
                ids.append(m[1])
                if m[1] not in seen or (m[2] and seen[m[1]]["label"] is None):
                    seen.setdefault(m[1], {"id": m[1], "label": None, "parent": stack[-1] if stack else None})
                    if m[2]:
                        seen[m[1]]["label"] = m[2]
                    if m[1] not in order:
                        order.append(m[1])
            stages.append(ids)
        edges += [[a, b] for left, right in zip(stages, stages[1:]) for a in left for b in right]
    nodes = {}
    for nid in order:
        if nid in parts:
            continue
        node = seen[nid]
        node["label"] = node["label"] or nid
        nodes[nid] = node
        if node["parent"]:
            parts[node["parent"]]["items"].append(nid)
    # Keep each part's items in the order the diagram mentions them.
    rank = {x: i for i, x in enumerate(order + list(parts))}
    for part in parts.values():
        part["items"].sort(key=lambda x: rank.get(x, 0))
    return {"parts": parts, "nodes": nodes, "edges": edges, "roots": [k for k, v in parts.items() if not v["parent"]]}


chapters, notes, headlines, graph = read_review(root / "docs/review.md")
chapter_of = {f: c["n"] for c in chapters for f in c["files"]}

decls = [d for d in raw if d["kind"] != "recursor" and d["name"].split(".")[-1] not in AUXILIARY]
by = {d["name"]: d for d in decls}

# Members of a type: fields and constructors sit inside its source range; a structure's `mk` is dropped.
for d in decls:
    parent = by.get(d["name"].rsplit(".", 1)[0]) if "." in d["name"] else None
    if not parent or parent["module"] != d["module"] or not parent["line"] <= d["line"] <= parent["end"]:
        continue
    d["parent"] = parent["name"]
    if d["kind"] == "constructor" and d["name"].endswith(".mk") and parent["kind"] in TYPES:
        d["drop"] = True
    elif parent["kind"] in TYPES:
        d["kind"] = "field"
decls = [d for d in decls if not d.get("drop")]
by = {d["name"]: d for d in decls}

sources = {}
for d in decls:
    path = d["module"].replace(".", "/") + ".lean"
    lines = sources.setdefault(path, (root / "src" / path).read_text().split("\n"))
    d["file"] = path
    d["source"] = "\n".join(lines[d["line"] - 1 : d["end"]]).rstrip()
    d["states"] = sorted(n for n in set(d["states"]) if n in by and n != d["name"])
    d["proof"] = sorted(n for n in set(d["proof"]) if n in by and n != d["name"] and n not in d["states"])
    if d["file"] in chapter_of:
        d["chapter"] = chapter_of[d["file"]]
    if d["name"] in headlines:
        d["headline"] = True

users = {d["name"]: set() for d in decls}
for d in decls:
    for n in d["states"] + d["proof"]:
        users[n].add(d["name"])


def closure(name, step):
    seen, stack = set(), [name]
    while stack:
        for n in step(stack.pop()):
            if n not in seen:
                seen.add(n)
                stack.append(n)
    return seen


for d in decls:
    d["usedBy"] = sorted(users[d["name"]])
    d["depth"] = len(closure(d["name"], lambda n: by[n]["states"] + by[n]["proof"]))
    d["reach"] = len(closure(d["name"], lambda n: users[n]))


def git(*args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True).stdout.strip()


files = sorted({d["file"] for d in decls})
first_decl = {}
for d in sorted(decls, key=lambda d: (d["file"], d["line"])):
    first_decl.setdefault(d["file"], d["name"])


def base_of(part_id):
    """The folder a diagram part stands for: a title `X` names `X/` beside `X.lean` (every folder has its file), under
    its parent's folder; an older title may still spell `X/` out."""
    if part_id is None:
        return "Mccfr/"
    part = graph["parts"][part_id]
    parent = base_of(part["parent"])
    for x in reversed(part["title"].split(" · ")):
        folder = parent + x.rstrip("/") + "/"
        if any(f.startswith(folder) for f in files):
            return folder
    return parent


def tokens(label, base, near, title=False):
    """A label's parts: files (`Mass`, `Info/Menu`, `Choice/Suffix`), folders (`Game/`), declarations."""
    out = []
    for raw in label.split(" · "):
        raw = raw.strip()
        if m := re.match(r"^(.*?)\{(.+)\}$", raw):
            expanded = [m[1] + x.strip() for x in m[2].split(",")]
        else:
            expanded = [raw]
        for text in expanded:
            if re.match(r"^[a-z]", text) and "/" not in text:
                hits = [d for d in decls if d["name"].endswith("." + text) or d["name"] == text]
                hits.sort(key=lambda d: (d["file"] not in near, len(d["name"])))
                out.append({"text": text, "kind": "decl", "ref": hits[0]["name"] if hits else None})
            elif text.endswith("/"):
                inside = [f for f in files if f.startswith(base + text)]
                out.append({"text": text, "kind": "folder", "ref": inside[0] if inside else None, "files": inside})
            elif text.endswith(".lean"):
                out.append({"text": text, "kind": "file", "ref": base + text if base + text in files else None})
            elif " " in text:
                out.append({"text": text, "kind": "text", "ref": None})
            elif title:
                # A box is `X.lean` with `X/` beside it; an umbrella `X.lean` has no declarations, so the box is its folder.
                inside = [f for f in files if f.startswith(base + text + "/")]
                if base + text + ".lean" in files:
                    out.append({"text": text, "kind": "file", "ref": base + text + ".lean"})
                elif inside:
                    out.append({"text": text, "kind": "folder", "ref": inside[0], "files": inside})
                else:
                    out.append({"text": text, "kind": "text", "ref": None})
            else:
                path = next((c for c in (base + text + ".lean", "Mccfr/" + text + ".lean") if c in files), None)
                path = path or next((f for f in files if f.startswith(base) and f.endswith("/" + text + ".lean")), None)
                out.append({"text": text, "kind": "file", "ref": path})
    return out


for part in graph["parts"].values():
    base = base_of(part["id"])
    part["base"] = base
    part["tokens"] = tokens(part["title"], base_of(part["parent"]), [], title=True)
for node in graph["nodes"].values():
    base = base_of(node["parent"])
    near = [t for t in tokens(node["label"], base, []) if t["kind"] in ("file", "folder")]
    node_files = [f for t in near for f in (t.get("files") or [t["ref"]]) if f]
    node["tokens"] = tokens(node["label"], base, node_files)
    node["files"] = node_files
    chapters_hit = [chapter_of[f] for f in node_files if f in chapter_of]
    if chapters_hit:
        node["chapter"] = min(chapters_hit)
missing = [t["text"] for x in [*graph["nodes"].values(), *graph["parts"].values()] for t in x["tokens"]
           if not t["ref"] and t["kind"] != "text"]
if missing:
    print("map labels that name nothing:", ", ".join(missing))

commit = git("log", "-1", "--format=%h")
dirty = bool(git("status", "--porcelain", "--", "src"))
decls.sort(key=lambda d: (d["file"], d["line"]))
json.dump(
    {"commit": commit + ("+" if dirty else ""), "chapters": chapters, "notes": notes, "graph": graph,
     "firstDecl": first_decl, "decls": decls},
    open(out, "w"),
    ensure_ascii=False,
    separators=(",", ":"),
)
print(f"{len(decls)} declarations -> {out}")
