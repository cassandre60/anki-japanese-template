# QUALITY.md — properties that must remain true

Answers *what must remain true*. `TEST_STRATEGY.md` answers *how it is
mechanically verified*. Code implements; tests enforce.

## Architecture invariants

- Local `.template.anki` / `.css` files are the single source of truth;
  never instruct edits inside the Anki UI.
- Fields live in the Anki UI only; the repo keeps no static field list.
- Vanilla JS/CSS only, scoped, DOM-reuse safe (idempotent init, no globals
  beyond the documented `window.*` controllers).
- Single `LONG_INTERVAL_DAYS = 365` const; no hard-coded `>= 365` elsewhere.
- CSS section numbers (§6b compactor, §6c truncator, §14 backdrop) are stable
  contracts referenced by tests and docs.

## Front invariants

- Front renders **no** furigana filter/field (`Sentence (furigana)` ban);
  raw `{{edit:Sentence}}` / `{{edit:Expression}}` only.
- Front shows **no UI** beyond the tested Japanese: no tags, badges, flags,
  metadata, labels, or controls (hidden behavioral probes only: cloze trio).
  Normal cards NEVER render or play audio on the front.
- `R` shortcut is **Anki-owned** (native replay); the template never adds
  or modifies an `R` shortcut. Custom template shortcuts are `Z`
  (furigana), `X` (translation), `C` (expanded-info) — never `R`.
- Balanced `{{#field}}` / `{{^field}}` / `{{/field}}` conditionals.
- The sentence front is the **universal fallback**: every pathological /
  mature failure path degrades to it, never to a blank or hung card.
- Pure listening cards: `listening-view` renders only under
  `{{^Definition}}{{^Extended definition}}{{^Frequency}}{{#Sentence Audio}}`.
  Normal study cards never include `{{Sentence Audio}}` on front, guaranteeing
  zero audio autoplay on front.
- **Listening Policy B**: `#listening` activates the listening front **only
  when usable audio exists** (the tag-listening-view must have a real
  `.raw-audio-source` — `{{Sentence Audio}}`, or `{{Word Audio}}` as
  fallback). `#listening` + no usable audio falls back safely to the normal
  sentence front. The resolver removes every dead/duplicate listening view
  so exactly one listening sound button is ever visible.
- **Listening audio source**: the tag-listening-view binds to the actual
  `{{Sentence Audio}}` field (not the hardcoded `play:a:0` which plays the
  first audio field = Word Audio on listening cards). Word Audio is the
  fallback when Sentence Audio is absent. The label matches what plays
  (文 for sentence audio, 言葉 for word audio).
- **Image front (ADR 009)**: activates only when a usable image exists —
  an `<img>` with a non-empty, non-sentinel `src` — via, in priority
  order: (1) the explicit `#listening` tag + usable audio still wins
  over every image trigger; (2) a `Sentence` that is image-only (an
  `<img>` and no text) is promoted in place as the sole front content,
  in any gloss state; (3) `#image` + usable `Picture`; (4) the pure
  shape (no Definition/Extended definition/Frequency, empty `Sentence`,
  usable `Picture`). Image triggers outrank the classic-listening shape
  (the audio remains on the back). A `Picture` beside a text sentence
  never triggers the image front untagged — that shape is the classic
  listening card. `#image` without a usable image falls back to the
  sentence front; the resolver removes every dead/duplicate image and
  listening view so exactly one test surface is ever visible. The front
  never renders `Sentence (furigana)`; the back transcription is the
  check. Front images are readable, never scenic: no blur, crop,
  `object-fit`, or filter (the §17 pipeline stays back-only); tap/click
  (or Enter/Space on the focused image) opens the shared lightbox, any
  click or `Escape` closes it. The image is the whole front: no hint
  text, caption, or other front chrome is drawn — only the zoom cursor
  and an accessible label.
- Image cards stay **silent on the front**: the image case (empty
  `Sentence` + `Picture`) renders no raw `{{Sentence Audio}}` /
  `{{Word Audio}}` field, because Anki's reviewer auto-plays any
  `[sound:...]` in the front HTML at card load before any script can
  remove a view. Audio remains on the back.
- Listening and image cards never enter Mature Word Mode and skip all
  interval retrieval.
- Interval has no `{{Interval}}` marker and no `note:` search clause
  (`{{Type}}` is the scheduling type, not the model): desktop uses
  AnkiConnect only; the mobile path makes **no interval request at all** —
  the AnkiDroid JS API is deliberately never called (it can trigger false
  "Card Content Error: Failed to load" media warnings), and mobile never
  fetches `127.0.0.1:8765`.
- **Mature mode interval retrieval** is desktop-only fallback content
  search (`findCards` by Expression → Sentence/cloze-body discriminators →
  `cardsInfo`). The live reviewer read (`guiCurrentCard`) was REMOVED —
  one identical path for reviewer and Browse previewer. Android/mobile
  intentionally degrades to the sentence front (`post` UA-guards every
  AnkiConnect call before any fetch); if ambiguity remains, retrieval
  fails safely to the sentence front. It never picks candidate 0
  blindly.
- Any retrieval failure degrades to the sentence front. **The front is
  never both modes and never flashes one before the other**: the container
  is hidden by CSS until the async mode decision (sentence / mature word
  mode / listening) is applied, and a **JS-independent CSS keyframe reveals
  it at a bounded 400ms**, so a script error, slow async call or throttled
  timer can never leave a blank front. `reveal()` (called after the decision
  and on every exit path) is the fast path (~25-60ms); the keyframe is the
  guarantee. Scoped to the front (`.card-wrapper:not(.back-card)`), so the
  back card is unaffected. A mature card must never paint the sentence first
  and then swap to the bare word.
- Cloze rebuild fires only when Sentence lacks `<b>`/`<strong>`, the
  full prefix/body/suffix trio is non-empty, **and** the sentence carries
  text (an image-only sentence is never replaced by trio text — it is
  the image front's test surface). A fuller sentence that already
  contains the trio is never replaced by a cloze fragment of itself
  (Yomitan cloze fields hold only a context window); its cloze-body target
  is highlighted in place with `<b>` instead. Rebuild uses `<b>`.
- The template contains **no executable AnkiDroid JS API code** and makes no
  `/jsapi/` request; mobile Mature Word Mode is intentionally disabled and
  degrades to the sentence front.
- `:has()` is intentional architecture for empty-shell collapse; it is not
  removed for theoretical portability.
- Front template size is not a defect; correctness is prioritized over line
  count. The front is not aggressively split/refactored.

## Back invariants

- Back hierarchy is typography-driven: compact scenic band or wide side
  rails → word-display (largest, with Japanese seal) → metadata bar (5-star
  frequency visualizer & pitch accent & audio) → primary meaning → context →
  secondary collapsed behind More. Features discoverable via shortcut hints.
- `Picture` is referenced in the back template inside `.rail-photo-left`
  and `.rail-photo-right` (the single scenic-band lightbox trigger). On
  phone/narrow panes a populated field renders the card-derived scenic photo
  across the top band (right rail hidden); on wide panes (container ≥1000px)
  both rails display blurred 25% and 75% crops of the image so centered
  subjects remain visible on the sides. With two pictures in the field, the
  pair renders in manga reading order (right to left: first picture
  rightmost) everywhere — narrow band halves, wide rails, and the lightbox
  (deduped across rails), which shows both side by side when clicked
  anywhere. The retired `.context-picture` markup is
  absent,
  so sentence context is full-width. The narrow photo pipeline preserves
  source color with `saturate()` and `mix-blend-mode: overlay`; it must never
  use `grayscale()` + `mix-blend-mode: color`.
- **Manga reading order is an invariant:** with two pictures in `Picture`,
  the first picture is always the rightmost — narrow band halves, wide
  rails, and lightbox alike (right-to-left presentation of field order).
  Enforced by exact-rule assertions plus headless order/geometry probes in
  `tests/test_yukei.py`; a left-to-right regression must fail them.
  Single-picture cards are unaffected.
- Wide panes (container ≥1000px) must not spend vertical flow on the scenic
  treatment: the band becomes two full-height 6% side rails (`--scenic-rail-w: 6%`,
  `#scenic-side-clip`), the container's top margin/padding are zeroed and hero
  padding is tightened, content is padded horizontally past the side rails, and
  the single photo trigger remains the one lightbox/focus stop. The photo rails
  preserve the authentic frame colors (modulo blurriness) with no purple tint or
  sky bleed; fallback cards keep the illustrated scene. The dark back card's
  controls use the cool blue/purple accent; the light theme keeps its warm
  accent. Below 1000px the top band, photo pipeline, and full-width lightbox
  target must render exactly as before.
- Secondary information (translation, context, kanji notes, notes, source,
  full extended definition) lives inside `.more-section`, toggleable via
  `More ▾` / `Less ▴`; the toggle and section self-remove when no secondary
  content exists.
- `{{Tags}}` is not shown by default. Only explicit `More ▾` / `C` reveal
  shows the tags as a fixed bar pinned to the viewport bottom. The bar lives
  inside `.card-wrapper` (outside `.card-container`) so `position:fixed` works
  without trapping, and it is automatically cleaned up when Anki advances to
  the next card. No scrolling needed — tags are always visible at the screen
  bottom. Closing hides the bar; the next card starts clean. No default tags bar;
  `R` remains Anki-owned.
- Content hierarchy communicates card mode directly: no retrieval-state
  badges, captions, or dashboard metadata.
- Keyboard shortcuts on the back: `F` toggles full-card furigana
  (`.furigana-mode`), `T` reveals the translation (opening More first),
  `X` toggles translation (alias for `T`), `C` toggles expanded-info;
  shortcuts never fire in inputs/contentEditable. **`R` is Anki-owned**
  (native replay) and never appears in the template's shortcut UI.
- Every `.shortcut-item` hint is a real `<button data-shortcut="…">`:
  clicking it (or its inner `<kbd>`) applies the shortcut. Keys and clicks
  both route through the single `window.applyShortcut` action table, so a
  click can never do something its key does not. The hint bar never binds
  `R`; the hints stay visually quiet at rest and take the accent on
  hover/focus.
- Copying from the back card never carries furigana into the clipboard,
  and hidden sentence readings never paint inside a selection. The
  `{{edit:...}}` fields stay editable (the handler intercepts the `copy`
  event only): one idempotent capture-phase listener strips `rt`/`rtc`
  from the cloned selection inside `.card-wrapper.back-card` — plain
  text via the clone's `innerText` (block newlines preserved) plus
  cleaned HTML — while no-`rt`, outside-card, and reading-only
  selections keep the native copy path. Scoped
  `.sentence-japanese rt::selection` rules keep an unrevealed reading
  transparent under selection; hover/focus-within and
  `.furigana-mode` readings repaint normally. (`user-select:none` on
  `rt` is not a substitute: Chromium ignores it inside the editable
  fields, and `color: transparent` never affects the clipboard.)
- Muted text (`--text-muted`) meets WCAG AA (≥4.5:1) against the card
  surface in both themes. Quiet chrome never re-introduces contrast loss
  through an opacity multiplier; the hint bar and source footer are fully
  opaque. The frequency stars, Z/X/C labels, and small audio label keep a
  12px floor on desktop and mobile.
- The hint bar is **not** hidden on phones: the hints are clickable
  controls, so on touch they are the only shortcut affordance there is.
  Under 600px each hint is a ≥44px touch target in a single row inside the
  card. The bar is fully opaque — the muted token is AA, and touch has no
  hover to reveal a faded bar.
- Every circular audio button has an `aria-label`; replay source is a
  **sibling** `.raw-audio-source` (never inside `<button>`, never
  `display:none`); playback delegates to the native replay link; re-tap is
  debounced; `playCircularAudio` starts with `resetAudioState`; no `new
  Audio()`, no `is-paused` remnants, no `div`-inside-`button`. The ring is
  a **playback indicator** (a decorative play-pulse), not true progress —
  native audio remains the authority (ADR 003).
- Lightbox closes on any click inside the overlay or `Escape` (backdrop-only
  gating made dismissal depend on hitting the exact gaps around the images);
  overlay carries dialog semantics; cloned images preserve `alt`.
- Definition expand is one-way (never re-collapses); `.is-truncated` is set
  only on real overflow; no-JS still shows the full definition.
- No JS font-scaler overrides CSS (`.sentence-japanese` `clamp()` is the
  sizing authority).

## CSS invariants

- Zero-reflow reveal: **a reveal on in-flow sentence ruby changes ONLY
  foreground ink color (`color: transparent` → `color: var(--accent-color)`)**.
  `display:none` is never used. Out-of-flow ruby (the global absolute `rt`
  for definitions/notes) is hidden with `visibility:hidden` + `opacity:0` —
  its box cannot reflow anything by construction. In-flow native ruby
  (`.sentence-japanese`, `.word-display`) keeps `visibility:visible` and
  `opacity:1` at all times (never creating/destroying a composited layer on
  hover), and `.sentence-japanese` reserves `--furigana-headroom` in its
  `line-height` (matching `.word-display` and `.definition-box`) so every
  line reserves full ruby height from first paint. Enforced by
  `tests/test_layout.py` computed-style probe (no `visibility`/`opacity`/
  layout properties may change on reveal; base/ruby rects identical).
  The hero (per-kanji `furigana`
  field) and the sentence both use native ruby (`display:ruby` /
  `ruby-text`, `space-around` distribution, `palt` small-kana metrics,
  `rt { text-align: start }`), so each reading sits over its base
  characters. A reading wider than its kanji expands that base slot
  instead of painting into the neighbouring annotation (the old hero
  absolute centring collided on べん|きょう and じゅう|しょ). The hero
  keeps its larger `0.55em` rt scale; the sentence follows the older
  templates' browser-default `0.5em` look with the card accent colour
  from the global `ruby rt` rule. Both rt properties are mandatory (as
  of v1.8.75, measured): without palt, a reading wider than its kanji
  run (じゅうしょ over 住所) widens the base module and Chromium spreads
  the kanji apart ("住 所"); plain 0.33em avoids that but is barely
  legible. `palt` renders small kana at proportional (~half) advance,
  which keeps 5-kana readings like じゅうしょ inside their base and caps
  the 6-kana/2-kanji class (にゅうりょく) to a ~10px split — the
  accepted residual trade for per-kanji placement at the old-template
  size. Start alignment is mandatory: with inherited `text-align:
  center`, Chromium centres the annotation run over the compound while
  the ruby slots still measure per kanji, so only the painted kana
  reveal the bug.
  Sentence type scale (v1.8.76): desktop bumped ~+11% at 1440+ and ~+6%
  mid-range to `clamp(1.25rem, 1.65vw + 0.6rem, 2.05rem)`, mobile bumped
  to `clamp(1.15rem, 3.9vmin + 0.55rem, 2rem)`; the mobile
  `.word-display` clamp was re-sloped (`7.4vmin + 1rem`, bounded
  `2.3rem-3.3rem`) so the desktop design hierarchy — Expression clearly
  dominating the sentence — holds on phones (~1.9x at 360-500px
  widths; the old 4.5vmin slope left the word at ~1.54x, looking like a
  second sentence). The desktop `.word-display` clamp is untouched.
  Zero-reflow still holds for reveal because the hidden rt keeps its
  layout box and the reveal never changes any property but opacity.

  inline-size` present; the retained context-grid compatibility rules keep
  their media-query fallback.
- Compactor hide rules all scoped to `.primary-definition`; the full
  extended definition (`.extended-full` inside More) stays untouched.
- Word-mode swap rules exist and never touch `.listening-view`; the
  listening-view is inert until `.listening-mode` activates it. The
  image-view (§12b) is likewise inert until `.image-mode`; in that mode
  every `.sentence-display` except the promoted image-only one
  (`.image-source-promoted`) and the front word display are hidden, and
  front images size by `width: 100%` + `height: auto` only (full content
  width at natural aspect — a smaller screenshot is upscaled to the
  container width so its text stays readable).
- `:focus-visible` indicators and `prefers-reduced-motion` present.
- Accent color is reserved for target highlighting and interactive
  states; frequency indicator uses semantic tier colors (--freq-*).

## Empty-field collapse (space discipline)

- Every rendered field is enclosed in an Anki `{{#field}}` conditional —
  except the hidden cloze-probe trio, the hidden behavioral probes
  (`tags-probe`, field-presence markers), and the front word probe
  (`display:none` default, word-mode gate only).
- Unconditionally rendered shells collapse when all conditional children are
  absent: `.audio-row`, `.context-grid`, and `.context-main` via `:has()` guards;
  `.more-section` + `.more-toggle` self-remove via JS cleanup.
- Degenerate content removes itself instead of leaving chrome behind:
  a definition/sentence block is removed only when it has neither text nor
  media (front runs after the cloze fixup, before the reveal); an
  image-only definition renders whole rather than clipped by the 3-line
  prose cap; empty secondary blocks inside More are stripped (media-only
  blocks survive).
- **No control is rendered unless its backing field/content exists**: audio
  buttons are gated on playable audio content (native replay link or
  `[sound:...]`), never on mere field non-emptiness — sentinel values such as
  `null`, `NULL`, padding whitespace, or placeholder text must not leave a
  dead 言葉/文 button; on the pure-listening shape the tag view's stub link
  is cross-checked against the classic view's real field; the More toggle and
  its section
  self-remove when no secondary content exists; shortcut hints for `X`/`C`
  are removed at init when translation/More is absent — except `C`, which
  is kept (and toggles the tags bar directly) when a tags bar with content
  is the card's only remaining target (wordless cards whose secondary
  fields are empty or hold only `<hr>` sentinels). A missing field never
  leaves a dead button or affordance behind.
- Net rule: no padding, border, or margin may survive an empty field.
- Vertical rhythm is measured, not guessed (card 1743543442709 audit,
  enforced by the gap probes in `tests/test_layout.py`): line-heights
  are **not** trimmed for density — sentence interline clearance
  measured 8px and wrapped-hero ~4px, so they are already minimal.
  Instead, last-line half-leading is pulled back with negative margins
  (hero `-0.30em`, guarded off for stacked/wordless heroes whose side
  row is real content; definition `-0.22em`, media-only exempt),
  separator/context/toggle/hint shelves are 2–6px joins, the container
  bottom edge is tighter than the top, and the ruby-free front carries
  4px vertical padding. First-line furigana clearance inside the
  definition box and the wide-pane hero top (§17b, flush by design)
  are already minimal and must not be trimmed further.

## Tooling / process invariants

- Python tooling stays stdlib-only; backups use microsecond timestamps;
  snapshots happen **before** any overwrite; empty live state aborts sync.
- `finish.sh` no-op runs never publish a release.
- Every user prompt is archived to `chat_history/opencode_prompts.txt`
  before/with the commit that follows it.
