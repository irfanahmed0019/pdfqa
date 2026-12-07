# pdfqa

A small command-line tool that answers questions about a PDF. It finds the
passages that best match your question and prints them with the page number.
It does not need an API key and nothing leaves your machine.

I adapted this from my earlier project
[IntelligentDocu](https://github.com/irfanahmed0019/intelligentdocu), which is a
web app with embeddings, FAISS and Gemini. For this version I kept only the
retrieval idea (chunk the PDF, rank the chunks, cite the page) and made it
small enough to read in one sitting. The code here is new and much simpler.
The embedding and language-model parts are not in it.

## How to run

You need Python 3.9 or newer.

    pip install -r requirements.txt
    python pdfqa.py paper.pdf "Which optimizer was used for training?"

Leave the question out to ask several questions in a row. Press Enter on an
empty line to quit.

To try it on a real paper:

    curl -L -o attention.pdf https://arxiv.org/pdf/1706.03762
    python pdfqa.py attention.pdf "What dropout rate was used?"

Tests: `python -m unittest`

## Example

This is the tool running on the "Attention Is All You Need" paper. The first
question finds the right sentence on page 7. The second has nothing to do with
the paper, so it says so.

![pdfqa running on a sample PDF](docs/example.svg)

Each result is a page, a score, and the one or two sentences in that passage
that match the question best. It is a pointer to where the answer is, not a
written answer.

## Design choices

- BM25, written by hand. The code is about 20 lines, needs no model download, and
  is a good baseline for questions that reuse the document's own words. I did
  not use embeddings because I wanted this to run anywhere with one small
  dependency. In an earlier retrieval test of mine (BEIR SciFact) dense
  retrieval did beat keyword search, so this is the cheap option and probably
  not the most accurate one.
- Chunks of 120 words with 30 words of overlap. Chunks never cross a page,
  so every answer has a single page number. Overlap keeps a sentence from
  being cut in half at a boundary. I picked these numbers up front
  and did not tune them.
- Rare words count more. BM25 already does this for ranking chunks. I do
  the same when choosing sentences inside a chunk. Without it, a question
  about the "optimizer" returned sentences that only repeated the word
  "trained". I found that while testing and fixed it.
- A tiny stemmer. It strips endings like "ing" and "ed" so "trained" matches
  "training". It is crude and will get some words wrong.
- It can say "no match". If the best score is under 3.0 it says it found
  nothing, instead of showing weak results. The threshold came from testing on
  one paper, so it may need changing for other documents.

## One case where it fails

I tested on the "Attention Is All You Need" paper. This one fails:

    python pdfqa.py attention.pdf "How many attention heads does the base model use?"

The answer is on page 5: "we employ h = 8 parallel attention layers, or
heads." The tool does not return it. It returns pages 13, 15 and 9, which
talk about attention heads in other ways (figures about what the heads look
at, and a table about changing the number of heads).

The reason is that the question and the answer share only the word "heads".
The paper never says "base model" or "how many" next to that sentence, and
keyword matching has no idea that "h = 8" means a count. Longer questions
that reuse the paper's own wording do work, for example "How many parallel
attention layers or heads are used?" finds page 5. A dense embedding model
would likely handle the first question better. That is the main thing I would
add next.

Other limits I know about:

- Scanned PDFs have no text to read. The tool says so and stops. There is no OCR.
- Tables and equations come out of the PDF as messy text, so answers from
  tables are unreliable.
- It does not write an answer. It only shows passages.
- Questions like "who wrote this paper" return nothing, because the question
  uses a word ("wrote") that the page does not.
