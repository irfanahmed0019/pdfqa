#!/usr/bin/env python3
"""Ask questions about a PDF. Retrieval only, no API keys, no downloads.

Usage:
    python pdfqa.py paper.pdf "What optimizer was used?"
    python pdfqa.py paper.pdf            # interactive, empty line to quit
"""
import math
import re
import sys
from collections import Counter

from pypdf import PdfReader

STOP = set("""a an the and or of to in on for with is are was were be been it its this that
these those as at by from which what who whom how why when where do does did can could
should would will than then there their they we our you your i not no yes if but so such
also into over under about between each per via using used use""".split())

CHUNK_WORDS = 120   # size of one chunk
OVERLAP = 30        # words shared between neighbouring chunks


def tokenize(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [stem(w) for w in words if w not in STOP and len(w) > 1]


def stem(w):
    # very small suffix stripper, good enough to match "training" with "trained"
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[: -len(suf)]
    return w


def load_chunks(path):
    """Return a list of (page_number, text). Chunks never cross a page,
    so every answer can point at one page."""
    reader = PdfReader(path)
    chunks = []
    for i, page in enumerate(reader.pages, start=1):
        text = re.sub(r"\s+", " ", page.extract_text() or "").strip()
        words = text.split()
        step = CHUNK_WORDS - OVERLAP
        for start in range(0, max(len(words), 1), step):
            piece = " ".join(words[start:start + CHUNK_WORDS])
            if len(piece.split()) >= 15:
                chunks.append((i, piece))
            if start + CHUNK_WORDS >= len(words):
                break
    return chunks


class BM25:
    def __init__(self, docs, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(d) for d in docs]
        self.len = [len(d) for d in docs]
        self.avg = sum(self.len) / max(len(docs), 1)
        df = Counter()
        for d in docs:
            df.update(set(d))
        n = len(docs)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def score(self, query, i):
        s = 0.0
        for t in query:
            f = self.tf[i].get(t, 0)
            if f:
                denom = f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg)
                s += self.idf[t] * f * (self.k1 + 1) / denom
        return s


def best_sentences(chunk_text, query, idf, n=2):
    # Pick the sentences inside a chunk that share the most (rare) words with the
    # question. Rare words count more, so "optimizer" beats "trained".
    sents = re.split(r"(?<=[.!?])\s+", chunk_text)
    q = set(query)
    scored = []
    for s in sents:
        hit = q & set(tokenize(s))
        scored.append((sum(idf.get(t, 0) for t in hit) / (1 + 0.02 * len(s.split())), s))
    scored.sort(key=lambda x: -x[0])
    return [s for sc, s in scored[:n] if sc > 0]


def answer(question, chunks, index, top_k=3, min_score=3.0):
    q = tokenize(question)
    ranked = sorted(range(len(chunks)), key=lambda i: -index.score(q, i))[:top_k]
    ranked = [i for i in ranked if index.score(q, i) > 0]
    if not ranked or index.score(q, ranked[0]) < min_score:
        return None
    out = []
    for i in ranked:
        page, text = chunks[i]
        out.append({"page": page, "score": round(index.score(q, i), 2),
                    "sentences": best_sentences(text, q, index.idf) or [text[:200]]})
    return out


def show(result):
    if result is None:
        print("I could not find anything in this PDF that matches the question.\n")
        return
    for r in result:
        print(f"[page {r['page']}, score {r['score']}]")
        for s in r["sentences"]:
            print("  -", s)
    print()


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    chunks = load_chunks(sys.argv[1])
    if not chunks:
        sys.exit("No text found. This may be a scanned PDF; this tool does not do OCR.")
    index = BM25([tokenize(t) for _, t in chunks])
    print(f"Loaded {len(chunks)} chunks.\n", file=sys.stderr)
    if len(sys.argv) > 2:
        show(answer(" ".join(sys.argv[2:]), chunks, index))
        return
    while True:
        try:
            q = input("question> ").strip()
        except EOFError:
            break
        if not q:
            break
        show(answer(q, chunks, index))


if __name__ == "__main__":
    main()
