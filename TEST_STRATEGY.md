# TEST_STRATEGY.md — how QUALITY.md is mechanically verified

```text
QUALITY.md (WHAT must remain true)
  → TEST_STRATEGY.md (HOW it is verified)
    → tests / linters / headless checks / CI
```

## Layers (narrow → broad)

```text
tiny brick test → targeted suite → ./verify → CI (clean env)
```

While iterating, run the targeted suite; before declaring a task complete,
run `./verify`; CI re-runs `./verify` after every push.

## Enforcement map

| Requirement (QUALITY.md) | Enforcement |
| --- | --- |
| Compactor keeps 1st dictionary, ≤2 senses, no appendices; extended definition untouched; rules scoped to `.primary-definition` | `tests/test_compactor.py` — extracts real `display:none` rules from CSS §6b, applies to `tests/fixtures/*.html` (bs4 + soupsieve) |
| Front furigana ban; raw Sentence/Expression present | `tests/test_templates.py` §1 |
| Audio aria-labels; native-only controller; sibling replay source; debounce; restart-only | `tests/test_templates.py` §§2–3b |
| Cloze probe shape, trio gate, `<b>` rebuild, in-place body highlight, bold guard; image-only sentence never rebuilt over | `tests/test_templates.py` §2c + `tests/test_cloze_fallback.py` case 5 (headless Chrome) |
| Yūkei scenic band: one `Picture` reference; photo/fallback conditionals; accessible photo trigger; no retired inline thumbnail; corrected `saturate()` + `overlay` pipeline; wide-pane side rails (zero flow, full-height clip, visible photo/fallback, warm tint, reclaimed top padding, cool dark-theme accent, rail hit-testing, content layer); narrow/phone top band unchanged; fallback reduced motion; two-picture manga reading-order invariant (exact rules + geometry probes) | `tests/test_yukei.py` — back-template/CSS structural contracts plus headless Chrome interaction/layout probes at phone, narrow-pane, and wide-pane widths; runs during the minimal-front isolation branch |
| Lightbox any-click close, dialog semantics, alt | `tests/test_templates.py` §4 |
| Balanced Anki conditionals | `tests/test_templates.py` §5 |
| Minimal redesign: no default tags bar / frequency badges; More collapse; revealed tags stay in-flow and are scrolled into view (no overlay/clipping); state label; F/T shortcuts; listening resolver wiring | `tests/test_templates.py` §§6b–6c + `tests/test_shortcut_clicks.py` + `tests/test_back_more.py` (revealed-tag geometry) |
| `:focus-visible`, reduced motion, content-driven sizing, context-grid fallback, clamp() authority, no JS font override | `tests/test_templates.py` §§6–7 |
| Mature Word Mode: const, desktop-only retrieval, no executable AnkiDroid JS API / bridge code, mobile degrades to sentence, no `note:` clause, front anti-flash gate, word-mode CSS | `tests/test_templates.py` §8b + `tests/test_front_flash.py` (real stylesheet: container hidden at first paint, CSS-only bounded reveal with no script, exactly one of sentence/word shown in each mode, back not gated) |
| Mature content-search fallback: never picks candidate 0, Sentence + cloze-body discriminators, fails safely on ambiguity, exact-card resolution | `tests/test_mature_content.py` — extracts the content-search block verbatim, runs 6 headless Chrome cases with mocked AnkiConnect (skipped gracefully without Chrome) |
| Listening Policy B + exactly-one-button: `#listening` without audio → sentence front; `#listening` with audio → listening front; both-views markup → exactly one active; dead/duplicate views removed | `tests/test_front_modes.py` — 12 state harnesses in headless Chrome (skipped gracefully without Chrome) |
| Image front (ADR 009): image-only `Sentence` promoted (pure or glossed); `#image` + usable `Picture` → image front; `#image` without usable image → sentence; pure empty-`Sentence`+`Picture` beats classic-listening; text+audio+decorative-`Picture` stays listening; `#listening` tag outranks image shapes; exactly one test surface; front lightbox opens on image click, closes on any click and on `Escape` | `tests/test_front_modes.py` — extracted LISTENING+IMAGE resolver harnesses in headless Chrome; `tests/test_templates.py` §6g structural contracts (branches, resolver wiring, §12b CSS, hint) |
| Listening audio source: tag-listening-view binds to `{{Sentence Audio}}` (not `play:a:0`), Word Audio fallback, label matches | `tests/test_templates.py` §6d |
| Audio buttons require playable content, not field presence: sentinel values (`null`, `NULL`, whitespace, placeholder text) never leave a dead 言葉/文 button; empty rows self-remove; real audio is recognised in every renderer form — native replay link, `<audio>`, raw `[sound:...]`, and Anki's rendered `[anki:play:a:N]` placeholder (regression: v1.8.85–v1.8.87 removed every real audio button because only the first three were accepted); the pure-listening sentence fallback survives a rejected junk audio field; the tag view's stub link is cross-checked against the classic view's real field | `tests/test_audio_gating.py` (real back JS in headless Chrome: replay link / `[sound:]` / `[anki:play:]` / `<audio>` kept; `null`/whitespace/`[sound:]`/`[anki:play:]` bogus removed) + `tests/test_front_modes.py` junk-audio + `[anki:play:]` harnesses + `tests/test_templates.py` §10a |
| R shortcut is Anki-owned (never in template shortcut UI); playback indicator terminology | `tests/test_templates.py` §§6e–6f |
| Shortcut hints are clickable controls: `<button data-shortcut>` markup, one shared `applyShortcut` action table for keys + clicks, CSS affordance | `tests/test_templates.py` §6e2 (structural) + `tests/test_shortcut_clicks.py` (headless Chrome: click Z/X/C toggles the same state the keys do, inner `<kbd>` click, C never touches the translation, unbound keys inert, missing translation/More degrades without errors, hr-sentinel wordless card 1776809516863: empty More self-removes yet C reveals the tags bar and its hint survives) |
| finish.sh deterministic ordering (commit → push main → tag; no-op protection; never publishes itself) | `tests/test_templates.py` §9 |
| Publishing is CI-owned (ADR 007): release.yml is tag-triggered, gates on `./verify`, builds the apkg, uploads the asset | `tests/test_templates.py` §9 (release.yml contract) |
| Stdlib-only sync, microsecond backups, finish.sh no-op guard | `tests/test_templates.py` §9 |
| Content-driven height, no h-overflow, furigana containment, type hierarchy, 3-line clamp + one-way expand, listening target size, context grid, More collapsed by default, footer containment; grouped sentence furigana distributes per kanji (`除菌[でる]` → で/除, る/菌) with start-aligned `rt`; hero per-kanji readings never collide (`勉[べん]強[きょう]`, `住[じゅう]所[しょ]`, mixed bare kana, long single-kanji readings) and stay above their `rb` | `tests/test_layout.py` — headless Chrome on the **real** stylesheet, painted per-character `Range` boxes (not slot boxes); skipped gracefully when Chrome is absent, but **fails loudly without a Japanese font** (tofu metrics would silently invalidate every box measurement; CI installs `fonts-noto-cjk`) |
| Shortcut hints stay usable on phones: visible (never `display:none`), ≥44px tall, all three in one row inside the card | `tests/test_layout.py` mobile probes (desktop too) |
| Zero-reflow reveal (issue #9): sentence `line-height` reserves `--furigana-headroom`; sentence `rt` stays `visibility:visible; opacity:1; color:transparent` at rest and reveals via `color` ink only; base/ruby rects identical | `tests/test_layout.py` computed-style + headroom probe — applies the real `ruby:hover rt` / `.furigana-mode ruby rt` declarations, diffs every computed property (must change only foreground ink color, never `opacity`/`visibility`/layout), and asserts rect identity ≤ 0.01px |
| Clean copy: Ctrl+C from the (still editable) back fields pastes base text without readings — one idempotent capture-phase `copy` handler strips `rt`/`rtc` (plain via clone `innerText`, block newlines kept; cleaned HTML), no-`rt`/outside-card/reading-only selections keep the native path; hidden sentence readings never paint under `::selection` while hover/`F`-mode reveals do | `tests/test_copy_furigana.py` — structural checks (`{{edit:…}}` preserved, handler + `rt::selection` rules) + headless Chrome on the **real** stylesheet with contentEditable sentence/hero: editable native selection precondition carries readings, clipboard payload is stripped, multi-block newlines survive, re-init does not stack listeners, `::selection` computed paint hidden vs `furigana-mode` |
| Muted text meets WCAG AA in both themes; hint bar/source footer carry no opacity multiplier; frequency stars, Z/X/C labels, and small audio label keep a 12px floor | `tests/test_readability.py` — stdlib CSS token/rule parser; no browser |
| Listening resolver behavior: classic audio-only fields and `#listening` tag activate the audio front; gloss/no-tag, no-audio, and Frequency-legacy shapes keep the sentence front | `tests/test_front_modes.py` — extracts the real resolver from the front template and runs 6 state harnesses in headless Chrome; skipped gracefully when Chrome is absent |
| Image front geometry: front images render at the container's content width with natural aspect preserved (never cropped), two pictures stack vertically, no horizontal overflow at desktop or phone widths, promoted image-only sentences size identically, **no generated chrome (no hint text)** | `tests/test_layout.py` — headless Chrome on the **real** stylesheet (`FRONT_IMAGE` + promoted fixtures at 1440 and 412 widths) |
| Image cards are silent on the front: the image case (empty `Sentence` + `Picture`) renders no raw audio field (no load-time autoplay); classic-listening arms keep theirs | `tests/test_templates.py` §6g structural contracts |
| In-card feature reference: quiet help block inside More lists `#listening`/`#image` and Z/X/C/F, never R, never defeats More empty-collapse, muted 12px styling | `tests/test_templates.py` §6h structural contracts + `tests/test_readability.py` |
| Clean-environment pass, no forgotten files/deps | CI (`.github/workflows/verify.yml`) runs `./verify` |
| Sample-deck fixtures are derived, complete, and deterministic; release apkg is schema-11 legacy format with byte-equal templates/CSS, content-hash guids, version-encoded mtimes, and byte-identical rebuilds | `tests/test_sample_apkg.py` (fixture contract + independent artifact validation via the real builder CLI) + `build_sample_apkg.py --check` (builder self-check) |
| Every UI element collapses when its field is empty | `tests/test_templates.py` §10 — conditional-enclosure parser over Front/Back, `:has()` shell-guard checks, JS self-removal checks |

## The gate

`./verify` = the repository's complete mandatory **local** quality gate.
Side-effect free: it never touches Anki, never writes releases, never
commits. `finish.sh` step 0 delegates to it, so the gate and the release
pipeline can never disagree.

## Regression rule (inside the dev loop, not a separate phase)

```text
bug → diagnose → fix → add regression test → verify → commit
```

Every escaped bug earns a permanent test: compactor regressions → new
fixture/assertion; template/CSS regressions → a new `test_templates.py`
check, or a scoped back/CSS-only suite while the minimal-front branch skips
that file; layout regressions → new `test_layout.py` probe assertion.

## Dependencies

- `test_compactor.py`: `beautifulsoup4` + `soupsieve` (test-only).
- `test_templates.py`: stdlib only (node optional for JS syntax checks).
- `test_readability.py`: stdlib only.
- `test_front_modes.py`: headless Chrome if present, else skip (pass).
- `test_mature_content.py`: headless Chrome if present, else skip (pass).
- `test_layout.py`: headless Chrome if present, else skip (pass).
- `test_yukei.py`: stdlib only; headless Chrome optional for browser probes.
