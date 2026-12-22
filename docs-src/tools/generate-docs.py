#!/usr/bin/env python3
"""Generate pages/docs.html from pages/docs.src.html and the Emden source.

Run by docs-src/build.py: generate-docs.py CHECKOUT RELEASE

The API reference is extracted from the checkout's src/*.goose (public declarations only,
private `detail_` members hidden) and joined with tools/api_descriptions.py. Guide listings
and their recorded output come from docs-src/guide (see tools/check-guides.sh).
"""
import html
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "tools"))
from api_descriptions import D, GROUPS  # noqa: E402

REPOSITORY = "https://github.com/nicodes/emden"
FILES = ["world", "query", "commands", "changes", "spatial", "bulk", "each"]


def esc(text):
    return html.escape(text, quote=False)


def inline(text):
    """Backtick spans to <code>, escaping the rest."""
    parts = re.split(r"`([^`]*)`", text)
    return "".join(esc(p) if i % 2 == 0 else f"<code>{esc(p)}</code>" for i, p in enumerate(parts))


def parse(checkout):
    items = []  # dicts: kind, name, key, signature, file, line
    seen = {}
    for stem in FILES:
        lines = (checkout / "src" / f"{stem}.goose").read_text(encoding="utf-8").splitlines()
        index = 0
        while index < len(lines):
            line = lines[index]
            match = re.match(r"^(?:inline\s+)?(fn|struct|enum)\s+(\w+)", line)
            if not match or match.group(2).lower().startswith("detail"):
                index += 1
                continue
            kind, name = match.groups()
            start = index
            if kind == "fn":
                signature = line.rstrip().removesuffix("{").rstrip()
                end = index
            else:
                block = [line]
                depth = line.count("{") - line.count("}")
                while depth > 0:
                    index += 1
                    block.append(lines[index])
                    depth += lines[index].count("{") - lines[index].count("}")
                end = index
                kept = [b for b in block if not re.match(r"^\s*detail_\w+\s*:", b) and not b.lstrip().startswith("//")]
                if len(kept) != len(block) - sum(b.lstrip().startswith("//") for b in block):
                    kept.insert(len(kept) - 1, "    // private fields omitted")
                signature = "\n".join(kept)
            count = seen.get(name, 0) + 1
            seen[name] = count
            items.append(dict(kind=kind, name=name, ordinal=count, signature=signature, file=stem, line=start + 1))
            index = end + 1
    for item in items:
        item["key"] = item["name"] if seen[item["name"]] == 1 else f"{item['name']}#{item['ordinal']}"
    return items


def render_item(item, ref):
    entry = D[item["key"]]
    anchor = entry["id"] or (f"type-{item['name'].lower()}" if item["kind"] != "fn" else f"fn-{item['name']}")
    if item["kind"] != "fn" and item["name"] == "world":
        anchor = "type-world"
    source = f"{REPOSITORY}/blob/{ref}/src/{item['file']}.goose#L{item['line']}"
    label = "type" if item["kind"] != "fn" else "function"
    out = [f'<div class="api-entry" id="{anchor}">',
           f'<h4><code>{esc(item["name"])}</code><span>{label}</span><a href="{source}">src/{item["file"]}.goose:{item["line"]}</a></h4>',
           f'<pre class="sig" tabindex="0"><code>{esc(item["signature"])}</code></pre>',
           f'<p>{inline(entry["summary"])}</p>']
    facts = []
    if entry["params"]:
        facts.append("<dt>Parameters</dt><dd>" + "".join(f"<div><code>{esc(n)}</code> {inline(t)}</div>" for n, t in entry["params"]) + "</dd>")
    if entry["returns"]:
        facts.append(f"<dt>Returns</dt><dd>{inline(entry['returns'])}</dd>")
    if entry["errors"]:
        facts.append(f"<dt>Errors</dt><dd>{inline(entry['errors'])}</dd>")
    if entry["note"]:
        facts.append(f"<dt>Note</dt><dd>{inline(entry['note'])}</dd>")
    if facts:
        out.append('<dl class="api-facts">' + "".join(facts) + "</dl>")
    out.append("</div>")
    return anchor, "\n".join(out)


def render_api(checkout, ref):
    items = parse(checkout)
    by_key = {i["key"]: i for i in items}
    listed = [k for g in GROUPS for k in g[3]]
    missing = sorted(set(by_key) - set(D))
    extra = sorted((set(D) - set(by_key)) | (set(listed) - set(by_key)))
    unlisted = sorted(set(by_key) - set(listed))
    if missing or extra or unlisted or len(listed) != len(set(listed)):
        sys.exit(f"API descriptions out of sync: missing={missing} extra={extra} ungrouped={unlisted}")
    ids = set()
    sections = []
    index_rows = []
    for gid, title, blurb, keys in GROUPS:
        rendered = []
        links = []
        for key in keys:
            anchor, markup = render_item(by_key[key], ref)
            assert anchor not in ids, anchor
            ids.add(anchor)
            rendered.append(markup)
            name = by_key[key]["name"]
            links.append(f'<a href="#{anchor}">{esc(name + ("<>" if by_key[key]["signature"].startswith(("struct " + name + "<", "enum " + name + "<")) else ""))}</a>')
        sections.append(f'<h3 id="api-{gid}">{esc(title)}</h3>\n<p>{esc(blurb)}</p>\n' + "\n".join(rendered))
        index_rows.append(f'<div><dt><a href="#api-{gid}">{esc(title)}</a></dt><dd>{" ".join(links)}</dd></div>')
    index = '<dl class="api-map api-index">' + "".join(index_rows) + "</dl>"
    return index, "\n".join(sections), len(items)


def render_listing(name, base):
    code = (base / "guide" / f"{name}.goose").read_text(encoding="utf-8").rstrip("\n")
    return (f'<div class="listing"><div class="listing-bar"><strong><span class="file-icon" aria-hidden="true"></span>{name}.goose</strong>'
            f'<button type="button" class="copy" data-copy aria-label="Copy {name}.goose" hidden></button></div>'
            f'<pre tabindex="0"><code>{html.escape(code, quote=False)}</code></pre></div>')


def render_run(name, base, command=None):
    output = (base / "guide" / f"{name}.out").read_text(encoding="utf-8").rstrip("\n")
    command = command or f"goose run {name}.goose"
    return (f'<figure class="output"><figcaption class="command-bar"><span class="terminal-prompt" aria-hidden="true">$</span>'
            f'<code>{esc(command)}</code><button type="button" class="copy" data-copy aria-label="Copy command" hidden></button></figcaption>'
            f'<pre>{html.escape(output, quote=False)}</pre></figure>')


def main():
    checkout = Path(sys.argv[1]).resolve(strict=True)
    ref = sys.argv[2]
    base = root
    source = (base / "pages" / "docs.src.html").read_text(encoding="utf-8")
    index, api, count = render_api(checkout, ref)
    source = source.replace("<!--api-index-->", index).replace("<!--api-->", api).replace("@REF@", ref).replace("@SHORT@", ref)
    source = re.sub(r"<!--listing:(\w+)-->", lambda m: render_listing(m.group(1), base), source)
    source = re.sub(r"<!--run:(\w+)(?::([^>]*))?-->", lambda m: render_run(m.group(1), base, m.group(2)), source)
    (base / "pages" / "docs.html").write_text(source, encoding="utf-8")
    print(f"Wrote docs.html with {count} API items at {ref}")


main()
