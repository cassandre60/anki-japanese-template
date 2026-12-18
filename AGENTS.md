# AGENTS.md — agent entry point

Modern, ultra-compact Japanese sentence-mining note type for Anki.
Desktop: Arch Linux Qt6 WebEngine (widescreen, dense). Mobile: Galaxy A50
AnkiDroid WebKit (ultra-compact). This file is the entry point — the
methodology lives in the repository structure, not in this file.

## Authority hierarchy

```text
PRODUCT.md             → what the product must do
MVP.md                 → current scope (agents never widen it unasked)
ARCHITECTURE.md        → technical structure (+ docs/adr/ for lasting decisions)
QUALITY.md             → properties that must remain true
TEST_STRATEGY.md       → how those properties are verified
IMPLEMENTATION_PLAN.md → task graph + status (work the next READY task)
AGENTS.md (this file)  → how to navigate and operate within all of the above
```

`CODE ≠ specification.` Code implements the specs; tests enforce them.

## Read order

1. `PRODUCT.md` + `MVP.md` — what and what-now.
2. `ARCHITECTURE.md` (+ relevant `docs/adr/`) — how it is structured.
3. `QUALITY.md` + `TEST_STRATEGY.md` — invariants + enforcement.
4. `IMPLEMENTATION_PLAN.md` — current work and dependencies.
5. Session bootstrap below, then the existing code.

## Development loop (the repeating unit)

```text
SELECT READY TASK → UNDERSTAND → SMALL CONTRACT → TEST/CHECK → IMPLEMENT
  → TARGETED CHECKS → ./verify → UPDATE STATE/DOCS (only if changed)
  → COMMIT → CI → NEXT READY TASK
```

- Work the next task whose dependencies are COMPLETE; never `Build the MVP`.
- Split the task into the smallest meaningful contracts (validated bricks);
  write the test/check before or alongside each brick, then implement only
  enough to satisfy it.
- Targeted suites while iterating, `./verify` before declaring done.
- Bugs branch inside the loop: diagnose → fix → **add regression test** →
  verify → continue. After ~3 blind retries, stop and diagnose root cause
  (stronger model, then human); fix the cause class (spec, invariant, test,
  architecture, tooling) so the system gets stronger.
- MVP completion adds an end-to-end validation (real user journey in
  `MVP.md`) before release; post-MVP changes go product decision →
  architecture reassessment → tasks → loop → release.

## Operating rules

### 0. Field-Name Bootstrap (fields live in Anki, never in the repo)

Note-type fields are managed **exclusively inside the Anki UI**. At session
start, **before** any template work, run `python3 fetch_anki_fields.py` and
read the gitignored `.anki_fields.json` for exact names/descriptions. If
Anki/Anki-Connect is unreachable, **stop and ask the user to start Anki** —
never guess, invent, or reuse field names from memory or chat history.

### 1. Local files are the single source of truth

All edits happen in the local `.template.anki` / `.css` files. Never instruct
edits inside the Anki UI. Tooling is stdlib-only Python.

### 2. Release workflow (one command, not five)

After **every** template/CSS modification, finish with exactly one command:

```bash
./finish.sh "<semantic commit message>"
# --local: sync + commit only · --minor: bump v1.x.0
# --prompt "text": archive prompt (rule 3) before anything runs
```

Chain (stops on first failure): `0.` `./verify` (side-effect-free gate —
it already builds and validates the release apkg) →
`1.` version stamp → `2.` `sync_to_anki.py` (pre-sync snapshot to gitignored
`backups/<timestamp>/`) → `3.` commit → `4.` push main → push tag.
The tag push triggers `release.yml`: CI runs `./verify`, builds the apkg,
and publishes the GitHub release (ADR 007 — the desktop never builds or
uploads the asset; the apkg is for other installers, the maintainer's Anki
is fed by the sync step). Build the artifact locally only on demand
(`python3 build_sample_apkg.py`; the one-time first-CI-release check is
done — v1.8.80 proved the path). The apkg ships as a Release asset, never
in the repo. Do not skip, reorder, or substitute steps.

### 3. Prompt archiving

Archive every new user prompt to `chat_history/opencode_prompts.txt`
(prompt text + `---` separator) before/with its commit — preferably via
`./finish.sh --prompt "<user prompt>" "<message>"`.

### 4. Technical constraints (summaries; full rules in QUALITY.md)

Zero-reflow reveal (hidden rt, hover/tap, `F`; hero + sentence native ruby
with `"palt"` small-kana metrics and `rt text-align: start` — hero at
`0.55em`, sentence at browser-default `0.5em`; a long reading expands its
base slot instead of colliding with the next; sentence clamp bumped ~+11%
desktop and mobile, mobile expression/sentence hierarchy restored ~1.9x,
per-kanji distribution) ·
native-only
circular audio (`文`/`言葉`, sibling replay link, debounce, playback
indicator — not true progress) · image sentence front (ADR 009:
image-only `Sentence` promoted, `#image` + usable image, or pure
empty-`Sentence`+`Picture`; `#listening` tag outranks, classic-listening
below; §12b readable uncropped + front lightbox; skips mature mode) ·
`R` is Anki-owned (never a template
shortcut) · Mature Word Mode (`LONG_INTERVAL_DAYS = 365`,
desktop-only AnkiConnect content search — one fallback-only path for
reviewer and Browse previewer (live `guiCurrentCard` read removed),
never picks
candidate 0, sentence fallback, mobile intentionally degrades to the
sentence front and makes no network request (`post` UA-guard), listening
untouched,
anti-flash gate) · `#listening` requires usable audio (Policy B: falls back
to sentence without it) · `:has()` is intentional architecture · no debug
badges or verbose labels · vanilla scoped JS resilient to WebView DOM re-use.

## File map

`Card 1 - Front.template.anki` (front modes + Mature Word Mode) ·
`Card 1 - Back.template.anki` (grid, audio, lightbox) ·
`Card 1 - Style.css` (themes, layout, compactor §6b, truncator §6c) ·
`fetch_anki_fields.py` · `sync_to_anki.py` · `fetch_sample_deck.py` ·
`build_sample_apkg.py` · `verify` · `finish.sh` ·
`.github/workflows/` (verify.yml + release.yml) ·
`tests/` (compactor + templates + front_modes + mature_content + layout +
readability + cloze_fallback + sample_apkg) · `docs/adr/` · `chat_history/` ·
`samples/` (committed release fixtures) · `dist/` + `backups/` (gitignored).

## Lessons Learned

- [2026-12-07, OpenCode] Anki does not put a replay link in the card DOM for
  a real `[sound:...]` field: its renderer emits the placeholder token
  `[anki:play:a:N]` (`a` = audio index) and the clickable control is created
  only after the template scripts run. Any template predicate that decides
  "is there playable audio" must accept that token. Verified by: inspecting
  `card.render_output()` for note `1749585065794` in QtWebEngine 6.11 — the
  gate added in v1.8.85 removed every real audio button (back) and rejected
  the listening view (front) until fixed in v1.8.88.
- [2026-12-07, OpenCode] Template JS that branches on renderer-produced DOM
  must be tested against the renderer's real output, never a hand-written
  fixture of the assumed shape: the v1.8.85 audio gate shipped with green
  tests (`[sound:...]` + replay-link fixtures) while deleting all real audio
  buttons. Verified by: fail-to-pass regression tests now pin
  `[anki:play:a:N]` (kept) and `[anki:play:]` (rejected) in
  `tests/test_audio_gating.py` and `tests/test_front_modes.py`. Decision: a
  committed real-render fixture / CI live render was declined (stale-fixture
  risk vs. CI dependency cost) — the token cases are the standing guard.
- [2026-12-10, OpenCode] Anki's template parser scans `<script>` text too:
  a literal `{{...}}` inside a JS comment is parsed as a field reference
  and `sync_to_anki.py` fails with `Field '...' not found` (a
  `{{edit:...}}` comment example in the clean-copy handler, caught live
  at sync after `./verify` passed). Template scripts must contain no
  mustache references except the special `{{Type}}`; guarded by
  `tests/test_copy_furigana.py`. Verified by: Anki-Connect sync error on
  the v1.8.90 attempt, then clean sync after rewording the comment.
- [2026-12-08, OpenCode] Anki renders its own `#_flag` / `#_mark` chrome
  outside `#qa` and un-hides it (`_drawFlag`) before the async card HTML —
  which carries the note type CSS — is injected. Hiding the front's flag
  from the card CSS therefore leaves a first-paint race (a flagged card
  flashes its red flag). The race can only be closed from reviewer scope:
  the collection's `reviewExtra` (inserted at reviewer/previewer init, before
  any card). AnkiConnect has no config action, so `sync_to_anki.py` cannot
  set it; README Installation documents the one-time Debug Console line.
  Verified by: Anki's exact reviewer document in QtWebEngine 6.11 — flag
  `display:block` before the card CSS, `none` after; with the `reviewExtra`
  rule present from init it is `none` before, on, and after the card.
  Applied to the local `User 1` collection on 2026-12-08 (written with
  Anki's own library while Anki was closed) and confirmed by the user on
  flagged card 1729075329042 — no front flag flash, back keeps its flag.
- [2026-12-11, OpenCode] Wide-card (§17b) top-padding compensation lived
  only on `.word-display` and the hero grid hugs a center word, so
  wordless backs (sentence-only cards: no Expression/furigana/Word
  Audio) rendered a lone audio button flush at the top border and off
  center, with doubled separators (no definition between the pair) and
  inert X/C hints. Wordless layouts need explicit fallbacks; verified
  by fail-to-pass probes in `tests/test_layout.py` (wordless wide +
  mobile geometry) and `tests/test_shortcut_clicks.py` (hint gating)
  built from card 1770666360374's real field shape.
- [2026-12-12, OpenCode] On wordless cards whose secondary fields hold
  only `<hr>` sentinels (card 1776809516863: Kanji Notes/Notes = `<hr>`),
  initSecondarySection correctly self-removes the empty More section —
  but that also gated out the C hint and left the card's tags bar
  permanently unreachable, since tags only ever showed via More/C.
  Diagnosis must start from the card's real field shape (fetch via
  AnkiConnect) and, where renderer output matters, `render_output()`
  from a backup copy — the fix makes C toggle the tags bar when no More
  toggle exists and keeps the C hint when a tags bar with content is
  present. Verified by: fail-to-pass hr-sentinel case in
  `tests/test_shortcut_clicks.py` plus a headless-Chrome run of the
  card's real rendered back.
- [2026-12-14, OpenCode] `Picture` renders into both scenic rails, so each
  rail contains every picture in the field: two pictures stacked
  full-bleed (only the last painted) while the lightbox opened the first
  (card 1768170176701). Band splits two pictures (halves on narrow,
  pic1/pic2 wide rails) in manga (right-to-left) order; the lightbox
  dedupes by `src` across rails, shows both side by side, and closes on
  any overlay click (backdrop-only gating left dismissal to the exact
  gaps around the images). Verified by: fail-to-pass probes
  in `tests/test_yukei.py` built from that card's field shape.
