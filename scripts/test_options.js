// For every word: build its 4 options as the widget does, and fail if a wrong option shares a meaning word with the answer.
const fs = require("fs"), vm = require("vm");
const [widgetPath, deckDir] = process.argv.slice(2);
const files = {}; for (let n = 0; n < 100; n++) files[n] = fs.readFileSync(`${deckDir}/${String(n).padStart(3, "0")}.txt`, "utf8");
const sandbox = { storage: { m: {}, get(k, f) { return this.m[k] ?? f; }, set(k, v) { this.m[k] = v; } }, Intl, Date, Math, JSON,
  fetch: async url => { const n = +url.match(/(\d{3})\.txt$/)[1]; return { ok: true, status: 200, text: async () => files[n] }; } };
for (const n of ["VStack", "HStack", "ZStack", "Text", "Icon", "Button", "Link", "Spacer", "Dots", "Gauge"]) sandbox[n] = () => ({});
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(widgetPath, "utf8") + "\nthis.T = { setup, parse, toks };", sandbox);
const { setup, parse, toks } = sandbox.T;
const line = id => files[Math.floor(id / 100)].split("\n")[id % 100];
const STOPW = new Set("to a an the be of one oneself someone something with for at in on up out off by from as or and".split(" "));
// Independent of the widget: any shared word between main meanings, or a shared content word anywhere, is a clash.
const bad = (e, o) => { const A = toks(e.m + " " + e.a), O = toks(o.m + " " + o.a), me = toks(e.m), om = toks(o.m);
  return A.some(w => !STOPW.has(w) && O.includes(w)) || me.some(w => O.includes(w) && me.every(x => STOPW.has(x))) || om.some(w => A.includes(w) && om.every(x => STOPW.has(x))); };
(async () => {
  let clash = 0, few = 0, shown = 0;
  for (let id = 0; id < 10000; id++) {
    const ctx = { state: { seed: 1 + (id % 5) } }; await setup(ctx, id);
    const st = ctx.state, texts = st.optText.split("|"), me = parse(st.line);
    if (st.opts.length < 4) few++;
    for (let k = 0; k < st.opts.length; k++) { if (st.opts[k] === id) continue;
      const o = parse(line(st.opts[k]));
      if (bad(me, o) || texts[k] === me.m) { clash++; if (shown++ < 8) console.log("CLASH", me.r, "=", me.m, "| option:", texts[k]); } }
  }
  for (let a = 0; a < 0; a++);
  console.log("words checked: 10000 · questions with fewer than 4 options:", few, "· wrong options that share a word with the answer:", clash);
})();
