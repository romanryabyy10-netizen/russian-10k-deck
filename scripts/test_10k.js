// Tests for the chunked widget: decode all 10,000 lines from the repo files, and the 8-character progress packing.
const fs = require("fs"), vm = require("vm");
const [widgetPath, refPath, deckDir] = process.argv.slice(2);
const sandbox = { storage: { m: {}, get(k, f) { return this.m[k] ?? f; }, set(k, v) { this.m[k] = v; } }, Intl, Date, Math, JSON };
for (const n of ["VStack", "HStack", "ZStack", "Text", "Icon", "Button", "Link", "Spacer", "Dots", "Gauge"]) sandbox[n] = () => ({});
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(widgetPath, "utf8") + "\nthis.T = { parse, writeCards, readCards, review, interval };", sandbox);
const { parse, writeCards, readCards, review, interval } = sandbox.T;
const ref = JSON.parse(fs.readFileSync(refPath, "utf8"));
let bad = 0;
for (let n = 0; n < 100; n++) { const lines = fs.readFileSync(`${deckDir}/${String(n).padStart(3, "0")}.txt`, "utf8").split("\n");
  lines.forEach((l, j) => { const [r, p, f, m, a, x] = ref[n * 100 + j].split("|"), e = parse(l), pair = p.split(":")[1] || "";
    if (e.r !== r || e.f !== f || e.pair !== pair || e.m !== m || e.x !== x || e.a !== a) { if (bad++ < 5) console.log("MISMATCH", n * 100 + j, r, e.r); } }); }
console.log("decode mismatches:", bad, "of", ref.length);
const ctx = { state: { c0: "" } }, now = Date.UTC(2026, 11, 18, 9), map = new Map();
for (let i = 0; i < 10000; i++) map.set(i, { due: now + i * 61000, s: (i % 900) / 3 + 0.1, d: 1 + (i % 10) * 0.9, lapses: i % 7, learn: i % 2 });
writeCards(ctx, map); const back = readCards(ctx); let worstDue = 0, worst = 0;
for (const [i, c] of map) { const b = back.get(i); worstDue = Math.max(worstDue, (b.due - c.due) / 60000); worst = Math.max(worst, Math.abs(b.s - c.s) * 10, Math.abs(b.d - c.d) * 10, b.lapses !== c.lapses || b.learn !== c.learn ? 99 : 0); }
console.log("all 10,000 seen: state", ctx.state.c0.length, "bytes + storage", sandbox.storage.m.c1.length, "bytes · due rounded up by at most", worstDue.toFixed(1), "min · other rounding (tenths)", worst.toFixed(2));
// sparse ids (escape path) and a reviewed sequence
const m2 = new Map([[0, map.get(0)], [5000, map.get(5)], [9999, map.get(9)]]); writeCards(ctx, m2); console.log("sparse ids back:", [...readCards(ctx).keys()].join(","));
const m3 = new Map(); let tt = now; review(m3, 42, 3, tt); for (const g of [3, 3, 1, 3, 3]) { tt = Math.max(tt, m3.get(42).due); writeCards(ctx, m3); const r = readCards(ctx); m3.set(42, r.get(42)); review(m3, 42, g, tt); console.log("after", g, "next in", ((m3.get(42).due - tt) / 86400000).toFixed(2), "days, s", m3.get(42).s.toFixed(2)); }
