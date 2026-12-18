# ADR 009 — Image sentence front triggered by shape and `#image` tag

## Context

The maintainer mines screenshot sentences from video (ASBPlayer exports):
the `Sentence` field holds only an `<img>` (the frame carrying the Japanese
text), `Sentence (furigana)` holds the transcription used on the back,
`Sentence Audio` holds the clip, and `Picture` duplicates the same frame.
On the old template the maintainer copied the screenshot into both
`Sentence` and `Picture` trying to make an image front work — duplication
as a workaround, with no template support. Example: card 1797614608632
("私 前原圭一は命を狙われています"), whose fields are `Definition` /
`Extended definition` / `Frequency` all empty, `Sentence` =
`<img src="asbp__…jpeg">`, `Picture` = the same `<img>`,
`Sentence Audio` present. Today that shape resolves as a classic
**listening** card: the image is removed and only the audio button shows.

A deck audit (2026-12-18, AnkiConnect classification of the
Definition/Frequency-empty candidates plus all `asbplayer`-tagged notes,
2,726 notes) sized the shapes precisely:

- Pure shape (no Definition/Extended/Frequency) + image-only `Sentence` +
  audio + same-src `Picture`: **1 card** (the example above).
- Pure shape + text `Sentence` + audio + `Picture`: **102 cards** — the
  genuine classic-listening cards whose `Picture` is a decorative frame.
  Any "`Picture` present + no glosses → image" rule would hijack all 102.
- Pure shape + empty `Sentence`: 154 cards, **none** with a `Picture`.
- Image-only `Sentence` outside the pure shape: 2 cards (Extended
  definition present), which today show the raw screenshot inside the
  sentence display at uncontrolled size — and a mature interval would
  swap them to the bare word.

Constraints: no new note-type field (PRODUCT.md non-goal); the front
sentence is the universal fallback; the back already reveals the
transcription, which is the check after an image review — the same role
the revealed sentence plays after a listening review.

## Options considered

1. **`Picture`-presence shape trigger** (pure + usable `Picture` → image)
   — rejected: hijacks the 102 classic-listening cards above.
2. **Image-only `Sentence` only** — rejected as the *sole* trigger: it
   works today, but it is the old duplication workaround made permanent.
   Future mining may put the text-bearing image only in `Picture` (with a
   text `Sentence`), or only in `Picture` with an empty `Sentence`.
3. **Tag only** (`#image` required) — rejected as the sole trigger: the
   ASBPlayer export shape would need manual tagging on every card, while
   the shape itself is unambiguous.
4. **Shape triggers + `#image` tag, priority-ordered against listening**
   (chosen) — mirrors Listening Policy B exactly: explicit tags first,
   then shapes, usable-asset gate, sentence fallback, dead views removed.

## Decision

- **Triggers, in resolver priority order** (after the explicit
  `#listening` tag + usable audio, which always wins):
  1. `Sentence` is image-only (an `<img>` with a real `src`, no text) —
     promoted in place in any gloss state; the cloze rebuild never fires
     over it.
  2. `#image` tag + usable image in `Picture` (image-only `Sentence`
     already handled by 1, so `Sentence` screenshots win over `Picture`).
  3. Pure shape (no Definition/Extended definition/Frequency) + empty
     `Sentence` + usable `Picture` (markup-encoded classic-image-view).
  4. Only then the classic-listening shape. Audio stays on the back for
     every image card.
- **Usable image** = an `<img>` element whose `src` is non-empty and not a
  sentinel (`null`/`NULL`/whitespace). Load success is never gated on
  (the image may still be loading when the synchronous resolver runs).
  No usable image → the ordinary sentence front (the universal fallback).
- **Exactly one test surface**: all non-activated listening/image views
  are removed; in image mode the sentence displays (except the promoted
  one) are removed and the word probe hides via CSS.
- **Mature Word Mode**: image fronts skip it and skip interval retrieval,
  exactly like listening fronts; mobile keeps the image front (the
  resolver is synchronous — no AnkiConnect, no AnkiDroid JS API).
- **Presentation (§12b)**: readable, uncropped — `width: 100%`,
  `height: auto` (full content width at natural aspect, upscaled when
  the screenshot is smaller than the container), stacked when two
  pictures; never the §17 scenic blur/
  crop pipeline. Tap/click (or Enter/Space on the focused image) opens
  the shared lightbox (`.lightbox-overlay`, any-click/`Escape` close,
  focus returned, leftover overlays cleaned on DOM re-use). The only
  front gains **no text chrome at all** (an invented hint line was
  rejected by the maintainer: the image is the whole front — the
  affordance is the zoom cursor plus an accessible label only).
- **No audio on the front for image cards.** Anki's reviewer auto-plays
  any raw `[sound:...]` field in the front HTML at card load, before JS
  can remove a view. The image case (empty `Sentence` + `Picture`)
  therefore renders no audio field; the two classic-listening arms
  (text `Sentence`, and empty `Sentence` without `Picture`) keep the raw
  field and their existing behavior byte-for-byte.
- **No new field, back unchanged.** `Sentence (furigana)` stays
  back-only; the back transcription is the post-flip check.

## Consequences

- Card 1797614608632 flips from a listening front to an image front; its
  audio remains one tap away on the back (文 button). The 102 pure
  text+audio+`Picture` cards keep their listening front byte-for-byte;
  untagged normal cards are unaffected.
- Future mining has three supported shapes (documented in `README.md`):
  screenshot in `Sentence` (auto), screenshot in `Picture` with empty
  `Sentence` and no glosses (auto), or screenshot in `Picture` beside a
  text `Sentence` (add `#image`). Copying the screenshot into both
  `Sentence` and `Picture` is no longer required for the trigger.
- The cloze fixup gains a textless-image guard — previously an
  image-only sentence carrying a complete cloze trio would have been
  destroyed by the rebuild (latent bug, now pinned by a fail-to-pass
  case).
- `tests/test_front_modes.py` grows image resolver cases (promotion, tag,
  pure shape, priority vs both listening paths, junk-image fallback,
  lightbox open/close); `tests/test_layout.py` pins front-image geometry
  at desktop and phone widths; `test_templates.py` §6g pins the markup,
  resolver wiring, and §12b CSS contract.
