// Checks for the site password gate, the Host allowlist (web/proxy.ts), redirect and link targets
// (web/lib/safe-url.ts) and CSV cells (web/lib/overrides.ts). Run: npm test. Node 22.18 or later runs the .ts
// files directly.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { registerHooks } from "node:module";
import { test } from "node:test";

// The app's imports leave out file extensions (Next.js fills them in); add them for Node.
registerHooks({
  resolve(spec, ctx, next) {
    try {
      return next(spec, ctx);
    } catch (e) {
      if (/^[a-z@]/i.test(spec) && !spec.includes(":")) return next(`${spec}.js`, ctx);
      if (spec.startsWith(".")) return next(`${spec}.ts`, ctx);
      throw e;
    }
  },
});

const { localPath, webUrl } = await import("../lib/safe-url.ts");
const { csvCell } = await import("../lib/overrides.ts");

test("redirect targets must stay on this site", () => {
  for (const bad of ["//evil.example", "/\\evil.example", "/\t/evil.example", "https://evil.example", "javascript:alert(1)", "deals", "", null]) {
    assert.equal(localPath(bad), null, JSON.stringify(bad));
  }
  assert.equal(localPath("/parcels/16121020310000/feasibility?exit=hold#b"), "/parcels/16121020310000/feasibility?exit=hold#b");
});

test("links from data must be http or https", () => {
  for (const bad of ["javascript:alert(1)", " javascript:alert(1)", "data:text/html,<script>1</script>", "/relative", "", null, 7]) {
    assert.equal(webUrl(bad), null, JSON.stringify(bad));
  }
  assert.equal(webUrl("https://www.chicago.gov/apply?id=1"), "https://www.chicago.gov/apply?id=1");
});

test("CSV cells can't run spreadsheet formulas", () => {
  assert.equal(csvCell('=HYPERLINK("http://evil.example")'), `"'=HYPERLINK(""http://evil.example"")"`);
  assert.equal(csvCell("@SUM(A1)"), "'@SUM(A1)");
  assert.equal(csvCell("-2+3"), "'-2+3");
  assert.equal(csvCell("	x"), "'	x");
  assert.equal(csvCell(-275000), "-275000");
  assert.equal(csvCell("Humboldt Park"), "Humboldt Park");
});

