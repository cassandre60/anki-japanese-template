# 🎴 Japanese Anki Note Template (Ergonomic & Responsive)

A modern, ultra-compact Japanese sentence-mining note type for Anki. Built for dense, information-efficient review on **Desktop (Arch Linux, Qt6)** and **Mobile (AnkiDroid, small screens)**.

---

## 🎥 Demo

[Screencast_20260903_034628.webm](https://github.com/user-attachments/assets/c3021cdb-7cfd-4cb1-b1a7-ff52a990e305)

---

## ✨ Features

- **🌙 Dual themes** — Tokyo Night dark (default) and Aki Paper light, following Anki's Night Mode.
- **🔢 Minimal by design** — every visible element must justify its screen space. The front is a pure retrieval surface (just the Japanese); the back is a quiet reading interface: target → reading → meaning → context, with secondary info collapsed behind `詳細 ▾` (More). Anki is the SRS — no badges, dashboards, or grading UI.
- **📱 Fluid responsive layout** — `clamp()` sizing with no breakpoint jumps; a compact Yūkei scenic band spans the card top on desktop and phones, with full-width sentence context below. Cards size to their content (no forced viewport fill).
- **🔤 Zero-reflow furigana** — hidden by default, revealed on hover (desktop) / tap (mobile); **`F`** pins full-card furigana on the back. Nothing ever shifts.
- **🔊 Native audio** — `文` / `言葉` buttons delegate to Anki's replay link (never HTML5 audio), with re-tap debounce so audio can't overlap on AnkiDroid. The ring is a playback indicator (a decorative play-pulse), not true progress. **`R`** is Anki's own shortcut (native replay) — the template never adds it. Custom template shortcuts: `Z` (furigana), `X` (translation), `C` (expanded-info), with `F`/`T` as aliases — and the hint bar at the bottom is clickable on desktop **and** phone, so tapping `Z`/`X`/`C` applies the same action as the key.
- **👁️ On-demand secondary info** — `T`/`X` reveals the translation independently (`訳 ▾`); `詳細 ▾` exposes the full Yomitan definition, extra context, kanji and general notes. `C` toggles expanded-info. Quiet by default.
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

**Mature Word Mode** (anti-overlearning, desktop only): old cards stop testing the word and start testing sentence recognition, so at `interval ≥ LONG_INTERVAL_DAYS` (default `365`, one constant in `Card 1 - Front.template.anki`) the front shows only the `Expression`. The interval is resolved at render time via AnkiConnect **content search** (`findCards` by Expression, then Sentence → cloze-body discriminators — reviewer and Browse previewer share the one identical fallback-only path; the live `guiCurrentCard` exact-card read was removed). On Android/mobile this mode is **intentionally disabled** and the ordinary sentence front is shown: the `post` helper UA-guards every AnkiConnect call before any fetch, because refused localhost requests can surface natively as false "Card Content Error: Failed to load" media warnings in the reviewer. The search **never picks candidate 0** blindly; if ambiguity remains, it fails safely to the sentence front. Any failure degrades to the normal sentence front; listening and image cards are never touched; an anti-flash gate keeps the card hidden until the decision is made (500 ms fetch timeout, 400 ms reveal cap). The gate is deterministic and safe — it never depends on a single async path that can be throttled into a blank front.

**Image sentence cards** — the visual analogue of listening cards: the front shows **only the image**, so passing means reading and understanding *all* the Japanese text inside it (a manga panel, a game screen, a book page). The back is unchanged and becomes your check: the transcription in `Sentence (furigana)` / `Sentence` / `Expression`, plus the usual audio buttons. The screenshot does **not** need to be copied into both `Sentence` and `Picture` anymore. Three ways to mine one:

1. **Screenshot in `Sentence`** (e.g. an ASBPlayer export): if `Sentence` contains only an image and no text, the front automatically shows just that image — even when glosses or audio are also filled in.
2. **Screenshot in `Picture`, empty `Sentence`, no glosses:** the front shows the `Picture` image.
3. **Screenshot in `Picture` beside a text `Sentence`:** add the **`#image`** tag — the front shows the image instead of the sentence text.

Rules that keep normal cards safe: a decorative `Picture` next to a text sentence does **not** trigger this mode on its own (that stays a sentence/listening card); `#image` with no usable image (empty field, broken/`null` value) falls back to the sentence front; and if a card has both `#listening` and `#image`, the listening front wins. The image is shown full-width and uncropped, with nothing added around it — tap/click it (or focus it and press <kbd>Enter</kbd>) to enlarge. Image cards never play audio on the front (the audio stays on the back) and never switch to Mature Word Mode. Full decision record: `docs/adr/009-image-sentence-front.md`.

**Listening semantics (Policy B)**: the audio button markup is gated on `Sentence Audio` and inert until a synchronous resolver confirms the listening condition — the classic audio-only field shape OR the `#listening` tag — **with usable audio**. "Usable" means a playable reference (native replay link / `[sound:...]`), never mere field non-emptiness: sentinel values such as `null` or padding whitespace do not count. The tag-listening-view binds to the actual `{{Sentence Audio}}` field (not the hardcoded `play:a:0` which plays the first audio field = Word Audio); Word Audio is the fallback, and the label matches what plays (文 for sentence, 言葉 for word). On the pure-listening shape the tag view's stub replay link is cross-checked against the classic view's real field, so junk audio cannot keep a dead tag button alive. `#listening` + no usable audio falls back to the normal sentence front. The resolver removes every dead/duplicate view so exactly one listening sound button is ever visible. Back-card buttons apply the same content gate (a dead 言葉 button is removed). Every other card (and every failure path, including no-JS) keeps the sentence front.

---

## 📖 Back Card

Typography does the work — no dashboard chrome:

1. **Yūkei scenic band** — the card's `Picture` rendered as a compact CSS-treated photo, or an animated Fuji/cloud-sea fallback when empty; on a wide reviewer pane (card wrapper ≥ 1000px) the band becomes two full-height side rails instead (ADR 008). Photo cards open the full-quality original in the lightbox.
2. **Target + reading** — the headword with hover furigana, the hero element; pitch accent as quiet muted text.
3. **Primary meaning** — **Definition Compactor** (CSS §6b) trims the Yomitan glossary to the first dictionary, max 2 senses, no appendices; **Definition Truncator** (§6c) caps it at 3 lines with a fade + `▼`, click expands and stays open.
4. **Context** — the sentence (with hover furigana) spans the full reading width.
5. **Secondary info** — collapsed behind a quiet `詳細 ▾` (More): additional context, kanji notes, general notes, source, and the **full extended definition** (the compactor never touches it). The translation has its own `訳 ▾` toggle (`T`/`X`). Source and tags stay hidden until `詳細 ▾` / `C` reveals them; tags appear as a fixed bar at the bottom. Content hierarchy communicates the card mode directly without labels.

---

## 📚 Complete functionality reference

This section is the end-user manual: what each element does, which field or tag activates it, and what the card falls back to when an asset is missing. Every statement below matches the current `Card 1 - Front.template.anki`, `Card 1 - Back.template.anki`, and `Card 1 - Style.css`.

### 🃏 Front modes (trigger → front → fallback)

The front is a pure retrieval surface, and the resolver keeps exactly one test surface (one sentence, one audio button, or one image). Two asset rules matter everywhere below:

- **Usable audio** means a playable reference in the field: a native replay link, `[sound:...]`, or Anki's `[anki:play:...]` token. A merely non-empty field is not enough — sentinels such as `null` or padding whitespace never activate a dead button.
- **Usable image** means an `<img>` whose `src` is non-empty and not `null`/`undefined`. Download success is not required: a slow-loading but valid image still wins the image front.

| Front mode | Exact trigger | Front shows | Fallback |
| :--- | :--- | :--- | :--- |
| **Sentence** | `Definition` non-empty, or (`Definition` empty and) `Extended definition` non-empty | The raw `Sentence` (no furigana filter), or `Expression` when `Sentence` is empty | This *is* the universal fallback; no other asset is required |
| **Frequency-legacy sentence** | No `Definition`, no `Extended definition`, `Frequency` non-empty (old cards whose glosses were deleted) | The same `Sentence` / `Expression` display — never an audio button | n/a |
| **Listening** | The `#listening` tag plus usable audio (`Sentence Audio`, or `Word Audio` as fallback), **or** the classic glossless shape: no `Definition`, no `Extended definition`, no `Frequency`, plus usable Sentence Audio / Word Audio | One large circular button: `文` when the sentence clip plays, `言葉` when only Word Audio exists; the tagged view starts the clip after render, while the classic shape relies on Anki's load-time playback | No usable audio → the sentence front. A tag never manufactures audio |
| **Image sentence** | (1) `Sentence` is image-only — an `<img>` with a real `src` and no text (whitespace aside); **or** (2) `#image` plus a usable image (a `Sentence` screenshot wins, otherwise `Picture`); **or** (3) no `Definition` / `Extended definition` / `Frequency`, empty `Sentence`, and a usable `Picture` | Only the image: full content width, natural aspect, uncropped, no added text or chrome; several images stack vertically | No usable image → the sentence front. A decorative `Picture` beside a **text** `Sentence` never triggers this mode on its own |
| **Mature Word Mode** | Desktop only: interval ≥ 365 days, `Expression` non-empty, and neither a listening nor an image front | `Expression` alone (anti-overlearning) | AnkiConnect unavailable/timeout, an ambiguous or too-broad search, an unknown interval, or mobile → the sentence front |
| **Cloze rebuild** | The rendered `Sentence` has no `<b>`/`<strong>` **and** `cloze-prefix`, `cloze-body`, `cloze-suffix` are all non-empty | `prefix + <b>body</b> + suffix`, styled exactly like a Yomitan sentence; if the full trio already sits inside a fuller sentence, only the body is bolded in place | Any incomplete trio, or an image-only `Sentence`, is left untouched |

Resolver priority, highest first: **`#listening` + usable audio → image-only `Sentence` (in any gloss state) → `#image` + usable image → pure empty-`Sentence` + `Picture` → classic listening shape → sentence**. Mature Word Mode is evaluated last, and only when neither listening nor image mode is active. Details that matter in practice:

- A `Sentence` holding only a screenshot is promoted to the image front even when `Definition`, `Extended definition`, or `Frequency` are filled — that shape outranks the definition sentence branch.
- `#listening` without usable audio is not sticky: it falls through, so `#image` (or any image shape) can still resolve the card.
- Normal sentence and word fronts render **no audio at all**, so Anki's load-time audio autoplay cannot fire on them. Listening fronts are the only fronts with an audio control; image fronts are silent (the clip stays one tap away on the back).
- The image front adds nothing around the image — no hint text, badge, or label. Click/tap the image, or focus it and press <kbd>Enter</kbd>/<kbd>Space</kbd>, to open the lightbox. The zoom cursor and the accessible label are the only affordances.
- The front never uses `Sentence (furigana)` or the furigana filter; furigana is a back-card reading aid only.
- Every failure path degrades to the sentence front — never to a blank, dead, or hung card.

### 🏷️ Behavior tags

Tags are **behavioral metadata**, not decoration: the front reads them through hidden probes only. The resolver matches the exact tag segment case-insensitively, so `listening`, `#listening`, and namespaced forms such as `vocab:listening` all count; the same holds for `image` / `vocab:image`. Tags like `notlistening` or `listening-extra` do not match. Tags never render on the front.

| Tag | Effect | Requires | If the requirement is missing |
| :--- | :--- | :--- | :--- |
| `listening` (any equivalent form) | Forces the listening front | Usable audio in `Sentence Audio` (label `文`) or `Word Audio` (label `言葉`) | Sentence front — the tag alone does nothing |
| `image` (any equivalent form) | Forces the image front | A usable image: an image-only `Sentence` screenshot first, otherwise `Picture` | Sentence front |
| `listening` + `image` on the same note | `#listening` wins **when it has usable audio** | Both assets exist | If the listening asset is unusable, the image trigger still applies |

On the back, tags stay hidden until `詳細 ▾` / `C` opens the secondary section, which reveals a fixed bar pinned to the viewport bottom with one pill per tag; closing More hides it, and moving to the next card cleans it up automatically. `C` also toggles that tags bar directly on wordless cards where no More toggle exists.

### 🎴 Back card anatomy

1. **Scenic band / side rails** — `Picture` becomes a blurred, tinted, grained photo band at the card top; with no `Picture`, an inline SVG Fuji-and-cloud-sea fallback is shown (decorative, `aria-hidden`). On a card wrapper ≥ 1000px wide (the wide reviewer pane) the band leaves the flow and becomes two full-height ~6% side rails, each cropping the same photo; content padding grows so text never sits on the rails. Below 1000px the top band is unchanged. The photo area is one focus stop and one lightbox trigger.
2. **Hero header** — a three-column grid: the centered word (`furigana` field when present, otherwise `Expression` with the furigana filter; native ruby with always-visible readings at `0.55em`), `Frequency` on the left, `Pitch Accent` on the right, and the two audio buttons (`言葉` left, `文` right). A word that wraps, or side content that spills, switches the header to `is-long` and moves the side meta into a row under the word.
3. **Frequency** — the numeric value in `Frequency` maps to a 5-star tier: ≤ 500 (5 stars), ≤ 2,500 (4), ≤ 7,000 (3), ≤ 18,000 (2), above that (1), each tinting a small progress bar. Hovering the badge shows the raw value and tier.
4. **Pitch accent** — the `Pitch Accent` field is rendered quietly; when it contains an SVG diagram, its contour is classified from the circle positions into heiban / atamadaka / nakadaka / odaka and colour-coded for legibility.
5. **Primary meaning** — `Definition` when present, otherwise `Extended definition`. The **Definition Compactor** (CSS §6b) keeps the first dictionary, at most two senses, and drops appendices; it matches structure, never dictionary names, so any dictionary set works. The **Definition Truncator** (§6c) caps the result at three lines with a fade and a single `▼`; click/tap, <kbd>Enter</kbd>, or <kbd>Space</kbd> expands it and it stays expanded. A definition that is a pasted image is shown whole (no 3-line cap, no expand affordance), and a truly blank definition is removed.
6. **Context** — the back prefers `Sentence (furigana)` for the transcribed sentence with hover/tap readings, falling back to `Sentence`. If `Sentence` is empty, the `context` field is shown in its place; otherwise `context` lives inside More.
7. **Translation** — its own toggle, not part of More: the `訳 ▾` prompt expands `Translation` on click/tap, <kbd>X</kbd>, or <kbd>T</kbd>. With no `Sentence`, the translation is shown directly.
8. **More (`詳細 ▾` → `閉じる ▴`)** — additional `context` (when `Sentence` exists), `Kanji Notes`, `Notes`, `Source`, and the full `Extended definition` (only when a compact `Definition` also exists). The extended glossary stays inert until first opened, then renders in full under the `詳細辞書` header — the compactor never touches it. If nothing secondary remains, the More toggle and section are removed rather than left as a dead control.
9. **Tags bar** — hidden by default; revealed with More/`C` as a fixed bottom strip of pills, with extra bottom padding on the card so content is never hidden behind it.
10. **Shortcut hints** — three real buttons (`Z 振仮名`, `X 訳`, `C 展開`). A hint whose action has no target on the current card (no revealable reading, no translation, no More/definition/tags) is removed, and the bar disappears when empty. Clicking a hint runs the same code path as the key.
11. **Audio** — both buttons delegate to Anki's native replay link (never HTML5 audio), debounce a re-tap on the playing button, and animate a ring as a playback indicator, not progress. A button whose audio field has no playable reference is removed, and an empty audio row goes with it.
12. **Lightbox** — clicking/tapping the scenic photo (or <kbd>Enter</kbd>/<kbd>Space</kbd> on it) opens the full-quality local image; any click in the overlay or <kbd>Escape</kbd> closes it and focus returns. Multiple pictures open side by side; the back reverses their order so manga panels read right-to-left. Remote, `file:`, `javascript:`, and protocol-relative sources are refused — only Anki media is enlarged.
13. **Clean copy** — copying text inside the back card strips `<rt>` readings from the clipboard payload (plain and HTML flavours) while leaving the fields themselves untouched. Copying outside the card keeps Anki's native behaviour.

### ⌨️ Keyboard shortcuts

| Key | Action | Notes |
| :--- | :--- | :--- |
| <kbd>Z</kbd> | Toggles full-card furigana on the back | Adds `furigana-mode`; hero readings are already always visible |
| <kbd>F</kbd> | Alias for <kbd>Z</kbd> | Not listed in the hint bar |
| <kbd>X</kbd> | Toggles the translation box | The hint is removed when the card has no translation |
| <kbd>T</kbd> | Alias for <kbd>X</kbd> | Not listed in the hint bar |
| <kbd>C</kbd> | Toggles More (`詳細`/`閉じる`) and expands the primary definition; with no More toggle, toggles the tags bar | Never touches the translation |
| <kbd>R</kbd> | Anki's native replay | Owned by Anki; the template never binds or lists it |

Shortcuts are ignored while typing in an input, textarea, or contenteditable element, and when a modifier key or key repeat is involved. The hint buttons at the card bottom fire the exact same `applyShortcut` action as the keys, so a click and a keypress can never diverge.

### ⛏️ Mining recipes

#### Normal Yomitan sentence card

1. Mine the sentence into this note type. The card needs `Definition` (the Yomitan glossary) or `Extended definition` for the sentence front; `Sentence` is the prompt, and `Expression` is used when `Sentence` is empty.
2. Fill the usual companions: `Expression`, `Sentence`, `Sentence (furigana)` (the back's ruby transcription), `Sentence Audio` / `Word Audio`, `Picture` (optional), `Translation`, `Frequency`, `Pitch Accent`, `Source`, `Notes`.
3. Review: the front shows only the Japanese sentence — no audio, no badges. The back checks the reading, the compacted gloss, the audio, and the context. Long definitions truncate at three lines; `詳細 ▾` reveals the untouched full gloss.

#### Listening card

1. Put a real playable clip in `Sentence Audio` (preferred; the button is labelled `文`) or `Word Audio` (fallback; labelled `言葉`). A field containing `null`, spaces, or placeholder text does not count as usable audio.
2. If the note has no `Definition`, no `Extended definition`, and no `Frequency`, the glossless/audio-only shape activates the listening front automatically — a text `Sentence` is fine, the sentence simply is not shown on the front.
3. If the note has glosses or a frequency value (a normal Yomitan mine), add the tag `#listening` (or `listening`, `vocab:listening`). Without the tag it stays a sentence card.
4. The front shows one circular button and starts the clip; the back is unchanged, so you can check the sentence and transcription after answering.

#### Image sentence card

The image front is the visual analogue of listening: the front is only the image, so passing means reading all Japanese inside it. Three supported shapes:

1. **Screenshot in `Sentence` only** (the ASBPlayer export shape) — if `Sentence` holds an image and no text, the image front activates automatically, with no tag, even when glosses, `Frequency`, and audio are filled. Put the transcription in `Sentence (furigana)` so the back can check you.
2. **Text `Sentence` + screenshot in `Picture`** — add the `#image` tag (or `image` / `vocab:image`). The front shows the `Picture` image instead of the sentence text; the back still shows the text sentence and the audio.
3. **Screenshot only in `Picture`, empty `Sentence`** — the image front activates automatically **only when** `Definition`, `Extended definition`, and `Frequency` are all empty. If any of them is filled, add `#image`.

The old workaround of copying the screenshot into **both** `Sentence` and `Picture` is no longer needed. Image fronts are silent — the clip stays on the back — and image cards never switch to Mature Word Mode. If a note carries both `#listening` and `#image`, listening wins when its audio is usable; remove `#listening` to get the image front.

### 🩺 Troubleshooting

| Symptom | Likely cause | What to do |
| :--- | :--- | :--- |
| A tagged listening card shows the sentence | No usable audio: empty field, sentinel text (`null`), or whitespace | Add a real audio clip to `Sentence Audio` or `Word Audio`; the tag requires audio but never creates it |
| A glossless card with audio shows the sentence | The audio field holds no playable reference | Re-mine or replace the clip; `[sound:...]`, Anki's replay token, or a native replay link is required |
| `#image` shows the sentence | The image is empty, has a `null`/`undefined` `src`, or exists only beside a text `Sentence` without enough signal | Put a real image in `Picture` (or the screenshot in `Sentence`); check that the field is actually filled |
| A screenshot in `Picture` is ignored although `Sentence` is empty | The card has `Definition`, `Extended definition`, or `Frequency`, so it is not the pure shape | Add `#image` |
| A decorative `Picture` on a text card does not show | By design: a picture beside a text sentence is not an image card | Add `#image` if the picture is the test |
| Both audio and image are wanted, but only the other appears | `#listening` outranks image when it has usable audio | Keep one tag per note; the other asset remains on the back (audio: `文`, picture: the scenic band/lightbox) |
| Mature cards still show the sentence on the phone | Mature Word Mode is intentionally desktop-only | Nothing to fix; mobile always uses the sentence front |
| Mature cards still show the sentence on desktop | AnkiConnect is not running/reachable (500 ms timeout), the Expression match is ambiguous or too broad (more than 50 cards), the interval is below 365 days, `Expression` is empty, or the card is a listening/image card | Keep AnkiConnect running during review; make Expressions unique enough to disambiguate; otherwise the sentence front is the safe fallback |
| Nothing plays on a normal front | By design: normal cards render no audio on the front | Use the back's audio buttons or Anki's native replay |
| An image front is silent | By design: image cards never play audio on the front | Flip the card and use `文` on the back |
| Clicking a remote image does not enlarge it | The lightbox accepts local Anki media only | Use images stored in the collection's media folder |
| Furigana stays hidden on a sentence | Sentence/definition readings reveal on hover/tap/focus, or with `Z`/`F`; hero readings are always visible | Press `Z` for full-card furigana on the back |
| Tags are not visible | The tags bar exists only while More is open (and only when the note has tags) | Open `詳細 ▾` or press `C` |

### 📚 Where the documentation lives

`README.md` (this file) is the end-user manual. The engineering documents are the authority for intent, structure, and verification:

| File | What it contains |
| :--- | :--- |
| `PRODUCT.md` | What the product is and the design philosophy/invariants every change must respect |
| `MVP.md` | The currently included scope; agents must not widen it unasked |
| `ARCHITECTURE.md` | Component map, front resolver flow, back structure, runtime assumptions |
| `QUALITY.md` | The properties that must remain true (front purity, Policy B, fallback safety, audio rules, layout contracts) |
| `TEST_STRATEGY.md` | How each quality property is mechanically verified (tests, headless checks, CI) |
| `IMPLEMENTATION_PLAN.md` | The task/dependency graph and current status |
| `AGENTS.md` | Operating rules for agents working in this repository |

Architecture decision records live in `docs/adr/`:

| ADR | Decision |
| :--- | :--- |
| `001-mature-word-mode-interval.md` | Mature Word Mode retrieves the interval through a desktop-only AnkiConnect content search; no live reviewer read; failures fall back to the sentence |
| `002-definition-compactor-css.md` | The Definition Compactor is structural CSS (first dictionary, ≤ 2 senses, no appendices), never dictionary-name matching |
| `003-native-audio-delegation.md` | Audio buttons delegate to Anki's native sibling replay link, with debounce and a playback-indicator ring — never HTML5 audio |
| `004-single-command-release.md` | One `finish.sh` chain with pre-sync snapshots, stopping on first failure |
| `005-scenic-band-yukei.md` | The back's Yūkei scenic band: a compact, aria-hidden Fuji/cloud-sea illustration |
| `006-photo-derived-scenic-band.md` | The card's own `Picture` replaces the fixed illustration as the band content; the old thumbnail is retired |
| `007-runner-built-releases.md` | CI builds and publishes the `.apkg` from committed sample content |
| `008-wide-card-side-rails.md` | On wide panes the top band becomes two full-height side rails; phones keep the top band |
| `009-image-sentence-front.md` | The image sentence front: shape triggers plus `#image`, usable-image gate, priority against listening, silent front, lightbox |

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
