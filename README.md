# 🎴 Japanese Anki Note Template (Ergonomic & Responsive)

A modern, ultra-compact Japanese sentence-mining note type for Anki. Built for dense, information-efficient review on **Desktop (Arch Linux, Qt6)** and **Mobile (AnkiDroid, small screens)**.

---

## 🎥 Demo

[Screencast_20260903_034628.webm](https://github.com/user-attachments/assets/c3021cdb-7cfd-4cb1-b1a7-ff52a990e305)

---

## ✨ Features

- **🌙 Dual themes** — Tokyo Night dark (default) and Aki Paper light, following Anki's Night Mode.
- **🔢 Minimal by design** — every visible element must justify its screen space. The front is a pure retrieval surface (just the Japanese); the back is a quiet reading interface: target → reading → meaning → context, with secondary info collapsed behind `More ▾`. Anki is the SRS — no badges, dashboards, or grading UI.
- **📱 Fluid responsive layout** — `clamp()` sizing with no breakpoint jumps; a compact Yūkei scenic band spans the card top on desktop and phones, with full-width sentence context below. Cards size to their content (no forced viewport fill).
- **🔤 Zero-reflow furigana** — hidden by default, revealed on hover (desktop) / tap (mobile); **`F`** pins full-card furigana on the back. Nothing ever shifts.
- **🔊 Native audio** — `文` / `言葉` buttons delegate to Anki's replay link (never HTML5 audio), with re-tap debounce so audio can't overlap on AnkiDroid. The ring is a playback indicator (a decorative play-pulse), not true progress. **`R`** is Anki's own shortcut (native replay) — the template never adds it. Custom template shortcuts: `Z` (furigana), `X` (translation), `C` (expanded-info) — and the hint bar at the bottom is clickable on desktop **and** phone, so tapping `Z`/`X`/`C` applies the same action as the key.
- **👁️ On-demand secondary info** — `T`/`X` reveals the translation; `More ▾` exposes the full Yomitan definition, extra context, kanji and general notes. `C` toggles expanded-info. Quiet by default.
- **🖼️ Lightbox** — tap the scenic photo (or press <kbd>Enter</kbd>) for the full-quality original; closes on any tap or <kbd>Escape</kbd>.
- **🏷️ Behavioral tags** — tags drive card behavior (`#listening` forces the listening front, `#image` forces the image front) and are never rendered as decoration.

---

## 🃏 Front Card Modes

The front contains ONLY the thing being tested — the sentence itself is the retrieval prompt.

| Situation | Front shows |
| :--- | :--- |
| Definition present | Sentence (or Expression if no Sentence) |
| No definitions, but `Frequency` set (legacy cards) | Usual sentence — never the audio button |
| No definitions, no Frequency, `Sentence Audio` set | Listening-mode audio button |
| Card tagged `#listening` | Listening-mode audio button — **only when usable audio exists** (Sentence Audio, or Word Audio fallback); without audio, falls back to the sentence front |
| `Sentence` holds only an image (screenshot sentence, no text) | **Image only** — read all the Japanese text in it to pass; the back reveals the transcription |
| Card tagged `#image` | Image only, when a usable image exists (`Sentence` screenshot, else `Picture`); without one, falls back to the sentence front. Beats listening shapes, loses to the `#listening` tag |
| No glosses, empty `Sentence`, `Picture` set | Image only (the mined-screenshot shape) |
| Nothing available | Sentence / Expression fallback |
| Sentence has no bold term + cloze trio complete | Rebuilt `prefix + `<b>`body`</b>` + suffix`, styled identically to a Yomitan sentence |
| Review interval ≥ 365 days (desktop only) | Word only (Mature Word Mode, see below); Android keeps the sentence front |

**Cloze fallback** (jidoushio mobile exports): when `Sentence` lacks its `<b>` target word, JS rebuilds it from `cloze-prefix` / `cloze-body` / `cloze-suffix` — but only if all three are non-empty, otherwise the sentence is kept as-is.

**Mature Word Mode** (anti-overlearning, desktop only): old cards stop testing the word and start testing sentence recognition, so at `interval ≥ LONG_INTERVAL_DAYS` (default `365`, one constant in `Card 1 - Front.template.anki`) the front shows only the `Expression`. The interval is resolved at render time via AnkiConnect **content search** (`findCards` by Expression, then Sentence → cloze-body discriminators — reviewer and Browse previewer share the one identical fallback-only path; the live `guiCurrentCard` exact-card read was removed). On Android/mobile this mode is **intentionally disabled** and the ordinary sentence front is shown: the `post` helper UA-guards every AnkiConnect call before any fetch, because refused localhost requests can surface natively as false "Card Content Error: Failed to load" media warnings in the reviewer. The search **never picks candidate 0** blindly; if ambiguity remains, it fails safely to the sentence front. Any failure degrades to the normal sentence front; listening and image cards are never touched; an anti-flash gate keeps the card hidden until the decision is made (500 ms fetch timeout, 1200 ms reveal cap). The gate is deterministic and safe — it never depends on a single async path that can be throttled into a blank front.

**Image sentence cards** — the visual analogue of listening cards: the front shows **only the image**, so passing means reading and understanding *all* the Japanese text inside it (a manga panel, a game screen, a book page). The back is unchanged and becomes your check: the transcription in `Sentence (furigana)` / `Sentence` / `Expression`, plus the usual audio buttons. The screenshot does **not** need to be copied into both `Sentence` and `Picture` anymore. Three ways to mine one:

1. **Screenshot in `Sentence`** (e.g. an ASBPlayer export): if `Sentence` contains only an image and no text, the front automatically shows just that image — even when glosses or audio are also filled in.
2. **Screenshot in `Picture`, empty `Sentence`, no glosses:** the front shows the `Picture` image.
3. **Screenshot in `Picture` beside a text `Sentence`:** add the **`#image`** tag — the front shows the image instead of the sentence text.

Rules that keep normal cards safe: a decorative `Picture` next to a text sentence does **not** trigger this mode on its own (that stays a sentence/listening card); `#image` with no usable image (empty field, broken/`null` value) falls back to the sentence front; and if a card has both `#listening` and `#image`, the listening front wins. The image is shown full-width and uncropped — tap/click it (or focus it and press <kbd>Enter</kbd>) to enlarge; the quiet hint under the image says so. Image cards never switch to Mature Word Mode. Full decision record: `docs/adr/009-image-sentence-front.md`.

**Listening semantics (Policy B)**: the audio button markup is gated on `Sentence Audio` and inert until a synchronous resolver confirms the listening condition — the classic audio-only field shape OR the `#listening` tag — **with usable audio**. "Usable" means a playable reference (native replay link / `[sound:...]`), never mere field non-emptiness: sentinel values such as `null` or padding whitespace do not count. The tag-listening-view binds to the actual `{{Sentence Audio}}` field (not the hardcoded `play:a:0` which plays the first audio field = Word Audio); Word Audio is the fallback, and the label matches what plays (文 for sentence, 言葉 for word). On the pure-listening shape the tag view's stub replay link is cross-checked against the classic view's real field, so junk audio cannot keep a dead tag button alive. `#listening` + no usable audio falls back to the normal sentence front. The resolver removes every dead/duplicate view so exactly one listening sound button is ever visible. Back-card buttons apply the same content gate (a dead 言葉 button is removed). Every other card (and every failure path, including no-JS) keeps the sentence front.

---

## 📖 Back Card

Typography does the work — no dashboard chrome:

1. **Yūkei scenic band** — the card's `Picture` rendered as a compact CSS-treated photo, or an animated Fuji/cloud-sea fallback when empty. Photo cards open the full-quality original in the lightbox.
2. **Target + reading** — the headword with hover furigana, the hero element; pitch accent as quiet muted text.
3. **Primary meaning** — **Definition Compactor** (CSS §6b) trims the Yomitan glossary to the first dictionary, max 2 senses, no appendices; **Definition Truncator** (§6c) caps it at 3 lines with a fade + `▼`, click expands and stays open.
4. **Context** — the sentence (with hover furigana) spans the full reading width.
5. **Secondary info** — collapsed behind a quiet `More ▾`: translation (`T`), additional context, kanji notes, general notes, source, and the **full extended definition** (the compactor never touches it). Source stays hidden until `More ▾` / `C` reveals it. Content hierarchy communicates the card mode directly without labels.

---

## 🗂️ Fields

Fields are managed **exclusively inside the Anki UI** — the repo keeps no static list. For the live names + descriptions, run:

```bash
python3 fetch_anki_fields.py   # dumps gitignored .anki_fields.json
```

Current set (20): `Expression`, `Definition`, `Kanji Notes`, `Source`, `Sentence`, `Sentence (furigana)`, `Sentence Audio`, `Translation`, `Picture`, `context`, `Notes`, `Word Audio`, `Pitch Accent`, `furigana`, `reading`, `cloze-prefix`, `cloze-body`, `cloze-suffix`, `Frequency`, `Extended definition`. Yomitan-mining compatible.

---

## 🚀 Installation

**Option 1 — Quick install (recommended):** download `anki-japanese-template.apkg` from [Releases](https://github.com/cassandre60/anki-japanese-template/releases), import via **File → Import**, then delete the sample cards (the note type is retained).

**Option 2 — Sync from source** (needs Anki + [Anki-Connect](https://ankiweb.net/shared/info/2055492159), Python 3 stdlib only):
```bash
git clone https://github.com/cassandre60/anki-japanese-template.git
cd anki-japanese-template
python3 sync_to_anki.py    # snapshots live state to backups/, then pushes Front/Back/CSS
```

**Option 3 — Manual:** paste `Card 1 - Front.template.anki`, `Card 1 - Back.template.anki`, and `Card 1 - Style.css` into the card template editor (**Tools → Manage Note Types → Cards**).

**One-time: hide Anki's own flag/mark chrome on the front.** Anki draws its
`#_flag` / `#_mark` glyphs *before* a card's stylesheet is applied, so a
flagged card briefly flashes its red flag before the template CSS (which
hides it on the front) lands. The race can only be closed from reviewer
scope, which lives in the collection, not the note type. Run this once in
**Tools → Debug Console** (`Ctrl+Shift+;`), then restart Anki:

```python
mw.col.set_config("reviewExtra", "<style>:not(:has(.back-card)) #_flag,:not(:has(.back-card)) #_mark{display:none!important}</style>")
```

Reviewer and Browse previewer both include `reviewExtra`, so the flash is
gone everywhere; the back card keeps its flag/mark as before.

---

## 🛠️ Project Structure

```
├── Card 1 - Front.template.anki   # Front HTML: modes, cloze fallback, Mature Word Mode
├── Card 1 - Back.template.anki    # Back HTML: header, definition, sentence, side column
├── Card 1 - Style.css             # Themes, layout, scenic band (§17), compactor, truncator
├── fetch_anki_fields.py           # Read-only dump of live Anki fields (see above)
├── sync_to_anki.py                # Push templates/CSS to Anki (pre-sync backup)
├── build_sample_apkg.py           # Build the release .apkg from repo files (CI uses it too)
├── verify                         # Local quality gate (tests only, no side effects)
├── finish.sh                      # One command: verify + stamp + sync + commit + push (CI publishes)
├── PRODUCT.md / MVP.md            # Product intent / current scope
├── ARCHITECTURE.md + docs/adr/    # Technical structure / lasting decisions
├── QUALITY.md / TEST_STRATEGY.md  # Invariants / how they are verified
├── IMPLEMENTATION_PLAN.md         # Task graph + status
├── tests/                         # Compactor, templates, front modes, mature search, layout, Yūkei (run by ./verify)
├── chat_history/                  # Archived agent prompts
├── dist/                          # Exported .apkg (gitignored, GitHub Release asset)
├── backups/                       # Pre-sync Anki snapshots (gitignored)
├── AGENTS.md                      # Agent operating rules
└── README.md                      # This file
```

---

## 🔄 Development Workflow

Edit the local `.template.anki` / `.css` files (never inside Anki's UI), then run one command:

```bash
./finish.sh "scope: what changed"
# --local: sync + export + commit only · --minor: bump v1.x.0 · --prompt "text": archive prompt
```

This runs tests, syncs to Anki, exports the apkg, commits, pushes, and publishes a tagged release. `tests/` covers the compactor selectors, template invariants (furigana ban on front, audio/lightbox semantics, balanced conditionals, listening Policy B, R-is-Anki-owned, playback indicator terminology, finish.sh ordering), front-mode resolver behavior, mature content-search fallback (duplicate cards / ambiguity), Yūkei photo/fallback consolidation, and headless layout checks.

---

Built with Opencode and Gemini CLI. MIT License.

---

## Support

Building small, useful software — if this project saves you time, consider [buying me a coffee](https://buymeacoffee.com/cassandre60) to help keep it maintained.

<a href="https://buymeacoffee.com/cassandre60"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" width="150" alt="Buy Me A Coffee"></a>
