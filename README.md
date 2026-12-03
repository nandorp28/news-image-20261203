# news-image-20261203 — The World in One Day

[![news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203)
[![Rank](https://make.fun/badge/news-image-20261203/nandorp28/news-image-20261203/rank.svg)](https://make.fun/bounty/news-image-20261203)
[![Reward](https://make.fun/badge/news-image-20261203/nandorp28/news-image-20261203/reward.svg)](https://make.fun/bounty/news-image-20261203)

A one-image front page summing up the world's news of **Thursday 3 December 2026** — 40 stories, 10 regions, 18 fields — drawn entirely in code.

## The image

`main.py` (Python 3.13, standard library only) draws a 1024×1024 newspaper front page and writes it to `$MAKEFUN_OUTPUT_DIR/entry.png`:

- **Masthead** — "THE WORLD IN ONE DAY — THURSDAY 3 DECEMBER 2026", 40 stories / 10 regions / 18 fields, early edition 09:30 UTC.
- **KPI strip** — the day's own numbers: 25 killed in the Kyiv strikes, 100+ feared dead off Mauritania, Buffett at 96, Trump's $1.5tn defence ask, the 419–4 Epstein bill House vote, Kenya's 20,000 barrels a day.
- **Region bars + UTC timeline** — where the news came from, and the day so far.
- **3 heroes, each with a drawn scene, data chip, confidence badge and WHY line** — the Kyiv strikes (25 dead, German embassy damaged), Warren Buffett mourned at 96, and the Epstein files bill reaching Trump.
- **9 secondaries with drawn scenes** — Nvidia's Huang grilled on China chips, Kim–Xi in Beijing, Trump's $1.5tn budget demand, the Mauritania boat, Papua unrest, the Riyadh missile debris, India's seat-redraw bill, Korea's ex-first lady, and Gukesh's Game 7 draw.
- **World map** with numbered pins for the 12 pictured stories, a printed confidence legend (OFFICIAL / CONFIRMED / REPORTED / CLAIM), an ALSO list of stories 13–40 each with its source, a STILL TO COME (UTC) box, and a DATE CHECK footer naming what was reported today vs. what happened earlier.

All art is drawn, not photographs. Every story is a real event of 3 December 2026, reported that day by the BBC, Reuters, AP, CNN, NPR, Al Jazeera, The Guardian, France 24 and others; events that happened late on 2 December but were first reported on 3 December are labelled honestly in the DATE CHECK footer.

## Run it

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

No network, no dependencies beyond the Python standard library (no Pillow — the PNG is encoded with `zlib` + `struct`, and the type is a hand-built vector stroke font). The run is deterministic: two runs write byte-identical `entry.png` (311,030 bytes, 1024×1024).

## License

MIT — see [LICENSE](LICENSE).
