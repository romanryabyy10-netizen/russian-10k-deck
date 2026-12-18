# Russian 10K deck

The 10,000 most frequent Russian words, with stress, gender or aspect, aspect partners, key forms and English meanings, for a spaced-repetition Home Screen widget. Also exported for Anki (`export/russian_top10000_anki.tsv`).

## Sources
- **Words, stress, forms, meanings:** [OpenRussian](https://en.openrussian.org) dictionary export ([Badestrand/russian-dictionary](https://github.com/Badestrand/russian-dictionary)), CC BY-SA 4.0.
- **Frequency:** [wordfreq](https://github.com/rspeer/wordfreq), which blends subtitles, web text, news, Wikipedia and social media.
- **Cross-check:** A. A. Zaliznyak, *Grammatical Dictionary of Russian*, 6th ed. 2010 ([gramdict/zalizniak-2010](https://github.com/gramdict/zalizniak-2010), CC BY-NC 4.0). Used only to check and correct stress, gender and aspect; its text is not copied here.

## Ranking
Lemma-based. A word's score is the sum of the frequencies of all its inflected forms. A form shared by several lemmas (лет is a form of год and of лета) is split among them by how common each lemma's own form is. Hyphenated words are discounted (wordfreq splits them into two tokens), and rare nouns spelled like common prepositions (пе́ред "front part") are discounted too.

## Verification (every entry, by script)
| Code | Meaning | Count |
|---|---|---|
| h | checked by hand against OpenRussian, and against Zaliznyak | 74 |
| z | stress and gender/aspect match Zaliznyak | 9,036 |
| s | corrected from Zaliznyak (missing stress, gender, aspect, plural-only) | 62 |
| ! | stress differs between the sources: both are shown on the card | 22 |
| m | stress added by hand where both sources had none, or a wrong gloss fixed | 18 |
| ? | not in Zaliznyak (mostly newer words): one source only | 788 |

`export/conflicts.txt` lists the disagreements. `export/report.json` has the counts, plus 11 forms dropped because the dataset mixed Latin letters into Cyrillic. Translations come from OpenRussian alone: there is no second open Russian–English dictionary to check them against. Nothing here was checked by a person except the 74 "h" entries.

## Format of `deck/NNN.txt`
Words 100·NNN+1 to 100·NNN+100, one per line, fields split by `|`:
`verification | stressed word | part of speech[:aspect partner] | forms | meaning | more meanings | more forms | example (EN) | note | group`.
To keep it small: in the Russian fields `'` marks stress (after the vowel), the 33 Cyrillic letters are written as the ASCII letters `abcdefghijklmnopqrstuvwxyzABDEFHI` (а…я in alphabet order), and a form like `4ы` means "the first 4 characters of the word, then ы". Hand-checked lines (`h`) are plain Cyrillic. `scripts/test_pack.js` decodes all 10,000 and checks them against the unpacked data.

## Licence
CC BY-SA 4.0, as the OpenRussian data it is built from.
