# Folio Search

Search a folder of UTF-8 text and Markdown documents. The offline demo includes ten short articles in English and Hindi. Requires Python 3.10+ with the standard library.

## Try it

```powershell
python main.py
python main.py search "machine learning" --phrase
python main.py serve
```

Open [the browser demo](http://127.0.0.1:8051). Compare the two machine learning buttons. The free-text query also finds the weather article, where the words occur apart. The quoted query only finds adjacent words in order.

## Search your own notes

```powershell
python main.py index "D:\Notes" --db notes.local.json
python main.py search "exam timetable" --all --db notes.local.json --limit 5
python main.py serve --db notes.local.json
python -m unittest -v
```

The index contains full document text. Keep it private and rebuild it after editing files. Dot-prefixed paths and symbolic links are skipped. Supply an explicit index path when reading a saved index. The default is the sample collection.

## How ranking works

1. Normalize case and Unicode. Each term maps to documents and zero-based token positions.
2. Combine unquoted terms using OR, or AND with `--all`. Every quoted phrase is mandatory. Shift each posting by its word offset and intersect the possible phrase starts.
3. Weight terms by `(1 + ln(tf)) × (1 + ln((N + 1)/(df + 1)))`. Rank by cosine similarity between query and document vectors, then by filename. Scores describe similarity, not probability.

The collection fits in memory. The engine does not crawl the web, stem words or correct spelling.

## Reading

Inspired by Arden Dertat’s series on [indexing](https://www.ardendertat.com/2011/05/30/how-to-implement-a-search-engine-part-1-create-index/), [queries](https://www.ardendertat.com/2011/05/31/how-to-implement-a-search-engine-part-2-query-index/) and [ranking](https://www.ardendertat.com/2011/07/17/how-to-implement-a-search-engine-part-3-ranking-tf-idf/).
