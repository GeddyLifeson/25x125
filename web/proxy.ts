// Sign-in walls and a same-origin check for changes. The real checks happen in the engine; this only sends
// signed-out visitors to the sign-in page early.
import { NextResponse, type NextRequest } from "next/server";
import { localPath } from "./lib/safe-url";

const SESSION_COOKIE = "x25_session";
const PROTECTED = [/^\/deals(\/|$)/, /^\/account(\/|$)/];

// The desktop app shared over Tailscale Funnel (desktop/README.md) runs in single-user mode, so SITE_PASSWORD
// keeps strangers out: every page asks for it once, then a cookie remembers it for 90 days.
const GATE_COOKIE = "x25_gate";
const GATE_DAYS = 90;
// The cookie is a hash of the password and a server secret, so it can't be worked out from a guessed password.
// The desktop app (desktop/src/main.js unlockOwnWindow) makes the same value for its own window.
const GATE_SECRET = process.env.ENGINE_SHARED_SECRET || crypto.randomUUID();

// Wrong passwords: 5 per client per 15 minutes, and 50 in all, then 429 until the window passes. The client is
// the last x-forwarded-for entry (the one Tailscale Funnel adds); the overall cap holds even if that is forged.
// ponytail: counters live in this process, which is right for the desktop app's one server; a site on several
// servers would need them in the engine's rate_bucket table.
const GATE_WINDOW_MS = 15 * 60_000;
const GATE_PER_CLIENT = 5;
const GATE_TOTAL = 50;
let gateFailures: { client: string; at: number }[] = [];

function gateLocked(client: string, now: number): boolean {
  gateFailures = gateFailures.filter((f) => now - f.at < GATE_WINDOW_MS);
  return gateFailures.length >= GATE_TOTAL || gateFailures.filter((f) => f.client === client).length >= GATE_PER_CLIENT;
}

async function gateToken(password: string): Promise<string> {
  const data = new TextEncoder().encode(`x25-gate:${GATE_SECRET}:${password}`);
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", data));
  return Array.from(hash, (b) => b.toString(16).padStart(2, "0")).join("");
}

/** Compare without stopping at the first difference, so response times don't give the value away. */
function sameValue(a: string, b: string): boolean {
  let diff = a.length ^ b.length;
  for (let i = 0; i < Math.min(a.length, b.length); i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

// Only these Host names reach the app, so a web page that points its own domain at 127.0.0.1 (DNS rebinding)
// can't read it. Other addresses (Codespaces, the Funnel name, a LAN address) go in APP_ORIGINS; production
// adds APP_URL's host. The port isn't checked: a browser always sends the real one, so it can't be forged.
const LOCAL_HOSTS = ["localhost", "127.0.0.1", "[::1]"];

function hostName(host: string): string {
  return host.toLowerCase().replace(/:\d+$/, "");
}

function hostAllowed(host: string | null): boolean {
  if (!host) return false;
  const allowed = [...LOCAL_HOSTS, ...(process.env.APP_ORIGINS ?? "").split(",")];
  try {
    if (process.env.APP_URL) allowed.push(new URL(process.env.APP_URL).host);
  } catch {
    // not a URL; session.ts reports it
  }
  const names = allowed.map((h) => h.trim().toLowerCase()).filter(Boolean);
  return names.includes(host.toLowerCase()) || names.includes(hostName(host));
}

function unlockPage(next: string, error: string, status = 200, headers: Record<string, string> = {}): NextResponse {
  const esc = (t: string) => t.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]!);
  const html = `<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>25x125</title><style>body{font:16px system-ui,sans-serif;display:grid;place-items:center;min-height:90vh;margin:0 16px;color:#222}
form{display:grid;gap:12px;width:100%;max-width:320px}input,button{font:inherit;padding:10px;border:1px solid #bbb;border-radius:6px}
button{background:#222;color:#fff;border-color:#222;cursor:pointer}.err{color:#b00020}</style></head><body>
<form method="post" action="/unlock"><h1>25x125</h1><label>Password<br><input type="password" name="password" autofocus required style="width:100%;box-sizing:border-box"></label>
<input type="hidden" name="next" value="${esc(next)}">${error ? `<p class="err">${esc(error)}</p>` : ""}
<button type="submit">Open</button></form></body></html>`;
  return new NextResponse(html, {
    status,
    headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store", ...headers },
  });
}

async function gate(req: NextRequest, password: string): Promise<NextResponse | null> {
  const { pathname, search } = req.nextUrl;
  const token = await gateToken(password);
  if (pathname === "/unlock") {
    if (req.method !== "POST") return unlockPage(localPath(req.nextUrl.searchParams.get("next")) ?? "/", "");
    const form = await req.formData();
    const safeNext = localPath(String(form.get("next") ?? "")) ?? "/";
    const client = req.headers.get("x-forwarded-for")?.split(",").pop()?.trim() || "direct";
    const now = Date.now();
    if (gateLocked(client, now)) {
      return unlockPage(safeNext, "Too many wrong passwords. Try again in 15 minutes.", 429, { "retry-after": "900" });
    }
    if (!sameValue(await gateToken(String(form.get("password") ?? "")), token)) {
      gateFailures.push({ client, at: now });
      return unlockPage(safeNext, "That password is wrong.", 401);
    }
    const res = NextResponse.redirect(new URL(safeNext, req.url), 303);
    res.cookies.set(GATE_COOKIE, token, {
      httpOnly: true,
      // Anything but this computer's own address arrives over https (Funnel, Codespaces, a hosted site).
      secure: !LOCAL_HOSTS.includes(hostName(req.headers.get("host") ?? "")),
      sameSite: "lax",
      path: "/",
      maxAge: GATE_DAYS * 86400,
    });
    return res;
  }
  if (sameValue(req.cookies.get(GATE_COOKIE)?.value ?? "", token)) return null;
  if (pathname.startsWith("/api/") || req.method !== "GET") {
    return new NextResponse("Password needed.", { status: 401 });
  }
  return unlockPage(pathname + search, "");
}

export async function proxy(req: NextRequest) {
  const { pathname, search } = req.nextUrl;
  // /api/health stays open to any Host: Fly's health check calls it by the machine's private address.
  if (pathname !== "/api/health" && !hostAllowed(req.headers.get("host"))) {
    return new NextResponse("Unknown host.", { status: 421 });
  }
  const sitePassword = process.env.SITE_PASSWORD;
  if (sitePassword) {
    const blocked = await gate(req, sitePassword);
    if (blocked) return blocked;
  }
  if (pathname.startsWith("/api/") && !["GET", "HEAD", "OPTIONS"].includes(req.method) && pathname !== "/api/billing/webhook") {
    const origin = req.headers.get("origin");
    // Behind a port forwarder (GitHub Codespaces) the browser's address differs from the Host header the app
    // sees, so APP_ORIGINS lists the extra hosts allowed to send changes (comma-separated, e.g.
    // name-3000.app.github.dev). scripts/codespace.py sets it.
    const allowed = [req.headers.get("host"), ...(process.env.APP_ORIGINS ?? "").split(",").map((h) => h.trim())];
    if (origin && !allowed.includes(new URL(origin).host)) {
      return new NextResponse("Cross-site request refused.", { status: 403 });
    }
  }
  // Desktop mode (LOCAL_MODE=1) has no sign-in: the engine treats every call as the one local user.
  const local = process.env.LOCAL_MODE === "1" && process.env.APP_ENV !== "production";
  if (local && pathname === "/signin") return NextResponse.redirect(new URL("/", req.url));
  if (!local && PROTECTED.some((r) => r.test(pathname)) && !req.cookies.get(SESSION_COOKIE)) {
    const url = req.nextUrl.clone();
    url.pathname = "/signin";
    url.search = `?next=${encodeURIComponent(pathname + search)}`;
    return NextResponse.redirect(url);
  }
  return NextResponse.next();
}

// Every path but the build's static files, so the site password (above) covers pages, data and map tiles.
export const config = { matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"] };
