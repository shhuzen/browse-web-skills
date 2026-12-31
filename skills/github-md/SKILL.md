---
name: github-md
description: "Writing a GitHub README / MD file: structure, shields.io badges, section icons, charts, honest numbers, EN + RU language versions, the matching X post. Load before creating or restyling any GitHub README."
version: 1.0.0
author: shhuzen
license: MIT
platforms: [windows, macos, linux]
metadata:
  tags: [github, markdown, readme, docs, style]
---

# github-md: clean Markdown for GitHub

Rules (proven on a real local-LLM repo, 2026-12-30):

1. **README structure** (order matters):
   - `# Title` naming the model and hardware (be concrete)
   - A shields.io badge line (see 2)
   - Language switcher with relative links: `English (README.md) | Русский (README.ru.md)`
   - 2-3 sentences: what it is and why it is interesting
   - 🖥 `## Hardware` - a table
   - ⚙️ `## Engine & settings` - a list + a code block with the launch profile
   - 📊 `## Results` - a metrics table (the headline numbers in bold), charts next to it `![...](graph2.png)`
   - 🚀 `## What actually helped` / 🐌 `## What did not` - two lists
   - ⚖️ `## Comparisons` - a table on the same hardware, a "Notes" column with honest caveats
   - ✍️ `## Honest note` - what wrote it (a local model, no cloud)
2. **Badges** (shields.io, static, only facts from logs): `https://img.shields.io/badge/gen_71.6_tok_s-71.6-brightgreen`, `.../100K_ctx-blue`, `.../100%25_local-35B_MoE-6d28d9`, `.../6GB_VRAM-orange`.
3. One emoji icon per section; GitHub renders them natively.
4. **Charts**: dark-theme PNGs rendered at 2x scale by any local chart tool. Relative links, files in the repo root.
5. **Accuracy**: every number comes from a log/CHANGELOG; never round in your own favor. Numbers you cannot source are cut, not guessed.
6. **Language versions**: EN is primary, RU is a mirror; structure and numbers identical in both.
7. **The X post**: one tweet with the headline numbers + an emoji list + the repo link; attach the chart image to the tweet.
8. Before handoff: images exist, numbers are cross-checked with logs, the language switcher points at real files.
