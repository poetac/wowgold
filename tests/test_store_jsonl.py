"""Store.read_jsonl returns only JSON objects: anything else on a line is skipped and counted, never handed on."""

from __future__ import annotations

import gzip

from wowgold.store import Store


def test_read_jsonl_skips_and_counts_lines_that_are_not_objects(tmp_path):
    st = Store(tmp_path / "data", tmp_path / "cache")
    p = st.root / "inbox" / "x.jsonl"
    p.parent.mkdir(parents=True)
    p.write_text('{"uid": 1}\nnull\n[1, 2]\n42\n"text"\n{"uid": 2, "torn": tr\n\n{"uid": 3}\n', encoding="utf-8")
    rows = st.read_jsonl("inbox/x.jsonl")
    assert rows == [{"uid": 1}, {"uid": 3}]
    assert st.jsonl_skipped == {"inbox/x.jsonl": 5}
    assert st.warnings == ["inbox/x.jsonl: skipped 5 line(s) that are not JSON objects"]
    st.read_jsonl("inbox/x.jsonl")                       # read again: named once, not once per read
    assert len(st.warnings) == 1
    ok = st.root / "ok.jsonl"
    ok.write_text('{"a": 1}\n', encoding="utf-8")
    assert st.read_jsonl("ok.jsonl") == [{"a": 1}] and "ok.jsonl" not in st.jsonl_skipped


def test_read_jsonl_keeps_the_rows_before_a_cut_off_gzip(tmp_path):
    st = Store(tmp_path / "data", tmp_path / "cache")
    whole = gzip.compress(b"".join(b'{"n": %d}\n' % i for i in range(2000)))
    (st.root / "cut.jsonl.gz").write_bytes(whole[: len(whole) // 2])
    rows = st.read_jsonl("cut.jsonl.gz")
    assert all(isinstance(r, dict) for r in rows) and len(rows) < 2000
    assert any("cut.jsonl.gz ends unreadably" in w for w in st.warnings)
