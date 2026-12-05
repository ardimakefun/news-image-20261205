# The World in One Day — Saturday, 5 December 2026

[![make.fun](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205)
[![Rank](https://make.fun/badge/news-image-20261205/ardimakefun/news-image-20261205/rank.svg)](https://make.fun/bounty/news-image-20261205/leaderboard)
[![Reward](https://make.fun/badge/news-image-20261205/ardimakefun/news-image-20261205/reward.svg)](https://make.fun/bounty/news-image-20261205)

Entry for the make.fun bounty [news-image-20261205](https://make.fun/bounty/news-image-20261205): sum up 5 December's world news in one image.

An illustrated single-page world news front-page graphic summarizing **33 verified, dated, and sourced news stories** from **Saturday, 5 December 2026** across all six inhabited continents, built for the `news-image-20261205` challenge.

## Contents

- `main.py` — Deterministic Python 3.13 entrypoint (standard library only, zero network, zero third-party dependencies) that writes the pre-rendered `1024x1024` PNG (`<= 1 MiB`) to `/output/entry.png`.
- `assets/news-2026-12-05.png` — The rendered `1024x1024` front-page broadsheet (`853,852` bytes, lossless 24-bit RGB PNG).
- `build.py` — Reproducible build script that generates the HTML/CSS/SVG front page (15 bespoke editorial SVG illustrations + 20-pin 1:1 equirectangular world map + 24-hour UTC timeline + markets KPI bar + strict 5 Dec date audit), renders at 2× DPR via headless Chrome, and downsamples via Pillow Lanczos to `1024x1024`.
- `LICENSE` — MIT License.

## Running

```sh
python main.py
```

By default `main.py` writes `/output/entry.png` (or pass a custom path as `argv[1]` or `OUTPUT_PATH`). Two consecutive runs produce byte-identical output.
