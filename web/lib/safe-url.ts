// Addresses that come from a request or from outside data before they become a redirect or a link.

const BASE = "http://this-site.invalid";

/**
 * A path on this site (with its query and hash) to send the browser to, or null. A "starts with /, not //"
 * check isn't enough: browsers read "/\evil.example" and "/<tab>/evil.example" as another site, so the value
 * is resolved the way a browser would and must stay on the same origin.
 */
export function localPath(next: string | null | undefined): string | null {
  if (!next || !next.startsWith("/")) return null;
  try {
    const u = new URL(next, BASE);
    return u.origin === BASE ? u.pathname + u.search + u.hash : null;
  } catch {
    return null;
  }
}

/** The address if it is http or https, for an href; null for javascript:, data: and anything else. */
export function webUrl(value: unknown): string | null {
  if (typeof value !== "string") return null;
  try {
    const u = new URL(value);
    return u.protocol === "http:" || u.protocol === "https:" ? u.href : null;
  } catch {
    return null;
  }
}
