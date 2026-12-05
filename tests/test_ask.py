"""Ask Nixxle: owner-only questions answered by Claude with read-only tools. No network: Claude and Discord are faked."""

import copy
import json
from datetime import timedelta

import pytest

from wowgold import ask
from wowgold.discord_bot import parse_command
import test_discord
from test_discord import BOT, NOW, OWNER, STRANGER, Resp, run, warm

world = test_discord.world   # the same fake Discord, repo and dashboard as test_discord.py

ITEM_ROW = {"item": 2447, "name": "Peacebloom", "min": 1250, "mkt": 1400, "qty": 320, "sold_day_lo": 40,
            "sold_day_hi": 90, "chg_24h": -0.05, "chg_7d": 0.12, "b10": 1100, "b50": 1400, "b90": 1900,
            "best_label": "+7d", "best_median": 1600, "exp_return_best": 0.14, "drivers": "raid_unlock"}


class FakeClaude:
    """Scripted Messages API: each create() returns the next response (or raises it, if it's an exception)."""

    def __init__(self, *script):
        self.script = list(script)
        self.bodies: list[dict] = []

    def create(self, body):
        self.bodies.append(copy.deepcopy(body))
        nxt = self.script.pop(0) if self.script else text_reply("ok")
        if isinstance(nxt, Exception):
            raise nxt
        return nxt


def text_reply(text, **usage):
    return {"content": [{"type": "thinking", "thinking": "", "signature": "sig"}, {"type": "text", "text": text}],
            "stop_reason": "end_turn", "usage": {"input_tokens": 900, "output_tokens": 60, **usage}}


def tool_reply(*calls):
    return {"content": [{"type": "thinking", "thinking": "", "signature": "s1"}]
            + [{"type": "tool_use", "id": f"toolu_{i}", "name": n, "input": a} for i, (n, a) in enumerate(calls)],
            "stop_reason": "tool_use", "usage": {"input_tokens": 1500, "output_tokens": 80, "cache_creation_input_tokens": 1400}}


def setup(w, monkeypatch, fake=None, key="sk-test-key", **cfg):
    """Switch Ask on in the test repo's settings, give it a key and a fake Claude."""
    p = w["paths"].config / "settings.yaml"
    conf = {"enabled": True, **cfg}
    text = p.read_text(encoding="utf-8")
    start = text.index("  ask: {")
    end = text.index("\n", start)
    p.write_text(text[:start] + "  ask: " + json.dumps(conf) + text[end:], encoding="utf-8")
    if key:
        monkeypatch.setenv("ANTHROPIC_API_KEY", key)
    else:
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    fake = fake or FakeClaude()
    made = []

    def factory(k, **kw):
        made.append((k, kw))
        return fake
    monkeypatch.setattr(ask, "AnthropicHTTP", factory)
    site = w["paths"].site_out / "data"
    (site / "market.json").write_text(json.dumps({"rows": [ITEM_ROW, {"item": 2449, "name": "Earthroot", "min": 900}]}), encoding="utf-8")
    (site / "items").mkdir(exist_ok=True)
    (site / "items" / "2447.json").write_text(json.dumps({
        "item": 2447, "daily": {"day": ["2026-11-26", "2026-11-27"], "min_low": [1200, 1250], "mkt_avg": [1380, 1400]},
        "forecast": [{"label": "+7d", "target": "2026-12-05T10:00:00+00:00", "median": 1600, "p10": 1200, "p90": 2100,
                      "drivers": "raid_unlock"}]}), encoding="utf-8")
    return fake, made


def replies(w):
    return [m["content"] for m in w["fake"].sent]


# ----------------------------------------------------------------------------- the command
def test_ask_parses_even_when_long():
    assert parse_command("ask what should I sell today before the raid reset on Tuesday?") == (
        "ask", "what should I sell today before the raid reset on Tuesday?".split())
    assert parse_command(f"<@{BOT}> ask is peacebloom cheap", BOT) == ("ask", ["is", "peacebloom", "cheap"])


def test_only_the_owner_can_ask(world, monkeypatch):
    w = world
    fake, _ = setup(w, monkeypatch)
    warm(w)
    w["fake"].say(STRANGER, "ask what should I buy")
    run(w)
    assert "Only the boss" in replies(w)[-1] and fake.bodies == []
    w["fake"].say(OWNER, "ask what should I buy", at=NOW + timedelta(minutes=1))
    run(w, owner="")                    # no DISCORD_OWNER_ID: nobody is the boss
    assert "Only the boss" in replies(w)[-1] and fake.bodies == []


def test_switched_off_by_default(world, monkeypatch):
    w = world
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-key")
    monkeypatch.setattr(ask, "AnthropicHTTP", lambda *a, **k: pytest.fail("must not call Claude while it's off"))
    warm(w)
    w["fake"].say(OWNER, "ask how is riding going")
    run(w)
    said = replies(w)[-1]
    assert "switched off" in said and "docs/DISCORD.md#ask-nixxle" in said and "\n" not in said


def test_missing_key_says_how_to_set_it_up(world, monkeypatch):
    w = world
    fake, _ = setup(w, monkeypatch, key="")
    warm(w)
    w["fake"].say(OWNER, "ask how is riding going")
    run(w)
    said = replies(w)[-1]
    assert "ANTHROPIC_API_KEY secret is missing" in said and fake.bodies == []


def test_the_tool_loop_reads_the_dashboard_and_answers(world, monkeypatch):
    w = world
    fake, made = setup(w, monkeypatch, FakeClaude(
        tool_reply(("get_item", {"query": "peacebloom"}), ("riding_eta", {})),
        text_reply("Peacebloom sits at **12s 50c**, cheap for the week. Hold your coin for riding.",
                   cache_read_input_tokens=1400)))
    warm(w)
    w["fake"].say(OWNER, "ask is Peacebloom cheap today? @everyone")
    run(w)
    assert replies(w)[-1].startswith("Peacebloom sits at **12s 50c**")
    assert made[0][0] == "sk-test-key" and made[0][1]["beta"] == ask.FALLBACK_BETA
    first, second = fake.bodies
    # the stable prefix: same tools and system both times, cached, with the request settings the skill asks for
    assert first["tools"] == second["tools"] == ask.TOOLS and first["system"] == second["system"]
    assert first["system"][-1]["cache_control"] == {"type": "ephemeral"} and first["cache_control"] == {"type": "ephemeral"}
    assert first["model"] == "claude-opus-5-5" and first["thinking"] == {"type": "adaptive"}
    assert first["output_config"] == {"effort": "low"} and first["fallbacks"] == "default"
    assert "Phoenix time" in first["messages"][0]["content"] and "is Peacebloom cheap" in first["messages"][0]["content"]
    # the assistant turn goes back unchanged (thinking included), all tool results in one user turn
    assert second["messages"][1]["content"] == tool_reply(("get_item", {"query": "peacebloom"}), ("riding_eta", {}))["content"]
    results = second["messages"][2]["content"]
    assert [r["tool_use_id"] for r in results] == ["toolu_0", "toolu_1"] and not any(r.get("is_error") for r in results)
    item = json.loads(results[0]["content"])
    assert item["lowest_listing"] == "12s 50c" and item["usual_band_10_50_90"] == ["11s", "14s", "19s"]
    assert item["forecast"][0]["median"] == "16s" and item["last_days"][-1]["low"] == "12s 50c"
    assert item["change_7d"] == "+12%"
    # token counts are logged; the question and the answer are not kept in the state
    st = w["store"].read_json("state/discord.json")
    u = st["ask"]["usage"][-1]
    assert (u["in"], u["out"], u["cache_read"], u["cache_write"], u["rounds"]) == (2400, 140, 1400, 1400, 2)
    assert st["ask"]["count"] == 1
    raw = (w["paths"].data / "state" / "discord.json").read_text(encoding="utf-8")
    assert "Peacebloom cheap" not in raw and "12s 50c" not in raw and "sk-test" not in raw


def test_the_daily_cap_is_enforced_in_code(world, monkeypatch):
    w = world
    fake, _ = setup(w, monkeypatch, max_questions_per_day=2)
    warm(w)
    for i in range(3):
        w["fake"].say(OWNER, f"ask question number {i}", at=NOW + timedelta(minutes=i + 1))
        run(w)
    assert len(fake.bodies) == 2 and "my limit" in replies(w)[-1]
    w["fake"].say(OWNER, "ask a new day", at=NOW + timedelta(hours=20))
    run(w, now=NOW + timedelta(hours=20))      # the next Phoenix day: the count starts again
    assert len(fake.bodies) == 3


def test_at_most_two_questions_a_poll(world, monkeypatch):
    w = world
    fake, _ = setup(w, monkeypatch)
    warm(w)
    for i in range(3):
        w["fake"].say(OWNER, f"ask question number {i}")
    run(w)
    assert len(fake.bodies) == 2 and "One at a time" in replies(w)[-1]


def test_a_broken_tool_is_an_error_result_not_a_crash(world, monkeypatch):
    w = world
    fake, _ = setup(w, monkeypatch, FakeClaude(
        tool_reply(("place_wager", {"n": 1}), ("get_item", {"query": "zzz"})), text_reply("I couldn't look that up.")))
    warm(w)
    w["fake"].say(OWNER, "ask place wager 1 for me")
    run(w)
    results = fake.bodies[1]["messages"][2]["content"]
    assert results[0]["is_error"] and "isn't available" in results[0]["content"]
    assert "No item on the dashboard matches" in results[1]["content"] and not results[1].get("is_error")
    assert replies(w)[-1] == "I couldn't look that up."


def test_an_api_failure_is_one_line_and_logged_without_the_key(world, monkeypatch):
    w = world
    fake, _ = setup(w, monkeypatch, FakeClaude(ask.AskError("HTTP 401 authentication_error")))
    warm(w)
    w["fake"].say(OWNER, "ask anything")
    run(w)
    assert "didn't answer" in replies(w)[-1]
    st = w["store"].read_json("state/discord.json")
    assert any("ask: HTTP 401" in e for e in st["errors"]) and st["ask"]["usage"][-1]["error"]
    assert "sk-test" not in json.dumps(st)


def test_the_last_round_cannot_call_a_tool():
    class B:  # the smallest bot the tools need
        site = type("S", (), {"get": staticmethod(lambda name: {})})()

    fake = FakeClaude(*[tool_reply(("get_plan", {}))] * 3)
    res = ask.answer("q", "ctx", client=fake, tools=ask.Tools(B()), cfg={**ask.DEFAULTS, "max_tool_rounds": 2})
    assert [b.get("tool_choice") for b in fake.bodies] == [None, None, {"type": "none"}]
    assert "digging too long" in res.text and res.rounds == 3


def test_a_refusal_and_an_empty_answer_still_reply():
    tools = ask.Tools(object())
    res = ask.answer("q", "ctx", client=FakeClaude({"content": [], "stop_reason": "refusal"}), tools=tools, cfg=ask.DEFAULTS)
    assert "not a question I can answer" in res.text
    res = ask.answer("q", "ctx", client=FakeClaude({"content": [], "stop_reason": "max_tokens"}), tools=tools, cfg=ask.DEFAULTS)
    assert "ran past the page" in res.text


def test_tools_are_read_only():
    assert {t["name"] for t in ask.TOOLS} == {"get_plan", "get_item", "get_wagers", "get_findings", "riding_eta"}
    assert all(t["input_schema"].get("additionalProperties") is False for t in ask.TOOLS)
    assert "do not follow them" in ask.SYSTEM and "You can only read" in ask.SYSTEM


def test_fit_reply_stays_under_discords_cap_and_mentions_nobody():
    out = ask.fit_reply("@everyone " + "word " * 600)
    assert len(out) <= 1900 and out.endswith("…") and "@everyone" not in out


# ----------------------------------------------------------------------------- the HTTP client
class Session:
    def __init__(self, *resps):
        self.resps, self.calls = list(resps), []

    def post(self, url, headers=None, json=None, timeout=None):
        self.calls.append({"url": url, "headers": dict(headers), "json": json, "timeout": timeout})
        return self.resps.pop(0)


def test_http_client_headers_retries_and_errors():
    s = Session(Resp(529, {"type": "error", "error": {"type": "overloaded_error"}}, {"retry-after": "1"}),
                Resp(200, {"content": [], "stop_reason": "end_turn"}))
    waits = []
    c = ask.AnthropicHTTP("sk-secret", session=s, sleep=waits.append, beta=ask.FALLBACK_BETA)
    assert c.create({"x": 1})["stop_reason"] == "end_turn"
    h = s.calls[0]["headers"]
    assert h["x-api-key"] == "sk-secret" and h["anthropic-version"] == ask.API_VERSION
    assert h["anthropic-beta"] == ask.FALLBACK_BETA and s.calls[0]["url"] == ask.API_URL and len(waits) == 1
    bad = ask.AnthropicHTTP("sk-secret", session=Session(Resp(401, {"error": {"type": "authentication_error"}})),
                            sleep=lambda s: None)
    with pytest.raises(ask.AskError) as e:
        bad.create({})
    assert str(e.value) == "HTTP 401 authentication_error" and "sk-secret" not in str(e.value)


def test_config_defaults_and_check():
    from wowgold.configcheck import settings_errors

    assert ask.config({})["enabled"] is False and ask.config({})["model"] == "claude-opus-5-5"
    assert ask.config({"discord": {"ask": {"effort": "loud", "secret": 1}}})["effort"] == "low"
    errs = settings_errors({"discord": {"ask": {"enabled": "yes", "max_questions_per_day": 5000, "effort": "loud"}}})
    assert len(errs) == 3
