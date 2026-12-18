// Tests: every packed entry decodes to the unpacked build output; progress packing round-trips for 10,000 words.
const fs = require("fs"), vm = require("vm");
const [widgetPath, refPath] = process.argv.slice(2);
const stub = () => ({});
const sandbox = { storage: { m: {}, get(k, f) { return this.m[k] ?? f; }, set(k, v) { this.m[k] = v; } }, Intl, Date, Math, JSON };
for (const n of ["VStack", "HStack", "ZStack", "Text", "Icon", "Button", "Link", "Spacer", "Dots", "Gauge"]) sandbox[n] = stub;
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(widgetPath, "utf8") + "\nthis.T = { E, writeCards, readCards, translit, choices, DECK };", sandbox);
const { E, writeCards, readCards, translit, choices, DECK } = sandbox.T;
const ref = JSON.parse(fs.readFileSync(refPath, "utf8"));
let bad = 0;
for (let i = 0; i < ref.length; i++) {
  const [r, p, f, m, a, x] = ref[i].split("|"), e = E(i), pair = p.split(":")[1] || "";
  if (e.r !== r || e.f !== f || e.pair !== pair || e.m !== m || e.x !== x) { if (bad++ < 5) console.log("MISMATCH", i, [r, e.r], [f, e.f], [pair, e.pair], [x, e.x]); }
}
console.log("JS decode mismatches:", bad, "of", ref.length);
const map = new Map(), ctx = { state: { c0: "" } }, now = Date.UTC(2026, 11, 18, 9);
for (let i = 0; i < 10000; i++) map.set(i, { due: now + i * 61000, s: (i % 900) / 3 + 0.1, d: 1 + (i % 10) * 0.9, lapses: i % 7, learn: i % 2 });
writeCards(ctx, map);
const back = readCards(ctx); let worst = 0;
for (const [i, c] of map) { const b = back.get(i); worst = Math.max(worst, Math.abs(b.due - c.due) / 60000, Math.abs(b.s - c.s) * 10, Math.abs(b.d - c.d) * 10, b.lapses !== c.lapses || b.learn !== c.learn ? 99 : 0); }
console.log("progress bytes: state", ctx.state.c0.length, "+ storage", sandbox.storage.m.c1.length, "· worst rounding (min / 0.1 units):", worst.toFixed(2));
// distractors: never the answer twice, never a word sharing a content word with the answer, 4 options
let few = 0, dup = 0;
for (let id = 0; id < DECK.length; id += 7) { const o = choices(id, 1); if (o.length < 4) few++; if (new Set(o).size !== o.length) dup++; }
console.log("questions with < 4 options:", few, "· with a repeated option:", dup, "(of", Math.ceil(DECK.length / 7), "sampled)");
console.log(["ещё", "сего\u0301дня", "понима\u0301ть", "ребёнок", "жизнь"].map(translit).join(" "));
for (const i of [0, 13, 500, 2500, 9999]) { const e = E(i); console.log(i, e.v, e.r, e.p, e.pair, "|", e.f, "|", e.m, "|", e.x, "|", e.n); }
