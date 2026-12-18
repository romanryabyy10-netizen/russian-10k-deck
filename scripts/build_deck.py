"""Build the Russian deck for the widget.

Sources:
  - OpenRussian dictionary export (github.com/Badestrand/russian-dictionary, CC BY-SA 4.0): stress, gender,
    animacy, aspect partners, inflection tables, English glosses.
  - wordfreq (Speer et al.): word-form frequency blended from subtitles, web, news, Wikipedia, social media.
  - The hand-written entries already in the widget (checked against OpenRussian), which override the dataset.

Ranking: a lemma's score is the sum of the frequencies of all its distinct inflected forms (a lemma-based
ranking built from form frequencies). Forms shared between lemmas count for each, which is a known bias.

Usage: python3 build_deck.py <dictionary dir> <old widget.js> <out dir> <N>
"""
import csv, json, re, sys, unicodedata
from wordfreq import word_frequency

SRC, OLD, OUT, N, ZAL = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5]
import glob
ZCAT = {}   # bare -> list of (stressed headword, category)
for zf in glob.glob(ZAL + "/Нарицательные/*.txt") + glob.glob(ZAL + "/Глаголы/*.txt"):
    for zl in open(zf, encoding="utf-8"):
        zp = zl.split()
        if len(zp) < 2:
            continue
        hw = zp[0].rstrip(",;:").replace("\u0300", "")
        cat = zp[1].rstrip(",;:")
        ZCAT.setdefault(hw.replace("\u0301", "").replace("ё", "е").lower(), []).append((hw.lower(), cat))
ACC = "\u0301"
VOWELS = "аеёиоуыэюяАЕЁИОУЫЭЮЯ"
CYR = re.compile(r"^[а-яё]+(-[а-яё]+)?$")

def read(name):
    with open(f"{SRC}/{name}", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

def stress(s):
    """OpenRussian marks stress with ' after the vowel. Turn it into U+0301; drop marks on ё and on 1-vowel words."""
    s = (s or "").strip().replace("*", "")
    out = re.sub(r"([аеиоуыэюяАЕИОУЫЭЮЯ])'", lambda m: m.group(1) + ACC, s)
    out = out.replace("ё'", "ё").replace("'", "")
    for w in out.split(" "):
        pass
    words = []
    for w in out.split(" "):
        if sum(ch in VOWELS for ch in w) <= 1:
            w = w.replace(ACC, "")
        words.append(w)
    return " ".join(words)

def bare(s):
    return unicodedata.normalize("NFC", (s or "").replace("'", "").replace(ACC, "").replace("*", "").strip().lower())

def stress_status(w):
    """ok: one stress (or ё, or one vowel). none: several vowels, no mark. many: more than one mark."""
    n_v = sum(ch in VOWELS for ch in w)
    marks = w.count(ACC)
    if n_v <= 1 or ("ё" in w and marks == 0):
        return "ok"
    if marks == 1:
        return "ok"
    return "none" if marks == 0 else "many"

MIXED = []
def first_forms(cell):
    w = stress(re.split(r"[,;]", cell)[0]) if cell else ""
    if re.search(r"[A-Za-z]", w):
        MIXED.append(w)   # a Latin letter inside a Russian form: a typo in the dataset, so the form is left out
        return ""
    return w

def gloss(tr, verb):
    """Short gloss for answer buttons (<= 16 chars) and the rest as 'also' (<= 40 chars)."""
    tr = re.sub(r"\s*\([^)]*\)", "", tr or "").replace("*", "").replace("genetive", "genitive").strip()
    senses = []
    for x in re.split(r"[;,]", tr):
        x = x.strip()
        if x and x not in senses:
            senses.append(x)
    if not senses:
        return "", ""
    def v(s):
        return ("to " + s) if verb and not s.startswith("to ") else s
    m = v(senses[0])
    rest = senses[1:]
    if rest and len(m + ", " + rest[0]) <= 16 and not verb:
        m = m + ", " + rest[0]
        rest = rest[1:]
    if len(m) > 16:
        return "", ""
    also, out = "", []
    for s in rest:
        cand = ", ".join(out + [s])
        if len(cand) > 40:
            break
        out.append(s)
    return m, ", ".join(out)

def score(forms):
    """Returns the set of forms; the real score is worked out once all lemmas are known (shared forms are split)."""
    return {bare(x) for cell in forms for x in (cell or "").split(",") if x.strip() and CYR.match(bare(x))}

entries = {}   # (bare, group) -> entry

def add(key, e):
    if key not in entries or e["score"] > entries[key]["score"]:
        entries[key] = e

verbs_by_bare = {}
for r in read("verbs.csv"):
    verbs_by_bare.setdefault(bare(r["bare"]), r)

for r in read("nouns.csv"):
    b = bare(r["bare"])
    if not CYR.match(b) or r["bare"][:1].isupper():
        continue
    m, a = gloss(r["translations_en"], False)
    if not m:
        continue
    g = r["gender"] if r["gender"] in ("m", "f", "n") else ("pl" if r["pl_only"] == "1" else "")
    if not g:
        continue
    cells = [r[k] for k in r if k.startswith(("sg_", "pl_")) and k not in ("sg_only", "pl_only")]
    if r["indeclinable"] == "1":
        f, x = "indeclinable", "Never changes form"
    elif r["pl_only"] == "1":
        f, x = "plural only · gen. " + first_forms(r["pl_gen"]), "Plural: " + ", ".join(first_forms(r[k]) for k in ("pl_nom", "pl_gen", "pl_dat") if r[k])
    elif r["sg_only"] == "1":
        f, x = "gen. " + first_forms(r["sg_gen"]) + " · no plural", "Singular: " + ", ".join(first_forms(r[k]) for k in ("sg_gen", "sg_dat", "sg_inst") if r[k])
    else:
        f = "gen. " + first_forms(r["sg_gen"]) + " · pl. " + first_forms(r["pl_nom"])
        x = "Plural: " + ", ".join(first_forms(r[k]) for k in ("pl_nom", "pl_gen", "pl_dat") if r[k])
    add((b, "n"), dict(r=stress(r["accented"]), p=g if g != "pl" else "pl", pair="", f=f, m=m, a=a, x=x,
        y=("Animate. " if r["animate"] == "1" else "") + "No example yet. Forms from OpenRussian.", n="", score=score(cells + [r["bare"]]), src="d"))

for r in read("verbs.csv"):
    b = bare(r["bare"])
    if not CYR.match(b) or not r["aspect"] in ("imperfective", "perfective"):
        continue
    m, a = gloss(r["translations_en"], True)
    if not m:
        continue
    partner = ""
    pb = bare((r["partner"] or "").split(";")[0].split(",")[0])
    if pb and pb in verbs_by_bare:
        partner = stress(verbs_by_bare[pb]["accented"])
    f = ", ".join(first_forms(r[k]) for k in ("presfut_sg1", "presfut_sg2") if r[k])
    x = "Past: " + ", ".join(first_forms(r[k]) for k in ("past_m", "past_f", "past_pl") if r[k])
    cells = [r[k] for k in r if k.startswith(("presfut_", "past_", "imperative_"))]
    add((b, "v"), dict(r=stress(r["accented"]), p="vi" if r["aspect"] == "imperfective" else "vp", pair=partner, f=f, m=m, a=a,
        x=x, y="No example yet. Forms from OpenRussian.", n="", score=score(cells + [r["bare"]]), src="d"))

for r in read("adjectives.csv"):
    b = bare(r["bare"])
    if not CYR.match(b):
        continue
    m, a = gloss(r["translations_en"], False)
    if not m:
        continue
    f = ", ".join(first_forms(r[k]) for k in ("decl_f_nom", "decl_n_nom") if r[k])
    if r["comparative"]:
        f += " · comp. " + first_forms(r["comparative"])   # first comparative only (others are variants)
    shorts = [first_forms(r[k]) for k in ("short_m", "short_f", "short_n", "short_pl") if r[k]]
    x = ("Short: " + ", ".join(shorts)) if shorts else "Plural: " + first_forms(r["decl_pl_nom"])
    cells = [r[k] for k in r if k.startswith(("decl_", "short_"))]
    add((b, "a"), dict(r=stress(r["accented"]), p="a", pair="", f=f, m=m, a=a, x=x,
        y="No example yet. Forms from OpenRussian.", n="", score=score(cells + [r["bare"]]), src="d"))

for r in read("others.csv"):
    b = bare(r["bare"])
    if not CYR.match(b):
        continue
    m, a = gloss(r["translations_en"], False)
    if not m:
        continue
    add((b, "o"), dict(r=stress(r["accented"]), p="w", pair="", f="", m=m, a=a, x="",
        y="Does not change form, or its forms are not listed.", n="", score=score([r["bare"]]), src="d"))

# Tidy empty labels left by missing forms
for e in entries.values():
    parts = [x for x in e["f"].split(" · ") if x.strip() and not re.fullmatch(r"(gen\.|pl\.|comp\.|plural only|)\s*", x.strip())]
    e["f"] = " · ".join(parts)
    if re.fullmatch(r"[A-Za-z]+:\s*", e["x"] or "") or (e["x"] or "").endswith(": "):
        e["x"] = ""
    e["f"] = e["f"].replace(", ,", ",").strip(" ,")
    e["x"] = re.sub(r"(, )+$", "", re.sub(r", (, )+", ", ", e["x"]))

# Split each form's frequency among the lemmas that share it, by how common each lemma's own form is.
owners = {}
for key, e in entries.items():
    e["forms"] = e["score"] | {key[0]}
    e["w"] = word_frequency(key[0], "ru") + 1e-9
    for f in e["forms"]:
        owners.setdefault(f, []).append(e)
for key, e in entries.items():
    e["score"] = sum(word_frequency(f, "ru") * e["w"] / sum(o["w"] for o in owners[f]) for f in e["forms"])
    if "-" in key[0]:
        e["score"] *= 0.1   # wordfreq splits hyphenated words into 2 tokens, which inflates them
    if key[1] != "o" and (key[0], "o") in entries:
        e["score"] *= 0.2   # a rare noun/verb/adjective spelled like a common function word (пе́ред "front" vs перед)


# Part of speech for common function words that neither source labels (standard grammar facts).
FUNC = {}
for code, ws in {
    "prep": "в на с к по из у за от о об обо для до при без через после перед под над между про около среди вокруг против кроме вместо ради сквозь из-за из-под во со ко изо подо надо передо вдоль мимо возле",
    "c": "и а но или если чтобы хотя либо ибо зато однако причём притом будто словно пока раз",
    "pron": "я ты он она оно мы вы они себя кто что это этот тот весь сам свой мой твой наш ваш его её их какой который такой чей никто ничто некто нечто кто-то что-то кто-нибудь что-нибудь какой-то сам",
    "q": "не же бы ли ни вот ведь уж даже только лишь разве неужели именно вон да нет",
    "d": "так тоже также очень там тут здесь теперь сейчас потом тогда всегда никогда где куда откуда почему зачем когда как ещё уже просто вообще вдруг конечно опять снова сразу совсем почти слишком вместе давно скоро быстро хорошо плохо много мало больше меньше",
    "num": "один два три четыре пять шесть семь восемь девять десять сто тысяча оба",
    "x": "ну ой ах эх ох спасибо пожалуйста привет",
}.items():
    for w in ws.split():
        FUNC.setdefault(w, code)


# Hand fixes from the audit: headwords the sources left without stress (standard dictionary stress), proper names,
# glosses that were wrong, and prefix fragments that are not words.
HAND = {
    "это-то": ("э́то-то", None), "китай": ("Кита́й", None), "америка": ("Аме́рика", None), "ближе": ("бли́же", None),
    "проще": ("про́ще", "simpler"), "имеющийся": ("име́ющийся", None), "покрытый": ("покры́тый", None),
    "поставленный": ("поста́вленный", None), "обсуждаться": ("обсужда́ться", None), "побольше": ("побо́льше", "a bit more"),
    "более-менее": ("бо́лее-ме́нее", None), "записки": ("запи́ски", None), "скорей": ("скоре́й", None),
    "упоминаться": ("упомина́ться", None), "орудия": ("ору́дия", None), "прекрасное": ("прекра́сное", None),
    "много-много": (None, "lots and lots"), "оон": ("ООН", None),
}
DROP = {"северо", "военно"}
def adj_stress(head, form):
    """Long-form adjective endings keep the stress of the dictionary form: on the stem, or on the ending for -о́й."""
    if ACC in form or "ё" in form or sum(c in VOWELS for c in form) <= 1:
        return form
    if head.endswith("о" + ACC + "й"):
        return form[:-2] + form[-2] + ACC + form[-1] if len(form) >= 2 and form[-2] in VOWELS else form
    i = head.find(ACC)
    stem = head.replace(ACC, "")[:max(0, i)]
    if i > 0 and form.startswith(stem[:-1]) and form[:i] == head.replace(ACC, "")[:i]:
        return form[:i] + ACC + form[i:]
    return form

# Hand-written entries override the dataset, and are compared with it.
GROUP = {"m": "n", "f": "n", "n": "n", "vi": "v", "vp": "v", "a": "a"}
old = open(OLD, encoding="utf-8").read()
hand = re.findall(r'^\s*"([^"\n]+\|[^"\n]*)",\s*$', old, re.M)
disagree = []
for line in hand:
    r_, p, f, m, a, x, y, n, k = line.split("|")
    pos, _, pair = p.partition(":")
    b = bare(r_)
    g = GROUP.get(pos, "o")
    ds = entries.get((b, g)) or entries.get((b, "o")) or entries.get((b, "a"))
    if ds and ds["r"] != r_:
        disagree.append(f"{r_} (hand) vs {ds['r']} (OpenRussian)")
    sc = ds["score"] if ds else word_frequency(b, "ru")
    for key in [(b, g), (b, "o"), (b, "a")]:
        entries.pop(key, None)
    entries[(b, g)] = dict(r=r_, p=pos, pair=pair, f=f, m=m, a=a, x=x, y=y, n=n, k=k, score=sc, src="h")

for key in list(entries):
    if key[0] in DROP:
        del entries[key]
for key, e in entries.items():
    if e["src"] == "h":
        continue
    if key[0] in HAND:
        st_, gl = HAND[key[0]]
        if st_: e["r"], e["manual"] = st_, True
        if gl: e["m"], e["manual"] = gl, True
    if e["p"] == "a":
        e["f"] = re.sub(r"[а-яё\u0301]+", lambda mm: adj_stress(e["r"], mm.group(0)), e["f"].split(" · comp.")[0]) + (" · comp." + e["f"].split(" · comp.")[1] if " · comp." in e["f"] else "")
    if e["p"] == "a" and e["x"].startswith("Plural: "):
        e["x"] = re.sub(r"[а-яё\u0301]+", lambda mm: adj_stress(e["r"], mm.group(0)), e["x"])
ranked = sorted(entries.values(), key=lambda e: -e["score"])
deck, flagged = [], {"none": 0, "many": 0}
for e in ranked:
    if len(deck) >= N:
        break
    st = stress_status(e["r"])
    if st != "ok":
        flagged[st] += 1
    deck.append(e)

def clean(s):
    return (s or "").replace("|", "/").replace("\n", " ").replace('"', "'").strip()

def zkey(w):
    return w.replace(ACC, "").replace("ё", "е").lower()
def spos_all(w):
    """Indexes of all stressed vowels among the vowels (Zaliznyak marks 2 accepted stresses with 2 accents)."""
    vs = [i for i, ch in enumerate(w) if ch in VOWELS]
    return {k for k, i in enumerate(vs) if w[i] in "ёЁ" or (i + 1 < len(w) and w[i + 1] == ACC)}
def spos(w):
    a = spos_all(w)
    return min(a) if a else None
OTHER = [("предл", "prep"), ("союз", "c"), ("част", "q"), ("межд", "x"), ("предик", "pr"), ("числ", "num"), ("мс", "pron"), ("н", "d")]
def novowel_marks(w):
    return w
GENDERS = {"m": ("м", "мо", "м//с", "м//мо", "мо-жо"), "f": ("ж", "жо", "мо-жо", "жо⁺"), "n": ("с", "со", "м//с"), "pl": ("мн.",)}
ASPECTS = {"vi": ("нсв", "св-нсв"), "vp": ("св", "св-нсв")}
tally = {"h": 0, "z": 0, "s": 0, "!": 0, "?": 0, "m": 0}
conflicts = []
for e in deck:
    w = e["r"]
    zs = ZCAT.get(zkey(w), [])
    if " " in w or "-" in w:
        zs = []
    note = ""
    if not zs:
        status = "?" if e["src"] != "h" else "h"
    else:
        zpos = set().union(*[spos_all(hw) for hw, _ in zs])
        cats = {c for _, c in zs}
        if e["p"] in ("m", "f", "n") and "мн." in cats and not cats & {"м", "мо", "ж", "жо", "с", "со", "м//с", "мо-жо"}:
            e["p"], e["f"] = "pl", e["f"].replace("gen. ", "plural only · gen. ", 1) if "plural" not in e["f"] else e["f"]
            e["fixedpl"] = True
        if e["p"] == "w":
            for zc, code in OTHER:
                if any(c.startswith(zc) for c in cats):
                    e["p"] = code
                    break
        mine = spos(w)
        nv = sum(ch in VOWELS for ch in w)
        stress_ok = nv <= 1 or not zpos or (mine is not None and mine in zpos)
        if nv > 1 and mine is None and len(zpos) == 1:
            hw = next(hw for hw, _ in zs if spos(hw) is not None)
            if len(hw) == len(w) + 1 or len(hw) == len(w):
                e["r"] = hw if w[:1].islower() else hw
                stress_ok, fixed = True, True
            else:
                fixed = False
        else:
            fixed = False
        gram_ok = True
        if e["p"] in GENDERS:
            gram_ok = bool(cats & set(GENDERS[e["p"]])) or not (cats & {"м", "мо", "ж", "жо", "с", "со", "мн.", "м//с", "мо-жо"})
        elif e["p"] in ASPECTS:
            gram_ok = bool(cats & set(ASPECTS[e["p"]])) or not (cats & {"св", "нсв", "св-нсв"})
        if not gram_ok:
            ZG = {"м": "m", "мо": "m", "ж": "f", "жо": "f", "с": "n", "со": "n", "мн.": "pl"}
            ZA = {"св": "vp", "нсв": "vi"}
            table = ZG if e["p"] in GENDERS else ZA
            picks = {table[c] for c in cats if c in table}
            if len(picks) == 1:
                e["p"], gram_ok, e["fixedpl"] = picks.pop(), True, True
        if stress_ok and gram_ok:
            status = "h" if e["src"] == "h" else ("s" if fixed or e.get("fixedpl") else "z")
        else:
            status = "!"
            bits = []
            if not stress_ok:
                bits.append("Zaliznyak: " + " or ".join(sorted({hw for hw, _ in zs if spos_all(hw)})))
            if not gram_ok:
                ZN = {"м": "masculine", "мо": "masculine", "ж": "feminine", "жо": "feminine", "с": "neuter", "со": "neuter", "мн.": "plural only", "св": "perfective", "нсв": "imperfective", "св-нсв": "both aspects", "п": "adjective"}
                bits.append("Zaliznyak: " + ", ".join(sorted({ZN.get(c, c) for c in cats})))
            note = "; ".join(bits)
            conflicts.append(w + ": " + note)
    b0 = bare(e["r"])
    if e["src"] != "h" and b0 in FUNC and e["p"] in ("w", "q", "d", "c", "a", "pr", "x", "prep", "pron", "num"):
        e["p"] = FUNC[b0]
    unmarked = [w for w in re.findall(r"[А-Яа-яЁё\u0301]+", e["f"] + " " + e["x"]) if sum(c in VOWELS for c in w) > 1 and ACC not in w and "ё" not in w.lower()]
    if unmarked and e["src"] != "h" and not note:
        note = "Some forms have no stress mark in the source: " + ", ".join(dict.fromkeys(unmarked[:3]))
    if e.get("manual") and status in ("?", "z"):
        status = "m"
    e["v"], e["zn"] = status, note
    tally[status] += 1

lines = []
for e in deck:
    if e["src"] != "h":
        e["y"], e["n"] = "", e["zn"]
    lines.append("|".join(clean(x) for x in [e["r"], e["p"] + (":" + e["pair"] if e["pair"] else ""), e["f"], e["m"], e["a"], e["x"], e["y"], e["n"], e.get("k", ""), e["v"]]))

json.dump(lines, open(f"{OUT}/deck.json", "w", encoding="utf-8"), ensure_ascii=False)
open(f"{OUT}/conflicts.txt", "w", encoding="utf-8").write("\n".join(conflicts))
with open(f"{OUT}/russian_top{N}_anki.tsv", "w", encoding="utf-8") as t:
    t.write("#separator:tab\n#html:false\n#columns:Russian\tEnglish\tGrammar\tForms\tMore\tExample\tExample EN\tNote\tTags\n")
    POSN = {"m": "masculine noun", "f": "feminine noun", "n": "neuter noun", "pl": "plural-only noun", "vi": "imperfective verb", "vp": "perfective verb", "a": "adjective"}
    for i, e in enumerate(deck):
        band = next(b for b in (100, 500, 1000, 2000, 3000, 5000, 7500, 10000, 10**9) if i < b)
        gramm = POSN.get(e["p"], "word") + (" · partner " + e["pair"] if e["pair"] else "")
        ex, exen = (e["x"], e["y"]) if e["src"] == "h" else ("", "")
        VT = {"m": "stress-added-by-hand", "h": "checked-by-hand", "z": "matches-zaliznyak", "s": "corrected-from-zaliznyak", "!": "sources-disagree", "?": "one-source-only"}
        tags = f"top{band} {e['p']} {VT[e['v']]}"
        t.write("\t".join(clean(x) for x in [e["r"], e["m"] + ("; " + e["a"] if e["a"] else ""), gramm, e["f"], "" if e["src"] == "h" else e["x"], ex, exen, e["n"] or e.get("zn", ""), tags]) + "\n")

report = {"mixed_alphabet_forms_dropped": MIXED, "verification": tally, "conflicts_first_40": conflicts[:40], "conflict_count": len(conflicts),
    "entries": len(deck), "hand_checked": sum(e["src"] == "h" for e in deck), "from_openrussian": sum(e["src"] == "d" for e in deck),
    "stress_missing": flagged["none"], "stress_multiple": flagged["many"], "examples": sum(e["src"] == "h" for e in deck),
    "hand_vs_dataset_stress_disagreements": disagree,
    "by_kind": {k: sum(e["p"] == k for e in deck) for k in ("m", "f", "n", "pl", "vi", "vp", "a", "w", "d", "q", "c", "pr", "x", "prep", "pron", "num")},
    "rank_101_to_120": [e["r"] for e in deck[100:120]], "last_10": [e["r"] for e in deck[-10:]],
}
json.dump(report, open(f"{OUT}/report.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(report, ensure_ascii=False, indent=1))
print("deck.json bytes:", len(json.dumps(lines, ensure_ascii=False).encode()))

# ---------- Compact packing for the widget ----------
# Cyrillic fields use ' for stress (1 byte) in place of U+0301 (2 bytes). In forms, a word that shares its start
# with the headword is written as <number of shared characters><rest>: го'лову after голова' is "2'лову".
LABELS = [("Plural: ", "L:"), ("Past: ", "T:"), ("Short: ", "S:"), ("plural only", "N2"), ("no plural", "N1"), ("indeclinable", "N3"), ("Never changes form", "N4"), ("Singular: ", "U:"), ("gen. ", "G "), ("pl. ", "P "), ("comp. ", "C "), (" · ", ";")]
WORD = re.compile(r"[а-яёА-ЯЁ'\u0301-]+")
def tick(s):
    return s.replace(ACC, "'")
def enc_word(head, w):
    k = 0
    while k < len(head) and k < len(w) and head[k] == w[k]:
        k += 1
    code = str(k) + w[k:]
    return code if k >= 2 and len(code.encode()) < len(w.encode()) else w
def enc(head, text):
    text = tick(text)
    for a, b in LABELS:
        text = text.replace(a, b)
    return WORD.sub(lambda m: enc_word(head, m.group(0)), text)
def dec(head, text):
    text = re.sub(r"(?<![\w'])(\d+)([а-яё'\-]*)", lambda m: head[:int(m.group(1))] + m.group(2), text)
    for a, b in reversed(LABELS):
        text = text.replace(b, a)
    return text.replace("'", ACC)

CYRS = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"
ASCS = "abvgdeqjzixklmnoprstufhcwyMRyEOAB"
ASCS = "abcdefghijklmnopqrstuvwxyzABDEFHI"   # 33 ASCII letters, none of them used by a label (G P C L T S U N)
TO_A, TO_C = str.maketrans(CYRS, ASCS), str.maketrans(ASCS, CYRS)
assert len(set(ASCS)) == 33
def squash(t):
    assert not re.search(r"[A-Za-z]", re.sub(r"\b(G|P|C|L|T|S|U|N\d)\b", "", t)), t
    return t.translate(TO_A)
def unsquash(t):
    out, i = [], 0
    return re.sub(r"[a-zABDEFHI]", lambda m: m.group(0).translate(TO_C), t)
packed, bad = [], 0
for line in lines:
    r, p, f, m, a, x, y, n, k, v = line.split("|")
    head = tick(r)
    pos, _, pair = p.partition(":")
    if v == "h":
        rec = [head, pos + (":" + tick(pair) if pair else ""), tick(f), m, a, tick(x), y, n, k, v]
    else:
        rec = [squash(head), pos + (":" + squash(enc(head, pair)) if pair else ""), squash(enc(head, f)), m, a, squash(enc(head, x)), "", n, "", v]
        h2 = unsquash(rec[0])
        got_pair = dec(h2, unsquash(rec[1].split(":", 1)[1])) if pair else ""
        for orig, got in ((r, h2.replace("'", ACC)), (f, dec(h2, unsquash(rec[2]))), (x, dec(h2, unsquash(rec[5]))), (pair, got_pair)):
            if orig != got:
                bad += 1
                if bad < 5:
                    print("ROUND-TRIP FAIL", r, repr(orig), repr(got))
    rec = [rec[-1]] + rec[:-1]          # verification code first, so empty fields at the end can go
    while rec and rec[-1] == "":
        rec.pop()
    packed.append("|".join(rec))
blob = "\n".join(packed)
open(f"{OUT}/deck_packed.txt", "w", encoding="utf-8").write(blob)
print("round-trip failures:", bad, "of", len(lines), "· packed bytes:", len(blob.encode()))
