// Simulates 120 days of real use of the published widget.js against the real deck files.
const fs = require("fs"), vm = require("vm");
const [widgetPath, deckDir] = process.argv.slice(2);
const files = {}; for (let n = 0; n < 100; n++) files[n] = fs.readFileSync(`${deckDir}/${String(n).padStart(3, "0")}.txt`, "utf8");
let fetches = 0;
const store = { m: {}, get(k, f) { return k in this.m ? JSON.parse(this.m[k]) : f; }, set(k, v) { this.m[k] = JSON.stringify(v); } };
const sandbox = { storage: store, Intl, Date, Math, JSON, console,
  fetch: async url => { fetches++; const n = +url.match(/(\d{3})\.txt$/)[1]; return { ok: true, status: 200, text: async () => files[n] }; } };
for (const n of ["VStack", "HStack", "ZStack", "Text", "Icon", "Button", "Link", "Spacer", "Dots", "Gauge"]) sandbox[n] = () => ({});
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(widgetPath, "utf8") + "\nthis.W = widget; this.T = { readCards, toGo, today, counts };", sandbox);
const W = sandbox.W, T = sandbox.T;
let rnd = 7; const r = () => (rnd = (rnd * 16807) % 2147483647) / 2147483647;
(async () => {
  const ctx = { state: JSON.parse(JSON.stringify(W.initialState)), now: Date.UTC(2026, 11, 18, 7), timeZone: "Asia/Jerusalem", family: "large" };
  let answers = 0, errors = 0, maxState = 0, maxStore = 0, perDay = [];
  for (let day = 0; day < 120; day++) {
    ctx.now = Date.UTC(2026, 11, 18 + day, 7); await W.load(ctx); let n = 0;
    for (let session = 0; session < 6; session++) {
      ctx.now = Date.UTC(2026, 11, 18 + day, 7 + session * 2);
      for (let k = 0; k < 40; k++) {
        const st = ctx.state;
        if (st.cur == null) { const before = st.cur; await W.actions.next(ctx, { id: null }); if (ctx.state.cur == null) break; }
        try { W.render(ctx); } catch (e) { errors++; console.log("render error", e.message); }
        const right = r() < 0.85, choice = right ? st.cur : st.opts.find(o => o !== st.cur);
        await W.actions.answer(ctx, { id: ctx.state.cur, choice });
        await W.actions.answer(ctx, { id: ctx.state.cur, choice });   // double tap must not count twice
        await W.actions.next(ctx, { id: ctx.state.cur }); answers++; n++;
        ctx.now += 20000;
      }
    }
    perDay.push(n);
    maxState = Math.max(maxState, JSON.stringify(ctx.state).length);
    maxStore = Math.max(maxStore, Object.values(store.m).reduce((a, v) => a + v.length, 0));
  }
  const cards = T.readCards(ctx); let mature = 0; for (const c of cards.values()) if (c.s >= 21) mature++;
  console.log("days 120 · answers", answers, "· render errors", errors, "· words seen", cards.size, "(expected", 15 * 120, ") · next new word", ctx.state.nn);
  console.log("done counted today:", ctx.state.done, "· answers per day first/mid/last:", perDay[0], perDay[60], perDay[119]);
  console.log("largest state", maxState, "bytes (limit 65536) · largest storage", maxStore, "bytes (limit 65536) · downloads", fetches, "· mature words (21+ days)", mature);
  const ivals = [...cards.values()].map(c => (c.due - ctx.now) / 86400000).sort((a, b) => a - b);
  console.log("intervals to next review, days: median", ivals[ivals.length >> 1].toFixed(1), "· 90th pct", ivals[Math.floor(ivals.length * 0.9)].toFixed(1));
})();
