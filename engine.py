"""Positional inverted index and sparse TF-IDF cosine retrieval."""
from collections import Counter, defaultdict
from dataclasses import dataclass
import json
from math import log, sqrt
from pathlib import Path
import re
import unicodedata


def tokenize(text):
    """Keep combining marks attached, including Hindi vowel signs."""
    current = []
    for c in unicodedata.normalize("NFC", text.casefold()):
        if c.isalnum() or (current and unicodedata.category(c).startswith("M")):
            current.append(c)
        elif current:
            yield "".join(current)
            current = []
    if current:
        yield "".join(current)


@dataclass(frozen=True)
class Match:
    title: str
    score: float
    snippet: str


class Index:
    def __init__(self, documents, postings=None):
        self.documents = dict(documents)
        if postings is None:
            postings = defaultdict(dict)
            for title, text in self.documents.items():
                for offset, token in enumerate(tokenize(text)):
                    postings[token].setdefault(title, []).append(offset)
        self.postings = dict(postings)
        n = len(self.documents)
        self.idf = {t: 1 + log((n + 1) / (len(p) + 1)) for t, p in self.postings.items()}
        squared = Counter()
        for token, hits in self.postings.items():
            for title, positions in hits.items():
                squared[title] += self.weight(token, len(positions)) ** 2
        self.norms = {d: sqrt(v) for d, v in squared.items()}

    def weight(self, term, count):
        return (1 + log(count)) * self.idf[term]

    @classmethod
    def from_folder(cls, folder):
        root = Path(folder)
        if not root.is_dir():
            raise ValueError(f"Folder not found: {root}")
        documents = {}
        for path in sorted(root.rglob("*")):
            rel = path.relative_to(root)
            if any(part.startswith(".") for part in rel.parts) or path.is_symlink():
                continue
            if path.is_file() and path.suffix.lower() in {".txt", ".md"}:
                if not path.resolve().is_relative_to(root.resolve()):
                    continue
                documents[rel.as_posix()] = path.read_text(encoding="utf-8-sig")
        if not documents:
            raise ValueError("No UTF-8 .txt or .md files found.")
        return cls(documents)

    def save(self, path):
        data = {"version": 1, "documents": self.documents, "postings": self.postings}
        Path(path).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data.get("version") != 1:
            raise ValueError("Rebuild this index with the index command.")
        return cls(data["documents"], data["postings"])

    def phrase_hits(self, phrase):
        """Shift each term's positions back to the possible phrase starts."""
        candidates = set(self.postings.get(phrase[0], {}))
        for t in phrase[1:]:
            candidates.intersection_update(self.postings.get(t, {}))
        for title in candidates:
            starts = set(self.postings[phrase[0]][title])
            for shift, token in enumerate(phrase[1:], 1):
                starts.intersection_update(i - shift for i in self.postings[token][title])
                if not starts:
                    break
            if starts:
                yield title

    def search(self, query, limit=10, require_all=False):
        if limit < 1:
            raise ValueError("Limit must be positive.")
        parts = query.replace("“", '"').replace("”", '"').split('"')
        if len(parts) % 2 == 0:
            raise ValueError("Close the double quote to finish the phrase.")
        phrases = [list(tokenize(p)) for p in parts[1::2]]
        if any(not p for p in phrases):
            raise ValueError("A phrase needs at least one word.")
        terms = Counter(tokenize(query))
        if not terms:
            return []
        weights = {t: self.weight(t, c) for t, c in terms.items() if t in self.idf}
        qnorm = sqrt(sum(w * w for w in weights.values()))
        scores = Counter()
        for term, weight in weights.items():
            for title, offsets in self.postings[term].items():
                scores[title] += weight * self.weight(term, len(offsets))
        candidates = set(scores)
        if require_all:
            for t in terms:
                candidates.intersection_update(self.postings.get(t, {}))
        for phrase in phrases:
            candidates.intersection_update(self.phrase_hits(phrase))
        ranked = sorted(((scores[d] / (self.norms[d] * qnorm), d) for d in candidates),
                        key=lambda pair: (-pair[0], pair[1]))
        results = []
        for score, title in ranked[:limit]:
            text = " ".join(self.documents[title].split())
            pos = min((text.casefold().find(t) for t in terms if t in text.casefold()), default=0)
            start = max(0, pos - 48)
            snippet = ("… " if start else "") + text[start:start+205]
            results.append(Match(title, score, snippet + ("…" if len(text) > start + 205 else "")))
        return results
