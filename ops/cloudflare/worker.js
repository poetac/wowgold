// The outside tick as a Cloudflare Worker (docs/ALWAYS-ON.md, "Option B").
//
// Every few minutes Cloudflare's cron runs `scheduled`, which asks GitHub to start the `tick` workflow
// (.github/workflows/tick.yml). That workflow decides what is due (a collection when Blizzard can have a new
// snapshot, Nixxle and its health check) and starts it; this Worker only knocks on the door.
//
// The token is a Worker secret (`wrangler secret put GITHUB_TOKEN`), never in this file or wrangler.toml: a
// fine-grained token for poetac/wowgold alone with "Actions: read and write" and nothing else.
// The Worker answers no web requests: its URL starts nothing, so nobody who finds it can spend the token.

const API = "https://api.github.com";

export function dispatchRequest(env) {
  const repo = env.REPO || "poetac/wowgold";
  const workflow = env.WORKFLOW || "tick.yml";
  if (!/^[\w.-]+\/[\w.-]+$/.test(repo) || !/^[\w.-]+\.ya?ml$/.test(workflow)) {
    throw new Error(`bad REPO or WORKFLOW setting: ${repo} ${workflow}`);
  }
  return {
    url: `${API}/repos/${repo}/actions/workflows/${workflow}/dispatches`,
    init: {
      method: "POST",
      headers: {
        Authorization: `Bearer ${env.GITHUB_TOKEN}`,
        Accept: "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Content-Type": "application/json",
        "User-Agent": "wowgold-tick", // GitHub refuses API calls without one
      },
      body: JSON.stringify({ ref: env.REF || "main" }),
    },
  };
}

// What a failed answer most likely means, for the Worker's log (Workers & Pages > wowgold-tick > Logs).
const WHY = {
  401: "the token is wrong or expired: make a new one and run `wrangler secret put GITHUB_TOKEN`",
  403: "the token lacks Actions: read and write on this repository (or GitHub is rate limiting it)",
  404: "the token can't see the repository, or tick.yml is not on the main branch yet",
  422: "GitHub refused the request body (the ref is not a branch, or the workflow takes no such input)",
};

export async function tick(env, fetchImpl = fetch) {
  if (!env.GITHUB_TOKEN) throw new Error("GITHUB_TOKEN is not set: run `wrangler secret put GITHUB_TOKEN`");
  const { url, init } = dispatchRequest(env);
  let res;
  for (let attempt = 1; attempt <= 2; attempt++) {
    res = await fetchImpl(url, init);
    if (res.status < 500) break; // a GitHub blip: one retry, then the next cron run tries again
  }
  if (res.status >= 200 && res.status < 300) return res.status; // 204, or 200 with the new run's id
  // A thrown error marks the invocation failed in Cloudflare's dashboard; the token never reaches the message.
  throw new Error(`GitHub answered ${res.status}: ${WHY[res.status] || "see githubstatus.com"}`);
}

export default {
  async scheduled(event, env, ctx) {
    ctx.waitUntil(tick(env));
  },
  async fetch() {
    return new Response("Nothing here.\n", { status: 404 });
  },
};
