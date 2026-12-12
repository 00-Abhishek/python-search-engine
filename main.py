"""Run the search demo, index files or query a saved collection."""
import argparse
from html import escape
import json
from pathlib import Path

from engine import Index
from web import serve


def sample():
    return Index(json.loads(Path(__file__).with_name("collection.json").read_text(encoding="utf-8")))


def render(index, params):
    query = params.get("example", params.get("q", '"search engine"'))
    strict = "all" in params
    matches = index.search(query, require_all=strict)
    items = "".join(f"""<article><span class="score">{hit.score:.3f}</span>
        <h3>{escape(hit.title)}</h3><p>{escape(hit.snippet)}</p></article>""" for hit in matches)
    if not items:
        items = "<p>No matches. Try fewer words or remove the quotes.</p>"
    checked = "checked" if strict else ""
    return f"""<div class="kicker">{len(index.documents)} documents · {len(index.postings)} unique terms</div>
    <h1>Search your collection</h1><p>Use double quotes to find words in order.</p>
    <section><form method="post"><div class="row">
    <input name="q" aria-label="Search query" required maxlength="300" value="{escape(query)}">
    <button>Search</button></div>
    <p><label><input type="checkbox" name="all" {checked}> Require every word</label></p>
    <div class="row"><button class="alt" name="example" value="machine learning">machine learning</button>
    <button class="alt" name="example" value="&quot;machine learning&quot;">"machine learning"</button>
    <button class="alt" name="example" value="दिल्ली">दिल्ली</button></div></form></section>
    <small>Showing {len(matches)} · TF-IDF cosine similarity</small><section>{items}</section>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", choices=["demo", "index", "search", "serve"], default="demo")
    parser.add_argument("text", nargs="?", help="folder to index or query to search")
    parser.add_argument("--db", type=Path, help="read or write a JSON index")
    parser.add_argument("--phrase", action="store_true")
    parser.add_argument("--all", action="store_true", help="require every query term")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--port", type=int, default=8051)
    args = parser.parse_args()
    try:
        if args.action == "index":
            if not args.text:
                parser.error("Supply a folder of .txt or .md files.")
            index = Index.from_folder(args.text)
            target = args.db or Path("index.json")
            if target.exists() and json.loads(target.read_text(encoding="utf-8")).get("version") != 1:
                parser.error("Choose a new index file.")
            index.save(target)
            print(f"Saved {len(index.documents)} documents to {target}")
            return
        index = Index.load(args.db) if args.db else sample()
        if args.action == "serve":
            return serve("Folio Search", "#126358", lambda p: render(index, p), args.port)
        query = args.text or "machine learning"
        if args.phrase:
            query = f'"{query}"'
        hits = index.search(query, args.limit, args.all)
        print(f"{query} | showing {len(hits)} matches")
        for hit in hits:
            print(f"{hit.score:.3f}  {hit.title}\n       {hit.snippet}")
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
