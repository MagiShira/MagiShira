import worker from "./terminal.js";

const failures = [];
const expect = (ok, message) => ok || failures.push(message);

const stored = new Map();
globalThis.caches = {
  default: {
    match: async (request) => stored.get(request.url)?.clone(),
    put: async (request, response) => stored.set(request.url, response),
  },
};
const pending = [];
const ctx = { waitUntil: (promise) => pending.push(promise) };
const svgFromGitHub = '<svg><text>◷ --:--</text><text>◷ --:--</text></svg>';

async function serve(gitHub) {
  globalThis.fetch = gitHub;
  const response = await worker.fetch(new Request("https://magishira.dev/terminal.svg"), {}, ctx);
  await Promise.all(pending.splice(0));
  return response;
}

const live = await serve(async () => new Response(svgFromGitHub));
const liveBody = await live.text();
expect(live.status === 200, `GitHub up should serve the terminal, got ${live.status}`);
expect(/^<svg><text>◷ \d\d:\d\d<\/text><text>◷ \d\d:\d\d<\/text><\/svg>$/.test(liveBody), `both clocks should show the time: ${liveBody}`);
expect(live.headers.get("content-type").startsWith("image/svg+xml"), "it should be served as an SVG");
expect(live.headers.get("cache-control").includes("no-cache"), "GitHub's image proxy should be told not to cache it");

const githubDown = await serve(async () => { throw new Error("network down"); });
expect(githubDown.status === 200, `GitHub down should fall back to the last good copy, got ${githubDown.status}`);
expect(!(await githubDown.text()).includes("--:--"), "the fallback should still show the time");

const githubError = await serve(async () => new Response("rate limited", { status: 429 }));
expect(!(await githubError.text()).includes("rate limited"), "a GitHub error page should never be served as the terminal");

stored.clear();
const nothingYet = await serve(async () => { throw new Error("network down"); });
expect(nothingYet.status === 503, `with no copy at all it should say it's unavailable, got ${nothingYet.status}`);

for (const message of failures) console.error(`FAIL: ${message}`);
console.log(failures.length ? "worker tests FAILED" : "worker tests OK");
process.exit(failures.length ? 1 : 0);
