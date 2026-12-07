#!/usr/bin/env python3
"""Front-mode resolver behavioral tests (listening semantics).

Extracts the LISTENING RESOLVER block verbatim from the real
`Card 1 - Front.template.anki` and runs it in headless Chrome against
front-state harnesses, asserting the resolved mode:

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
    """Extract the resolver block verbatim from the real front template."""
    with open(FRONT, encoding="utf-8") as f:
        front = f.read()
    m = re.search(
        r"/\* --- LISTENING RESOLVER.*?"
        r"container\.querySelectorAll\('\.listening-view'\)\.forEach\(\(v\) => v\.remove\(\)\);\s*\}\n",
        front, re.S)
    if not m:
        raise RuntimeError("listening resolver block not found in front template")
    return m.group(0)


# (name, has_audio_card, tags_text, tag_audio_source, classic_audio_source)
# tag_audio_source: content placed inside .raw-audio-source for the tag view.
#   Empty string = no audio field rendered (Policy B fallback test).
# classic_audio_source: content placed inside the classic view's
#   .raw-audio-source. Defaults to a real [sound:...] tag; junk values
#   (`null`, whitespace) represent Yomitan/Jidoujisho sentinels.
CASES = [
    ("classic audio-only (listening-view present)", True, "", None, "[sound:test.mp3]"),
    ("classic audio-only with 'null' sentinel (no playable audio)", True, "", None, "null"),
    ("classic audio-only with whitespace audio field", True, "", None, "\u3000\u3000"),
    ("classic audio-only with replay link", True, "", None,
     '<a class="replay-button soundLink" href="#"></a>'),
    # Anki renders a real [sound:...] field as the placeholder token
    # [anki:play:a:N] (its clickable control is built afterwards), so the
    # gating helpers must treat that token as playable audio.
    ("classic audio-only with Anki [anki:play] placeholder", True, "", None, "[anki:play:a:0]"),
    ("normal card (glosses, no listening-view)", False, "", None, "[sound:test.mp3]"),
    ("word card (no audio on front)", False, "", None, "[sound:test.mp3]"),
    ("#listening tag with Sentence Audio", False, "listening", "[sound:sentence.mp3]", "[sound:test.mp3]"),
    ("#listening tag with Word Audio only", False, "listening", "[sound:word.mp3]", "[sound:test.mp3]"),
    ("#listening tag with Anki [anki:play] placeholder audio", False, "listening", "[anki:play:a:1]", "[anki:play:a:0]"),
    ("#listening tag WITHOUT audio (Policy B fallback)", False, "listening", "", "[sound:test.mp3]"),
    ("non-listening tag (vocab tag with glosses)", False, "vocab n3", "[sound:x.mp3]", "[sound:test.mp3]"),
    # Exactly-one-button invariant: a pure #listening audio card renders BOTH
    # a tag-listening-view and a classic-listening-view in the markup. The
    # resolver must keep only the active one (tag-listening-view wins) and
    # remove the dead/duplicate classic view.
    ("#listening + audio card (both views in markup)", True, "listening", "[sound:sentence.mp3]", "[sound:test.mp3]"),
    # The real tag view carries a stub replay link, so the classic view's
    # real field is the truth source whenever both are present. Junk in
    # that field must not keep a dead tag button alive.
    ("#listening + pure-listening shape with junk Sentence Audio", True, "listening",
     '<a class="replay-button soundLink" href="#"></a>', "null"),
]


def build_html(resolver, is_listening_card, tags_text="", tag_audio_source=None,
               classic_audio_source="[sound:test.mp3]"):
    sent_html = '<div class="sentence-display">世の中って<b>不公平</b>よね</div>'
    if tags_text is not None and tags_text != "":
        # When tag_audio_source is None, no tag-listening-view is rendered
        # (tag without audio fields); when it's a string, the view carries
        # that audio source — mirroring the real template's Policy B markup.
        if tag_audio_source is not None:
            audio_inner = tag_audio_source
            tag_view_html = (
                '<div class="listening-view tag-listening-view" style="display: none;">'
                '<div class="audio-btn-wrapper">'
                '<button type="button" class="circular-audio-btn large-audio-btn">文</button>'
                f'<span class="raw-audio-source" aria-hidden="true">{audio_inner}</span>'
                '</div></div>'
            )
        else:
            tag_view_html = ""
        tags_html = (
            f'<div class="tags-probe" hidden>{tags_text}</div>'
            + tag_view_html
        )
    else:
        tags_html = ""
    classic_audio = (
        '<div class="listening-view classic-listening-view">'
        '<div class="audio-btn-wrapper">'
        '<button type="button" class="circular-audio-btn large-audio-btn">文</button>'
        f'<span class="raw-audio-source" aria-hidden="true">{classic_audio_source}</span>'
        '</div>'
        '</div>'
    ) if is_listening_card else ""
    return f"""<!doctype html><html><head><meta charset="utf-8">
<style>.front-word-display{{display:none}}</style></head><body>
<div class="card"><div class="card-wrapper"><div class="card-container">
<div class="front-word-display">不公平</div>
{tags_html}{sent_html}{classic_audio}
</div></div></div>
<script>
var report = {{}};
try {{
  var container = document.querySelector('.card-container');
  var wrapper = document.querySelector('.card-wrapper');
{resolver}
report.listening = isListening;
report.cls = wrapper.className;
report.sentences = container.querySelectorAll('.sentence-display').length;
var lv = container.querySelector('.listening-view');
report.viewVisible = !!lv && getComputedStyle(lv).display !== 'none';
report.listeningViews = container.querySelectorAll('.listening-view').length;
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
        name, is_listening, tags_text, tag_audio, classic_audio = case
        r = render(build_html(resolver, is_listening, tags_text, tag_audio,
                              classic_audio))
        check(f"{name}: probe returned", r is not None)
        if not r:
            continue
        if "err" in r:
            check(f"{name}: resolver ran without errors", False, r["err"])
            continue
        check(f"{name}: resolver ran without errors", True)

        # A classic-view audio source is usable only when it is a real
        # reference (raw [sound:...] tag, Anki's rendered [anki:play:a:N]
        # placeholder, or a native replay link), never a sentinel like
        # `null` or padding whitespace.
        classic_present = is_listening
        classic_usable = classic_present and (
            bool(re.search(r"\[(?:sound|anki:play):[^\]]+\]", classic_audio))
            or "<a " in classic_audio
        )
        tag_requested = bool(tags_text and "listening" in tags_text)
        has_tag_audio = tag_audio is not None and tag_audio != ""
        # The real tag view carries a stub replay link, so it cannot prove
        # the field is playable on its own. When the pure-listening classic
        # view exists, its real field must also be usable.
        tag_playable = tag_requested and has_tag_audio and (
            not classic_present or classic_usable
        )
        expected_listening = tag_playable or classic_usable

        if expected_listening:
            check(f"{name}: listening front active (view visible, sentence removed, exactly 1 view)",
                  r["listening"] is True and r["viewVisible"] and r["sentences"] == 0
                  and r["listeningViews"] == 1,
                  json.dumps(r))
        else:
            check(f"{name}: sentence front active (listening false, sentence intact, 0 listening views)",
                  r["listening"] is False and not r["viewVisible"] and r["sentences"] == 1
                  and r["listeningViews"] == 0,
                  json.dumps(r))

    print()
    print(f"{PASS} passed, {FAIL} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
