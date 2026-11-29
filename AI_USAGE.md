# AI Usage

This is a backward-looking, honest log. Update it as you go, not at the end.

## Tools used
- Claude (chat): brainstormed the project idea, planned the structure, drafted the first scaffold.
- Claude Code (CLI): read through the project and added the `http_fetch` error-handling tests.

## Where AI helped
- Chose the project scope (`explain` + `why-pit` + `glossary`) and the offline-testable design (injectable `fetch`).
- Drafted the initial modules, tests, CI workflow, and docs.
- 2026-11-29, Claude Code: asked for tests of `http_fetch` error handling. It added 5 tests that swap in a fake `requests.get` with pytest's `monkeypatch` (success, connection error, HTTP error, bad JSON, non-list response).

## Where AI was wrong or needed fixing
*(Fill this in honestly. Examples to look for: invented API fields, wrong pit-lap matching, over-confident strategy claims.)*
- The original `http_fetch` passed any JSON on unchecked, so an OpenF1 error object (a dict such as `{"detail": ...}`) was treated as data. Claude Code found this while writing the tests, and it now raises `OpenF1Error`.
- Known to verify: the tyre-life numbers in `strategy.py` are teaching heuristics, not real team data.
- Known to verify: the fixture data is synthetic and OpenF1 field names should be checked against real responses.

## What I would change
*(Fill in at the end.)*

## Understanding check
I read and can explain every file in `src/`. *(Only keep this line once it is true.)*
