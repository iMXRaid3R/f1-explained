# Plan

## Done
- [x] Repo scaffold, packaging, CI workflow
- [x] `f1 explain`, `f1 why-pit`, `f1 glossary` working against fixtures
- [x] 27 offline tests
- [x] Switched setup, tests and CI to uv (`uv sync`, `uv run pytest`, committed `uv.lock`)
- [x] Test `http_fetch` error handling (fake `requests.get` via `monkeypatch`); non-list responses now raise `OpenF1Error`

## Next
- [ ] Capture real OpenF1 responses for one real race and replace the synthetic fixtures
- [ ] Use real gap data (OpenF1 `intervals` endpoint) so `why-pit` doesn't need manual `--gap-ahead`
- [ ] Add `--session` demo and more glossary terms
- [ ] Review README claims against actual behavior
- [ ] Finish `AI_USAGE.md` honestly
- [ ] Check GitHub Actions is green on `main`, then submit the repo link on Canvas

## Stretch
- [ ] Safety car / VSC detection from race control messages
- [ ] Live mode (requires paid OpenF1 access)
