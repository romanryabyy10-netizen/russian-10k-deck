// For every word: build its 4 options as the widget does, and fail if a wrong option shares a meaning word with the answer.
const fs = require("fs"), vm = require("vm");
const [widgetPath, deckDir] = process.argv.slice(2);
const files = {}; for (let n = 0; n < 100; n++) files[n] = fs.readFileSync(`${deckDir}/${String(n).padStart(3, "0")}.txt`, "utf8");
const sandbox = { storage: { m: {}, get(k, f) { return this.m[k] ?? f; }, set(k, v) { this.m[k] = v; } }, Intl, Date, Math, JSON,
  fetch: async url => { const n = +url.match(/(\d{3})\.txt$/)[1]; return { ok: true, status: 200, text: async () => files[n] }; } };
for (const n of ["VStack", "HStack", "ZStack", "Text", "Icon", "Button", "Link", "Spacer", "Dots", "Gauge"]) sandbox[n] = () => ({});
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(widgetPath, "utf8") + "\nthis.T = { setup, parse, words };", sandbox);
const { setup, parse, words } = sandbox.T;
(async () => {
  let clash = 0, few = 0, shown = 0;
  for (let id = 0; id < 10000; id++) {
    const ctx = { state: { seed: 1 + (id % 5) } }; await setup(ctx, id);
    const st = ctx.state, texts = st.optText.split("|"), me = parse(st.line), mine = words(me);
    if (st.opts.length < 4) few++;
    for (let k = 0; k < st.opts.length; k++) { if (st.opts[k] === id) continue;
      const other = words({ m: texts[k], a: "" });
      if ([...other].some(w => mine.has(w)) || texts[k] === me.m) { clash++; if (shown++ < 8) console.log("CLASH", me.r, "=", me.m, "| option:", texts[k]); } }
  }
  console.log("words checked: 10000 · questions with fewer than 4 options:", few, "· wrong options that share a word with the answer:", clash);
})();
