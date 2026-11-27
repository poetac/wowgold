# Market research updates

`updates/<stamp>.yaml`: one file per update. Each finding has evidence, a confidence, and an exact patch to
`config/`. Status: pending, accepted, ignored, error.

`decisions.jsonl`: append-only log of every decision (what, when, who, why). Future sessions read this to
learn which kinds of findings you trust.

How to trigger and decide: see `docs/RUNBOOK.md` ("Market research update").
