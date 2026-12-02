// node --test ops/cloudflare/worker.test.mjs (tests/test_tick.py runs it when node is installed)
import assert from "node:assert/strict";
import { test } from "node:test";

import worker, { dispatchRequest, tick } from "./worker.js";

const env = { GITHUB_TOKEN: "t0ken", REPO: "poetac/wowgold", WORKFLOW: "tick.yml", REF: "main" };

function fakeFetch(...statuses) {
  const calls = [];
  const f = async (url, init) => {
    calls.push({ url, init });
    return { status: statuses.shift() };
  };
  f.calls = calls;
  return f;
}

test("asks GitHub to start tick.yml on main with the token in the header only", async () => {
  const f = fakeFetch(204);
  assert.equal(await tick(env, f), 204);
  const { url, init } = f.calls[0];
  assert.equal(url, "https://api.github.com/repos/poetac/wowgold/actions/workflows/tick.yml/dispatches");
  assert.equal(init.method, "POST");
  assert.equal(init.headers.Authorization, "Bearer t0ken");
  assert.ok(init.headers["User-Agent"]);
  assert.deepEqual(JSON.parse(init.body), { ref: "main" });
  assert.ok(!url.includes("t0ken") && !init.body.includes("t0ken"));
});

test("200 with a run id counts as started too", async () => {
  assert.equal(await tick(env, fakeFetch(200)), 200);
});

test("a GitHub blip is retried once; a bad token fails loudly without printing it", async () => {
  const f = fakeFetch(502, 204);
  assert.equal(await tick(env, f), 204);
  assert.equal(f.calls.length, 2);
  await assert.rejects(tick(env, fakeFetch(401)), (e) => /expired/.test(e.message) && !e.message.includes("t0ken"));
  await assert.rejects(tick({ ...env, GITHUB_TOKEN: "" }, fakeFetch(204)), /not set/);
});

test("settings can't steer the request elsewhere", () => {
  assert.throws(() => dispatchRequest({ ...env, REPO: "x/y/../../evil" }), /bad REPO/);
  assert.throws(() => dispatchRequest({ ...env, WORKFLOW: "../dispatches" }), /bad REPO or WORKFLOW/);
});

test("the Worker's URL starts nothing", async () => {
  const res = await worker.fetch(new Request("https://example.invalid/"), env, {});
  assert.equal(res.status, 404);
});
