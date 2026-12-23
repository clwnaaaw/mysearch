# Proposal: Local full-text search engine (mysearch)
Author: Azizbek Ravshanov (@clwnaaaw)

## Problem
`grep` lists every match in file order with no ranking, and it misses Uzbek
words written in the other script (`salom` vs `салом`). Search servers
like Elasticsearch are too heavy for a notes folder.

## Objective (SMART)
By Dec 25: a Python package with an inverted index and BM25 ranking, a CLI
(`index`, `query`), 10+ tests and a README, tagged v0.1.0; review 1 PR.

## Scope
IN:    tokenizer, index, BM25, CLI, tests, README, CI
OUT:   GUI, web crawling, AI search, PDF and Word files
COULD: phrase queries, Uzbek Latin/Cyrillic tokenizer

## Risks & plan B
- Too big for two weeks
  -> ship the core, move COULD items to open issues
- BM25 scores look wrong
  -> compare with the `rank_bm25` package on a small test set
