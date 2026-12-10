#!/usr/bin/env python3
"""Clean-copy furigana tests (selection paint + clipboard).

Two user-visible defects on the back card, both rooted in the shipped
`{{edit:...}}` fields being contentEditable in the reviewer:

  1. Selection paint: `::selection { color: ... }` in the stylesheet
     overrides the sentence furigana's `color: transparent`, so hidden
     readings paint inside the selection highlight.
  2. Clipboard: Chromium ignores `user-select:none` on `rt` inside a
     contentEditable host, so Ctrl+C pastes readings interleaved with
     the base text (`心こころを澄すませて、…`).

The fix is additive — the fields STAY editable (`{{edit:...}}` unchanged):
scoped `rt::selection` rules keep hidden readings unpainted while
hover/F-mode reveals still paint, and one idempotent capture-phase
`copy` handler strips `rt/rtc` from the cloned selection before it
reaches the clipboard (no-`rt` selections keep the native copy path).

This suite extracts `initRubyCleanCopy` verbatim from the real back
template, runs it in headless Chrome against the REAL stylesheet with
contentEditable sentence/hero (the Anki `edit:` shape), and asserts
the clipboard payload, the untouched-native paths, single-listener
re-init, and the `::selection` computed paint states.

Run directly:  python3 tests/test_copy_furigana.py
Wired into ./verify. Behavioral part skipped gracefully without Chrome;
structural part always runs.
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
BACK = os.path.join(ROOT, "Card 1 - Back.template.anki")
CSS = os.path.join(ROOT, "Card 1 - Style.css")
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


def structural_checks():
    with open(BACK, encoding="utf-8") as f:
        back = f.read()
    with open(CSS, encoding="utf-8") as f:
        css = f.read()
    # Fields must remain editable — the fix never removes `edit:`.
    check("fields stay editable: sentence keeps {{edit:furigana:...}}",
          "{{edit:furigana:Sentence (furigana)}}" in back)
    check("fields stay editable: hero keeps {{edit:furigana:...}}",
          "{{edit:furigana:furigana}}" in back)
    # Copy handler: defined, installed at boot, idempotent re-registration.
    check("copy handler: initRubyCleanCopy defined",
          "window.initRubyCleanCopy = function" in back)
    check("copy handler: installed at boot next to initCardShortcuts",
          "window.initRubyCleanCopy();" in back)
    check("copy handler: strips rt/rtc from the cloned selection",
          "querySelectorAll('rt, rtc')" in back or 'querySelectorAll("rt, rtc")' in back)
    check("copy handler: single stable listener (remove before re-add)",
          "window.__cardRubyCopyHandler" in back
          and "removeEventListener('copy', window.__cardRubyCopyHandler, true)" in back)
    # Selection paint: hidden readings transparent, reveals repaint.
    check("selection paint: hidden sentence rt::selection is transparent",
          re.search(r"\.sentence-japanese rt::selection\s*\{[^}]*color:\s*transparent", css) is not None)
    check("selection paint: furigana-mode rt::selection repaints readings",
          re.search(r"\.furigana-mode [^{]*rt::selection\s*\{[^}]*color:\s*var\(--accent-color\)", css) is not None)
    # Anki's template parser scans <script> text too: a literal mustache
    # reference in a JS comment is parsed as a field reference. (Live sync
    # failed with "Field '...' not found" on a `{{edit:...}}` comment.)
    # The only legitimate script-side reference is the special {{Type}}.
    script_refs = []
    for fname in ("Card 1 - Back.template.anki", "Card 1 - Front.template.anki"):
        with open(os.path.join(ROOT, fname), encoding="utf-8") as f:
            text = f.read()
        for block in re.findall(r"<script[^>]*>(.*?)</script>", text, re.S):
            script_refs += re.findall(r"\{\{([^}]*)\}\}", block)
    check("no invalid {{field}} references inside template <script> blocks",
          all(ref.strip() == "Type" for ref in script_refs),
          f"script refs: {script_refs!r}")
    check("selection paint: hover rt::selection repaints the hovered reading",
          re.search(r"ruby:hover rt::selection|rt::selection[^{]*\{[^}]*--accent-color", css) is not None
          and ":hover" in css)
    return back, css


def load_handler(back):
    m = re.search(r"window\.initRubyCleanCopy = function.*?^\s{4}\};", back, re.S | re.M)
    return m.group(0) if m else None


def build_html(handler, css):
    return f"""<!doctype html><html><head><meta charset="utf-8">
<style>{css}</style></head><body>
<div class="card nightMode back-card"><div class="card-wrapper back-card"><div class="card-container">
<div class="hero-word-wrap"><div class="word-display" id="hero" contenteditable="true"><ruby><rb>音</rb><rt>おん</rt></ruby><ruby><rb>楽</rb><rt>がく</rt></ruby></div></div>
<div class="sentence-japanese" id="sentence" contenteditable="true"><ruby>心<rt>こころ</rt></ruby>を<ruby>澄<rt>す</rt></ruby>ませて、<ruby><rb>音楽</rb><rt>おんがく</rt></ruby>を聴く。</div>
<div id="plain">ただのテキストです。</div>
</div></div></div>
<div id="outside">カードの外のテキスト</div>
<script>{handler}</script>
<script>
var report = {{}};
try {{
  var wrapper = document.querySelector('.card-wrapper.back-card');
  var sentence = document.querySelector('#sentence');
  var hero = document.querySelector('#hero');
  var plain = document.querySelector('#plain');
  var rt = sentence.querySelector('rt');
  report.editable = sentence.isContentEditable && hero.isContentEditable;
  var selHidden = getComputedStyle(rt, '::selection');
  report.selHidden = {{color: selHidden.color, bg: selHidden.backgroundColor}};
  wrapper.classList.add('furigana-mode');
  var selMode = getComputedStyle(rt, '::selection');
  report.selMode = {{color: selMode.color, bg: selMode.backgroundColor}};
  wrapper.classList.remove('furigana-mode');

  window.initRubyCleanCopy();
  function selectAll(el) {{
    var r = document.createRange(); r.selectNodeContents(el);
    var s = getSelection(); s.removeAllRanges(); s.addRange(r);
  }}
  function fireCopy() {{
    var mock = {{data: {{}}, calls: 0, setData: function(t, d) {{ this.calls++; this.data[t] = d; }}}};
    var ev = new Event('copy', {{bubbles: true, cancelable: true}});
    Object.defineProperty(ev, 'clipboardData', {{value: mock}});
    document.dispatchEvent(ev);
    return {{prevented: ev.defaultPrevented, calls: mock.calls,
            text: mock.data['text/plain'] || null, html: mock.data['text/html'] || null}};
  }}

  selectAll(sentence);
  report.nativeSel = getSelection().toString();
  report.sentenceCopy = fireCopy();

  selectAll(plain);
  report.plainCopy = fireCopy();

  var multi = document.createRange();
  multi.setStartBefore(hero); multi.setEndAfter(plain);
  var s2 = getSelection(); s2.removeAllRanges(); s2.addRange(multi);
  report.multiCopy = fireCopy();

  var rtOnly = document.createRange(); rtOnly.selectNodeContents(rt);
  var s3 = getSelection(); s3.removeAllRanges(); s3.addRange(rtOnly);
  report.rtOnlyCopy = fireCopy();

  selectAll(document.querySelector('#outside'));
  report.outsideCopy = fireCopy();

  window.initRubyCleanCopy(); window.initRubyCleanCopy();
  selectAll(sentence);
  report.reinitCopy = fireCopy();
}} catch(e) {{ report.err = String(e && e.stack || e); }}
document.title = 'X' + JSON.stringify(report) + 'X';
</script></body></html>"""


def render(html):
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "copy.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        try:
            out = subprocess.run(
                [CHROME, "--headless=new", "--disable-gpu",
                 "--no-sandbox", "--hide-scrollbars",
                 "--window-size=1100,800",
                 "--virtual-time-budget=2000",
                 "--dump-dom", f"file://{path}"],
                capture_output=True, text=True, timeout=60,
            ).stdout
        except subprocess.TimeoutExpired:
            return None
    m = re.search(r"<title>X(.*?)X</title>", out, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except ValueError:
        return None


def main():
    back, css = structural_checks()
    handler = load_handler(back)
    check("copy handler: extractable verbatim from the back template",
          handler is not None)
    if not CHROME:
        print("[SKIP] no headless Chrome found — copy behavior checks skipped")
        print()
        print(f"{PASS} passed, {FAIL} failed")
        return 1 if FAIL else 0
    if handler is None:
        print(f"{PASS} passed, {FAIL} failed")
        return 1
    r = render(build_html(handler, css))
    check("copy probe: returned", r is not None)
    if r:
        check("copy probe: ran without errors", "err" not in r, r.get("err", ""))
        check("harness is editable-shaped (Anki edit: simulation)",
              r.get("editable") is True, json.dumps(r))
        # The defect precondition: editable native selection carries readings.
        check("precondition: native editable selection includes furigana",
              r.get("nativeSel") == "心こころを澄すませて、音楽おんがくを聴く。",
              json.dumps(r.get("nativeSel")))
        sc = r.get("sentenceCopy", {})
        check("copy: sentence paste is base text only (no readings)",
              sc.get("text") == "心を澄ませて、音楽を聴く。"
              and sc.get("prevented") is True, json.dumps(sc))
        check("copy: HTML flavor carries no rt",
              sc.get("html") is not None and "<rt" not in sc["html"]
              and "おんがく" not in sc["html"], json.dumps(sc))
        check("copy: no-rt selection keeps the native path (not intercepted)",
              r.get("plainCopy", {}).get("prevented") is False
              and r.get("plainCopy", {}).get("calls") == 0,
              json.dumps(r.get("plainCopy")))
        check("copy: multi-block paste keeps block newlines, drops readings",
              r.get("multiCopy", {}).get("text") ==
              "音楽\n心を澄ませて、音楽を聴く。\nただのテキストです。",
              json.dumps(r.get("multiCopy")))
        check("copy: reading-only selection falls back to native copy",
              r.get("rtOnlyCopy", {}).get("prevented") is False,
              json.dumps(r.get("rtOnlyCopy")))
        check("copy: selection outside the card is never intercepted",
              r.get("outsideCopy", {}).get("prevented") is False,
              json.dumps(r.get("outsideCopy")))
        check("copy: re-init does not stack listeners (one setData pair)",
              r.get("reinitCopy", {}).get("calls") == 2
              and r.get("reinitCopy", {}).get("text") == "心を澄ませて、音楽を聴く。",
              json.dumps(r.get("reinitCopy")))
        check("selection paint: hidden rt::selection computes transparent",
              r.get("selHidden", {}).get("color") in ("rgba(0, 0, 0, 0)", "transparent")
              and r.get("selHidden", {}).get("bg") in ("rgba(0, 0, 0, 0)", "transparent"),
              json.dumps(r.get("selHidden")))
        check("selection paint: furigana-mode rt::selection computes visible ink",
              r.get("selMode", {}).get("color") not in (None, "rgba(0, 0, 0, 0)", "transparent"),
              json.dumps(r.get("selMode")))

    print()
    print(f"{PASS} passed, {FAIL} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
