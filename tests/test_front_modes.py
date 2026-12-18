#!/usr/bin/env python3
"""Front-mode resolver behavioral tests (listening + image semantics).

Extracts the LISTENING+IMAGE RESOLVER block verbatim from the real
`Card 1 - Front.template.anki` and runs it in headless Chrome against
front-state harnesses, asserting the resolved mode:

  Listening (Policy B):
  1. classic audio-only (no Definition/Extended/Frequency + audio)
     -> listening front: sentence removed, listening-view visible
  2. classic audio-only with a junk audio value (`null`, whitespace)
     -> sentence front (no dead listening button)
  3. #listening tag + glosses -> listening front (deliberate exercise)
  4. sentence audio + glosses, no tag -> sentence front (regular card)
  5. no audio at all -> sentence front
  6. Frequency legacy probe -> sentence front (never the audio button)
  7. tag but no Sentence Audio -> sentence front (markup is gated on
     Sentence Audio existing)
  8. #listening + pure-listening shape with junk Sentence Audio ->
     sentence front (the stub tag link is cross-checked against the
     classic view's real field)

  Image sentence front (ADR 009), priority order after the #listening tag:
  9.  image-only Sentence + audio + same-src Picture (card 1797614608632
      replica) -> image front, sentence promoted in place, listening
      views removed (audio stays on the back)
  10. image-only Sentence with glosses -> image front (promoted)
  11. #image tag + usable Picture + text Sentence -> image front via
      Picture, sentence removed (namespace form `vocab:image` counts)
  12. #image tag + two Pictures -> image front, both shown stacked
  13. #image tag + junk/empty-src Picture -> sentence front (fallback)
  14. #image tag + no Picture + image-only Sentence -> promoted image
  15. pure empty Sentence + Picture + audio -> image front wins over
      the classic-listening shape
  16. pure text Sentence + audio + decorative Picture -> listening
      front preserved (102-card regression guard from the ADR audit)
  17. #listening tag + audio + image-only Sentence -> listening wins
  18. #image tag + image-only Sentence with empty src -> sentence front

  Every image case also exercises the front lightbox: the active image
  must be a focusable button (role/tabindex/aria-label), click opens the
  shared lightbox with all source images, any overlay click closes it,
  and Escape closes a reopened one.

Run directly:  python3 tests/test_front_modes.py
Wired into ./verify alongside the other suites. Skipped gracefully
without Chrome.

Dependencies: headless Chrome only (same as test_layout.py).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FRONT = os.path.join(ROOT, "Card 1 - Front.template.anki")
CHROME = shutil.which("google-chrome-stable") or shutil.which("chromium")

PASS = 0
FAIL = 0


def check(name, cond, detail=""):
    global PASS, FAIL
    tag = "PASS" if cond else "FAIL"
    print(f"[{tag}] {name}" + (f" ({detail})" if detail and not cond else ""))
    if cond:
        PASS += 1
    else:
        FAIL += 1


def load_resolver():
    """Extract the resolver block verbatim from the real front template.

    The block runs from the LISTENING(+IMAGE) RESOLVER header comment to
    just before the static early-exit comment that follows it in the
    main execution flow -- an anchor that exists both before and after
    the image-mode change, so pre-fix runs fail on behavior, not on
    extraction."""
    with open(FRONT, encoding="utf-8") as f:
        front = f.read()
    m = re.search(
        r"/\* --- LISTENING \+ IMAGE RESOLVER.*?(?=/\* Static early-exit)",
        front, re.S)
    if not m:
        m = re.search(
            r"/\* --- LISTENING RESOLVER.*?(?=/\* Static early-exit)",
            front, re.S)
    if not m:
        raise RuntimeError("listening+image resolver block not found in front template")
    return m.group(0)


# Fixture contents mirroring real field renders.
TEXT_SENT = "世の中って<b>不公平</b>よね"
IMG_SENT = '<img src="asbp__shot.jpeg" alt="字幕画像">'
IMG_EMPTY_SRC = '<img src="">'
EXPR_TEXT = "私 前原圭一は命を狙われています"
PIC1 = '<img src="frame.jpg" alt="場面">'
PIC_TWO = '<img src="panel1.jpg" alt="1"><img src="panel2.jpg" alt="2">'
PIC_JUNK = "null"
PIC_EMPTY_SRC = '<img src="">'
STUB_LINK = '<a class="replay-button soundLink" href="playsound:a:0"></a>'

# (name, classic_audio_present, tags_text, tag_audio_source,
#  classic_audio_source, sentence_html, tag_picture_html,
#  classic_picture_html)
# tag_audio_source / *_picture_html: content the corresponding view
#   carries, or None when the view is not rendered at all (its Anki
#   conditional branch did not fire). Junk values (`null`, whitespace,
#   empty src) represent Yomitan/Jidoujisho sentinels.
# classic_picture_html is only rendered by the pure + empty-Sentence
#   branch, exactly like the real markup gate.
CASES = [
    # --- listening (pre-existing semantics, must be preserved) ---
    ("classic audio-only (listening-view present)", True, "", None, "[sound:test.mp3]", TEXT_SENT, None, None),
    ("classic audio-only with 'null' sentinel (no playable audio)", True, "", None, "null", TEXT_SENT, None, None),
    ("classic audio-only with whitespace audio field", True, "", None, "\u3000\u3000", TEXT_SENT, None, None),
    ("classic audio-only with replay link", True, "", None,
     '<a class="replay-button soundLink" href="#"></a>', TEXT_SENT, None, None),
    # Anki renders a real [sound:...] field as the placeholder token
    # [anki:play:a:N] (its clickable control is built afterwards), so the
    # gating helpers must treat that token as playable audio.
    ("classic audio-only with Anki [anki:play] placeholder", True, "", None, "[anki:play:a:0]", TEXT_SENT, None, None),
    ("normal card (glosses, no listening-view)", False, "", None, "[sound:test.mp3]", TEXT_SENT, None, None),
    ("word card (no audio on front)", False, "", None, "[sound:test.mp3]", TEXT_SENT, None, None),
    ("#listening tag with Sentence Audio", False, "listening", "[sound:sentence.mp3]", "[sound:test.mp3]", TEXT_SENT, None, None),
    ("#listening tag with Word Audio only", False, "listening", "[sound:word.mp3]", "[sound:test.mp3]", TEXT_SENT, None, None),
    ("#listening tag with Anki [anki:play] placeholder audio", False, "listening", "[anki:play:a:1]", "[anki:play:a:0]", TEXT_SENT, None, None),
    ("#listening tag WITHOUT audio (Policy B fallback)", False, "listening", "", "[sound:test.mp3]", TEXT_SENT, None, None),
    ("non-listening tag (vocab tag with glosses)", False, "vocab n3", "[sound:x.mp3]", "[sound:test.mp3]", TEXT_SENT, None, None),
    # Exactly-one-button invariant: a pure #listening audio card renders BOTH
    # a tag-listening-view and a classic-listening-view in the markup. The
    # resolver must keep only the active one (tag-listening-view wins) and
    # remove the dead/duplicate classic view.
    ("#listening + audio card (both views in markup)", True, "listening", "[sound:sentence.mp3]", "[sound:test.mp3]", TEXT_SENT, None, None),
    # The real tag view carries a stub replay link, so the classic view's
    # real field is the truth source whenever both are present. Junk in
    # that field must not keep a dead tag button alive.
    ("#listening + pure-listening shape with junk Sentence Audio", True, "listening",
     STUB_LINK, "null", TEXT_SENT, None, None),
    # --- image front (ADR 009) ---
    # Card 1797614608632 replica: pure shape, image-only Sentence, audio
    # present, Picture duplicates the screenshot, tag is just asbplayer.
    # The tag-listening stub and tag-image view both render in the real
    # markup (tags + audio + Picture all present); the resolver must
    # promote the sentence image and remove every other view.
    ("image-only Sentence + audio + same-src Picture (card 1797614608632)",
     True, "asbplayer", STUB_LINK, "[sound:asbp__clip.webm]", IMG_SENT, IMG_SENT, None),
    ("image-only Sentence with glosses (no audio views)",
     False, "", None, "[sound:test.mp3]", IMG_SENT, None, None),
    ("#image tag (vocab:image) + Picture + text Sentence",
     False, "vocab:image", None, "[sound:test.mp3]", TEXT_SENT, PIC1, None),
    ("#image tag + two Pictures + text Sentence",
     False, "image", None, "[sound:test.mp3]", TEXT_SENT, PIC_TWO, None),
    ("#image tag + junk Picture ('null') + text Sentence",
     False, "image", None, "[sound:test.mp3]", TEXT_SENT, PIC_JUNK, None),
    ("#image tag + empty-src Picture + text Sentence",
     False, "image", None, "[sound:test.mp3]", TEXT_SENT, PIC_EMPTY_SRC, None),
    ("#image tag + no Picture + image-only Sentence",
     False, "image", None, "[sound:test.mp3]", IMG_SENT, None, None),
    # Pure mined-screenshot shape: bulletproof display carries the
    # Expression fallback text; the classic image view must win over
    # the classic-listening view (audio present).
    ("pure empty Sentence + Picture + audio (classic image wins)",
     True, "", None, "[sound:ep.webm]", EXPR_TEXT, None, PIC1),
    # ADR audit regression guard: 102 pure text+audio+Picture cards are
    # genuine listening cards; a decorative Picture must not flip them.
    ("pure text Sentence + audio + decorative Picture (stays listening)",
     True, "asbplayer", STUB_LINK, "[sound:ep.webm]", TEXT_SENT, PIC1, None),
    ("#listening tag + audio + image-only Sentence (listening wins)",
     False, "listening", "[sound:s.mp3]", "[sound:t.mp3]", IMG_SENT, PIC1, None),
    ("#image tag + image-only Sentence with empty src",
     False, "image", None, "[sound:test.mp3]", IMG_EMPTY_SRC, None, None),
    ("normal card, decorative Picture, no tags (sentence front)",
     False, "", None, "[sound:test.mp3]", TEXT_SENT, None, None),
]


def text_of(html):
    t = re.sub(r"<[^>]+>", " ", html or "")
    return re.sub(r"\s+", " ", t.replace("&nbsp;", " ")).strip()


def img_srcs(html):
    return re.findall(r'<img[^>]+src="([^"]*)"', html or "", re.I)


def usable_image(html):
    for src in img_srcs(html):
        s = src.strip()
        if s and s.lower() not in ("null", "undefined"):
            return True
    return False


def build_html(resolver, classic_audio_present, tags_text="", tag_audio_source=None,
               classic_audio_source="[sound:test.mp3]", sentence_html=TEXT_SENT,
               tag_picture_html=None, classic_picture_html=None):
    sent_html = f'<div class="sentence-display">{sentence_html}</div>'
    tags_html = ""
    if tags_text:
        tag_view_html = ""
        if tag_audio_source is not None:
            tag_view_html = (
                '<div class="listening-view tag-listening-view" style="display: none;">'
                '<div class="audio-btn-wrapper">'
                '<button type="button" class="circular-audio-btn large-audio-btn">文</button>'
                f'<span class="raw-audio-source" aria-hidden="true">{tag_audio_source}</span>'
                '</div></div>'
            )
        tag_image_html = ""
        if tag_picture_html is not None:
            tag_image_html = (
                '<div class="image-view tag-image-view" style="display: none;">'
                f'{tag_picture_html}</div>'
            )
        tags_html = (
            f'<div class="tags-probe" hidden>{tags_text}</div>'
            + tag_view_html + tag_image_html
        )
    classic_audio = (
        '<div class="listening-view classic-listening-view">'
        '<div class="audio-btn-wrapper">'
        '<button type="button" class="circular-audio-btn large-audio-btn">文</button>'
        f'<span class="raw-audio-source" aria-hidden="true">{classic_audio_source}</span>'
        '</div>'
        '</div>'
    ) if classic_audio_present else ""
    classic_image = ""
    if classic_picture_html is not None:
        classic_image = (
            '<div class="image-view classic-image-view" style="display: none;">'
            f'{classic_picture_html}</div>'
        )
    return f"""<!doctype html><html><head><meta charset="utf-8">
<style>.front-word-display{{display:none}}</style></head><body>
<div class="card"><div class="card-wrapper"><div class="card-container">
<div class="front-word-display">不公平</div>
{tags_html}{sent_html}{classic_audio}{classic_image}
</div></div></div>
<script>
var report = {{}};
try {{
  var container = document.querySelector('.card-container');
  var wrapper = document.querySelector('.card-wrapper');
{resolver}
report.listening = (typeof isListening !== 'undefined') ? isListening : null;
report.image = (typeof isImage !== 'undefined') ? isImage : null;
report.cls = wrapper.className;
report.sentences = container.querySelectorAll('.sentence-display').length;
report.promoted = container.querySelectorAll('.sentence-display.image-source-promoted').length;
var lv = container.querySelector('.listening-view');
report.viewVisible = !!lv && getComputedStyle(lv).display !== 'none';
report.listeningViews = container.querySelectorAll('.listening-view').length;
report.imageViews = container.querySelectorAll('.image-view').length;
var activeImg = container.querySelector('.image-mode .image-view img, .image-source-promoted img');
report.activeImg = !!activeImg;
if (activeImg) {{
  var srcEl = activeImg.closest('.image-view') || activeImg.closest('.sentence-display');
  report.activeImgs = srcEl ? srcEl.querySelectorAll('img').length : 0;
  report.activeRole = activeImg.getAttribute('role');
  report.activeTab = activeImg.getAttribute('tabindex');
  report.activeLabel = activeImg.getAttribute('aria-label');
  activeImg.dispatchEvent(new MouseEvent('click', {{bubbles: true}}));
  var ov = document.querySelector('.lightbox-overlay');
  report.lbOpen = !!ov;
  report.lbImgs = ov ? ov.querySelectorAll('.expanded-img').length : 0;
  if (ov) ov.dispatchEvent(new MouseEvent('click', {{bubbles: true}}));
  report.lbClosedClick = !document.querySelector('.lightbox-overlay');
  activeImg.dispatchEvent(new MouseEvent('click', {{bubbles: true}}));
  document.dispatchEvent(new KeyboardEvent('keydown', {{key: 'Escape', bubbles: true}}));
  report.lbClosedEsc = !document.querySelector('.lightbox-overlay');
}}
}} catch(e) {{ report.err = String(e && e.stack || e); }}
document.title = JSON.stringify(report);
</script>
</body></html>"""


def render(html):
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "front.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        try:
            out = subprocess.run(
                [CHROME, "--headless=new", "--disable-gpu",
                 "--no-sandbox", "--hide-scrollbars",
                 "--window-size=1440,900",
                 "--virtual-time-budget=1500",
                 "--dump-dom", f"file://{path}"],
                capture_output=True, text=True, timeout=60,
            ).stdout
        except subprocess.TimeoutExpired:
            return None
    m = re.search(r"<title>(.*?)</title>", out, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return None


def main():
    if not CHROME:
        print("[SKIP] no headless Chrome found — front-mode checks skipped")
        return 0
    resolver = load_resolver()

    for case in CASES:
        (name, classic_present, tags_text, tag_audio, classic_audio,
         sentence_html, tag_pic, classic_pic) = case
        r = render(build_html(resolver, classic_present, tags_text, tag_audio,
                              classic_audio, sentence_html, tag_pic, classic_pic))
        check(f"{name}: probe returned", r is not None)
        if not r:
            continue
        if "err" in r:
            check(f"{name}: resolver ran without errors", False, r["err"])
            continue
        check(f"{name}: resolver ran without errors", True)

        # Expected mode, mirroring the ADR 009 priority order.
        classic_usable = classic_present and (
            bool(re.search(r"\[(?:sound|anki:play):[^\]]+\]", classic_audio))
            or "<a " in classic_audio
        )
        tag_listening = bool(re.search(r"(^|[\s:#])listening([\s:#]|$)",
                                       tags_text or "", re.I))
        has_tag_audio = tag_audio is not None and tag_audio != ""
        # The real tag view carries a stub replay link, so it cannot prove
        # the field is playable on its own. When the pure-listening classic
        # view exists, its real field must also be usable.
        tag_playable = tag_listening and has_tag_audio and (
            not classic_present or classic_usable
        )
        sentence_img = usable_image(sentence_html) and not text_of(sentence_html)
        has_image_tag = bool(re.search(r"(^|[\s:#])image([\s:#]|$)",
                                       tags_text or "", re.I))
        if tag_playable:
            mode, exp_imgs = "listening", 0
        elif sentence_img:
            mode, exp_imgs = "image-promoted", len(img_srcs(sentence_html))
        elif has_image_tag and usable_image(tag_pic):
            mode, exp_imgs = "image-tag", len(img_srcs(tag_pic))
        elif classic_pic is not None and usable_image(classic_pic):
            mode, exp_imgs = "image-classic", len(img_srcs(classic_pic))
        elif classic_usable:
            mode, exp_imgs = "listening", 0
        else:
            mode, exp_imgs = "sentence", 0

        if mode == "listening":
            check(f"{name}: listening front active (view visible, sentence removed, exactly 1 view, no image)",
                  r["listening"] is True and r["image"] is False
                  and r["viewVisible"] and r["sentences"] == 0
                  and r["listeningViews"] == 1 and r["imageViews"] == 0,
                  json.dumps(r))
        elif mode.startswith("image"):
            promoted = mode == "image-promoted"
            check(f"{name}: image front active ({mode}, sentence {'promoted' if promoted else 'removed'}, exactly one surface)",
                  r["image"] is True and r["listening"] is False
                  and "image-mode" in (r.get("cls") or "")
                  and r["sentences"] == (1 if promoted else 0)
                  and r["promoted"] == (1 if promoted else 0)
                  and r["imageViews"] == (0 if promoted else 1)
                  and r["listeningViews"] == 0,
                  json.dumps(r))
            check(f"{name}: front lightbox (focusable image button, click opens all {exp_imgs}, click/Escape close)",
                  r.get("activeImg") is True
                  and r.get("activeImgs") == exp_imgs
                  and r.get("activeRole") == "button"
                  and r.get("activeTab") == "0"
                  and r.get("activeLabel") == "画像を拡大"
                  and r.get("lbOpen") is True
                  and r.get("lbImgs") == exp_imgs
                  and r.get("lbClosedClick") is True
                  and r.get("lbClosedEsc") is True,
                  json.dumps(r))
        else:
            check(f"{name}: sentence front active (listening/image false, sentence intact, 0 views)",
                  r["listening"] is False and r["image"] is False
                  and not r["viewVisible"] and r["sentences"] == 1
                  and r["promoted"] == 0
                  and r["listeningViews"] == 0 and r["imageViews"] == 0
                  and r.get("activeImg") is False,
                  json.dumps(r))

    print()
    print(f"{PASS} passed, {FAIL} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
