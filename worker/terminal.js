const SOURCE = "https://raw.githubusercontent.com/MagiShira/MagiShira/main/terminal.svg";
const CLOCK_FILLED_IN_HERE = "--:--";
const HOME_TIME_ZONE = "America/Los_Angeles";
const SOURCE_FRESH_SECONDS = 300;
const LAST_GOOD_COPY = new Request("https://magishira.dev/terminal.svg?last-good");
const NEVER_CACHE = "no-cache, no-store, must-revalidate, max-age=0";

export default {
  async fetch(request, env, ctx) {
    const terminal = await latestTerminal(ctx);
    if (!terminal) {
      return new Response("The terminal isn't available right now.", { status: 503 });
    }
    return new Response(terminal.replaceAll(CLOCK_FILLED_IN_HERE, homeTime()), {
      headers: { "content-type": "image/svg+xml; charset=utf-8", "cache-control": NEVER_CACHE },
    });
  },
};

async function latestTerminal(ctx) {
  const fresh = await fromGitHub();
  if (fresh) {
    ctx.waitUntil(remember(fresh));
    return fresh;
  }
  const lastGood = await caches.default.match(LAST_GOOD_COPY);
  return lastGood?.text();
}

async function fromGitHub() {
  try {
    const response = await fetch(SOURCE, { cf: { cacheTtl: SOURCE_FRESH_SECONDS } });
    return response.ok ? await response.text() : null;
  } catch {
    return null;
  }
}

function remember(terminal) {
  return caches.default.put(LAST_GOOD_COPY, new Response(terminal, { headers: { "cache-control": "max-age=31536000" } }));
}

function homeTime() {
  return new Intl.DateTimeFormat("en-GB", { timeZone: HOME_TIME_ZONE, hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).format(new Date());
}
