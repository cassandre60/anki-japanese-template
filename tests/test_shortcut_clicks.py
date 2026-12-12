#!/usr/bin/env python3
"""Clickable shortcut-hint behavioral tests.

The back card's hint bar (`Z 振仮名` / `X 訳` / `C 展開`) is not decoration:
each hint is a control that applies exactly what its key applies. This suite
extracts `applyShortcut` / `initCardShortcuts` / `toggleMore` /
`expandDefinition` verbatim from the real `Card 1 - Back.template.anki` and
runs them in headless Chrome against a back-card-shaped harness:

  1. click Z hint  -> `.furigana-mode` on (and off again)
  2. click X hint  -> translation revealed / hidden again
  3. click C hint  -> More opens + definition expands; click again closes
  4. click on the inner <kbd> still applies (closest-based delegation)
  5. keyboard still works (Z/X/C) — the click path is additive, never a
     replacement for the key path
  6. C click never touches the translation (shortcuts stay isolated)
  7. an unbound key does nothing and never throws
  8. hr-sentinel wordless card (1776809516863 shape): the empty More
     section self-removes, but C still reveals the tags bar — the only
     hidden content on such a card — and the C hint survives gating

Run directly:  python3 tests/test_shortcut_clicks.py
Wired into ./verify alongside the other suites. Skipped gracefully
without Chrome.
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


def load_functions():
    """Extract the shortcut action functions verbatim from the back template.

    Returns (funcs, missing): a missing function is a FAIL, not a crash —
    the whole point is that a template without the shared action entry point
    must fail this suite loudly and legibly.
    """
    with open(BACK, encoding="utf-8") as f:
        back = f.read()
    funcs = {}
    missing = []
    for name in ("toggleMore", "showTagsBar", "hideTagsBar", "expandDefinition", "applyShortcut",
                 "initCardShortcuts", "initShortcutHints", "hasVisualContent",
                 "prepareDefinitionBoxes", "initSecondarySection"):
        m = re.search(r"window\.%s = function.*?^\s{4}\};" % name, back, re.S | re.M)
        if not m:
            missing.append(name)
        else:
            funcs[name] = m.group(0)
    return funcs, missing


# The real hint-bar markup, lifted from the back template so the harness can
# never drift from what ships (a <span> hint would make these cases vacuous).
def load_hint_markup():
    with open(BACK, encoding="utf-8") as f:
        back = f.read()
    m = re.search(r'<div class="shortcut-hints".*?</div>', back, re.S)
    if not m:
        raise RuntimeError("shortcut-hints markup not found in back template")
    return m.group(0)


def build_html(funcs, hints, with_translation=True, with_more=True,
               with_definition=True, with_ruby=True, with_tags=None,
               with_hr_more=False):
    translation = (
        '<div class="translation-box" role="button" tabindex="0" aria-expanded="false">'
        '<div class="translation-hint">訳 ▾</div>'
        '<div class="translation-text">To clear one\'s mind.</div></div>'
    ) if with_translation else ""
    # Card 1776809516863 shape: More markup exists, but both secondary
    # blocks hold only an <hr> sentinel (Kanji Notes / Notes), so
    # initSecondarySection must strip them and self-remove the section.
    hr_more = (
        '<div class="more-section" hidden>'
        '<div class="html-content secondary-block"><hr></div>'
        '<div class="html-content secondary-block"><hr></div>'
        '</div>'
        '<button type="button" class="more-toggle" aria-expanded="false">'
        '<span class="more-text">詳細</span> <span class="more-caret">▾</span></button>'
    ) if with_hr_more else ""
    more = hr_more or (
        '<div class="more-section" hidden>'
        '<div class="html-content secondary-block">extra context</div>'
        '</div>'
        '<button type="button" class="more-toggle" aria-expanded="false">'
        '<span class="more-text">詳細</span> <span class="more-caret">▾</span></button>'
    ) if with_more else ""
    show_tags = with_more if with_tags is None else with_tags
    tags_bar = (
        '<div class="tags-bar" hidden>'
        '<div class="tags-source" hidden>tag-a tag-b</div>'
        '<div class="tags-pills"></div>'
        '</div>'
    ) if show_tags else ""
    sentence = (
        '<div class="sentence-display">心を澄ませて、<ruby>音楽<rt>おんがく</rt></ruby>を聴く。</div>'
        if with_ruby else
        '<div class="sentence-display">心を澄ませて、音楽を聴く。</div>'
    )
    definition = (
        '<div class="definition-box primary-definition">Short definition.</div>'
        if with_definition else ""
    )
    return f"""<!doctype html><html><head><meta charset="utf-8"></head><body>
<div id="qa"><div class="card-wrapper back-card"><div class="card-container">
{sentence}
{definition}
{translation}
{more}
{hints}
</div>
{tags_bar}
</div></div>
<script>
var report = {{}};
function press(key) {{
  document.dispatchEvent(new KeyboardEvent('keydown', {{key: key, bubbles: true}}));
}}
function tap(sel) {{
  var el = document.querySelector(sel);
  if (!el) return false;
  el.click();
  return true;
}}
function hintEl(key) {{
  return document.querySelector('.shortcut-item[data-shortcut="' + key + '"]');
}}
function state() {{
  var wrapper = document.querySelector('.card-wrapper.back-card');
  var box = wrapper ? wrapper.querySelector('.translation-box') : null;
  var btn = wrapper ? wrapper.querySelector('.more-toggle') : null;
  var def = wrapper ? wrapper.querySelector('.primary-definition') : null;
  var sec = wrapper ? wrapper.querySelector('.more-section') : null;
  var tagsBar = document.querySelector('.tags-bar');
  return {{
    furigana: wrapper ? wrapper.classList.contains('furigana-mode') : false,
    translation: box ? box.classList.contains('revealed') : null,
    translationAria: box ? box.getAttribute('aria-expanded') : null,
    moreOpen: btn ? btn.getAttribute('aria-expanded') : null,
    moreHidden: sec ? sec.hidden : null,
    defExpanded: def ? def.classList.contains('is-expanded') : null,
    tagsPanel: !!document.querySelector('.tags-panel'),
    tagsVisible: !!(tagsBar && !tagsBar.hidden),
    tagsBarInWrapper: !!(tagsBar && tagsBar.closest('.card-wrapper.back-card')),
    notOnBody: !document.body.querySelector(':scope > .tags-bar'),
    tagsBarCount: document.querySelectorAll('.tags-bar').length,
    hints: Array.prototype.map.call(
      document.querySelectorAll('.shortcut-item'),
      function(el) {{ return el.getAttribute('data-shortcut'); }}),
    hintsBar: !!document.querySelector('.shortcut-hints')
  }};
}}
try {{
{funcs['toggleMore']}
{funcs['showTagsBar']}
{funcs['hideTagsBar']}
{funcs['expandDefinition']}
{funcs.get('hasVisualContent', '')}
{funcs.get('prepareDefinitionBoxes', '')}
{funcs.get('initSecondarySection', '')}
{funcs['applyShortcut']}
{funcs['initCardShortcuts']}
{funcs.get('initShortcutHints', '')}
/* Boot order mirrors the back template's init sequence. */
if (window.prepareDefinitionBoxes) window.prepareDefinitionBoxes();
if (window.initSecondarySection) window.initSecondarySection();
window.initCardShortcuts();
if (window.initShortcutHints) window.initShortcutHints();

/* 1. Z hint: toggles furigana on, then off. */
report.zClick = tap('.shortcut-item[data-shortcut="z"]');
report.zOn = state().furigana;
tap('.shortcut-item[data-shortcut="z"]');
report.zOff = state().furigana;

/* 4. Click landing on the inner <kbd> applies too (closest delegation). */
var zHint = hintEl('z');
if (zHint) {{
  zHint.querySelector('kbd').click();
  report.kbdClick = state().furigana;
  tap('.shortcut-item[data-shortcut="z"]');
}}

/* 2. X hint: reveals then hides the translation, aria stays in sync. */
tap('.shortcut-item[data-shortcut="x"]');
report.xOn = state();
tap('.shortcut-item[data-shortcut="x"]');
report.xOff = state();

/* 3. C hint: opens More + expands the definition, then closes More. */
report.tagsDefault = state().tagsVisible;
tap('.shortcut-item[data-shortcut="c"]');
report.cOn = state();
tap('.shortcut-item[data-shortcut="c"]');
report.cOff = state();

/* 6. C hint must not touch the translation (shortcuts stay isolated). */
tap('.shortcut-item[data-shortcut="c"]');
report.cTranslationUntouched = state().translation;
tap('.shortcut-item[data-shortcut="c"]');

/* 5. Keyboard path still works after the click path was added. */
press('z');
report.keyZ = state().furigana;
press('x');
report.keyX = state().translation;
press('c');
report.keyC = state().moreOpen;
report.keyCTags = state().tagsVisible;

/* 7. Unbound keys are inert and must not throw. */
press('q');
press('Enter');
report.afterUnknown = state();
report.afterCloseTags = state().tagsBarCount;

/* 8. Next card transition: Anki replaces #qa. Tags must be completely gone. */
document.getElementById('qa').innerHTML = '<div class="card-wrapper"><div class="card-container"><div class="sentence-display">Next Front</div></div></div>';
report.nextCardHasTags = !!document.querySelector('.tags-bar');

/* 9. Re-init across cards on a reused document (Anki WebView DOM re-use):
   a fresh `.card-wrapper.back-card` + initCardShortcuts() must not stack
   document-level keydown listeners; ONE C press toggles exactly once. */
document.getElementById('qa').innerHTML =
  '<div class="card-wrapper back-card"><div class="card-container">' +
  '<div class="definition-box primary-definition">Short definition.</div>' +
  '<div class="more-section" hidden><div class="html-content secondary-block">extra context</div></div>' +
  '<button type="button" class="more-toggle" aria-expanded="false"><span class="more-text">詳細</span></button>' +
  '<div class="shortcut-hints"><button type="button" class="shortcut-item" data-shortcut="c" title="展開 (C)"><kbd>C</kbd> 展開</button></div>' +
  '</div></div>';
window.initCardShortcuts();
var reinitBefore = state().moreOpen;
press('c');
report.reinitSingleC = {{
  before: reinitBefore,
  after: state().moreOpen,
  hidden: state().moreHidden,
  defExpanded: state().defExpanded
}};
}} catch(e) {{ report.err = String(e && e.stack || e); }}
document.title = 'X' + JSON.stringify(report) + 'X';
</scr""" + "ipt></body></html>"


def render(html):
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "back.html")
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
    m = re.search(r"<title>X(.*?)X</title>", out, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except ValueError:
        return None


def main():
    if not CHROME:
        print("[SKIP] no headless Chrome found — shortcut-click checks skipped")
        return 0
    funcs, missing = load_functions()
    if missing:
        check("back template exposes a shared applyShortcut action table",
              False, f"missing: {', '.join(missing)}")
        print()
        print(f"{PASS} passed, {FAIL} failed")
        return 1
    hints = load_hint_markup()

    # The shipped hint bar must be clickable markup, not inert text.
    check("hint bar: items are buttons carrying data-shortcut",
          len(re.findall(r'<button[^>]*class="shortcut-item"', hints)) == 3
          and all(k in hints for k in ('data-shortcut="z"', 'data-shortcut="x"',
                                       'data-shortcut="c"')),
          hints[:200])
    check("hint bar: no R hint (Anki-owned)",
          "data-shortcut=\"r\"" not in hints.lower())

    r = render(build_html(funcs, hints))
    check("shortcut clicks: probe returned", r is not None)
    if r:
        check("shortcut clicks: ran without errors", "err" not in r, r.get("err", ""))
        check("Z hint: click applies furigana mode (on then off)",
              r.get("zOn") is True and r.get("zOff") is False, json.dumps(r))
        check("Z hint: click on the inner <kbd> applies too",
              r.get("kbdClick") is True, json.dumps(r))
        check("X hint: click reveals then hides the translation",
              r.get("xOn", {}).get("translation") is True
              and r.get("xOn", {}).get("translationAria") == "true"
              and r.get("xOff", {}).get("translation") is False
              and r.get("xOff", {}).get("translationAria") == "false",
              json.dumps(r))
        check("C hint: click opens More + expands the definition",
              r.get("cOn", {}).get("moreOpen") == "true"
              and r.get("cOn", {}).get("moreHidden") is False
              and r.get("cOn", {}).get("defExpanded") is True,
              json.dumps(r))
        check("C hint: second click closes More again",
              r.get("cOff", {}).get("moreOpen") == "false"
              and r.get("cOff", {}).get("moreHidden") is True,
              json.dumps(r))
        check("tags: hidden by default",
              r.get("tagsDefault") is False, json.dumps(r))
        check("tags: C shows fixed bar scoped to card (never on document.body)",
              r.get("cOn", {}).get("tagsVisible") is True
              and r.get("cOn", {}).get("tagsBarInWrapper") is True
              and r.get("cOn", {}).get("notOnBody") is True
              and r.get("cOn", {}).get("tagsPanel") is False,
              json.dumps(r))
        check("tags: C close hides them again",
              r.get("cOff", {}).get("tagsVisible") is False,
              json.dumps(r))
        check("tags: never duplicated across toggles",
              r.get("afterCloseTags") <= 1, json.dumps(r))
        check("tags: never visible on next card",
              r.get("nextCardHasTags") is False, json.dumps(r))
        check("re-init does not stack keydown listeners: one C press toggles once",
              r.get("reinitSingleC", {}).get("after") == "true"
              and r.get("reinitSingleC", {}).get("hidden") is False
              and r.get("reinitSingleC", {}).get("defExpanded") is True,
              json.dumps(r))
        check("C hint: never touches the translation (isolated)",
              r.get("cTranslationUntouched") is False, json.dumps(r))
        check("keyboard shortcuts still work alongside the click hints",
              r.get("keyZ") is True and r.get("keyX") is True
              and r.get("keyC") == "true", json.dumps(r))
        check("tags: keyboard C reveals them too",
              r.get("keyCTags") is True, json.dumps(r))
        check("unbound keys are inert (no throw, no state change)",
              r.get("afterUnknown", {}).get("furigana") is True
              and r.get("afterUnknown", {}).get("moreOpen") == "true",
              json.dumps(r))

    # Hint clicks must degrade safely when the card has no translation/More:
    # no exception, no half-applied state.
    r = render(build_html(funcs, hints, with_translation=False, with_more=False))
    check("bare card: probe returned", r is not None)
    if r:
        check("bare card: X/C hint clicks degrade without errors",
              "err" not in r, r.get("err", ""))
        check("bare card: Z hint still toggles furigana",
              r.get("zOn") is True, json.dumps(r))
        check("bare card: X click leaves no translation state behind",
              r.get("xOn", {}).get("translation") is None, json.dumps(r))
        check("bare card: C click leaves More untouched",
              r.get("cOn", {}).get("moreOpen") is None, json.dumps(r))
        # Dead hints must not render as controls (card 1770666360374: no
        # Translation -> the X hint applied nothing). Z keeps a target
        # (sentence ruby) and C keeps one (the definition), X loses both.
        check("bare card: hint gating drops only the dead X hint",
              r.get("xOn", {}).get("hints") == ["z", "c"],
              json.dumps(r.get("xOn", {}).get("hints")))

    # Card 1776809516863 (real render_output shape): wordless
    # sentence-only card whose Kanji Notes / Notes hold only <hr>
    # sentinels, no Definition or Translation, but the note HAS tags.
    # The empty More section self-removes at init; C must still reveal
    # the tags bar — the only hidden content on such a card — and the
    # C hint must survive gating (dead-hint gating must not strand tags).
    r = render(build_html(funcs, hints, with_translation=False, with_more=False,
                          with_definition=False, with_ruby=True,
                          with_tags=True, with_hr_more=True))
    check("hr-sentinel card: probe returned", r is not None)
    if r:
        check("hr-sentinel card: probe ran without errors",
              "err" not in r, r.get("err", ""))
        check("hr-sentinel card: C hint kept for tags, X gated out, More gone",
              r.get("cOn", {}).get("hints") == ["z", "c"]
              and r.get("cOn", {}).get("moreOpen") is None,
              json.dumps(r.get("cOn", {})))
        check("hr-sentinel card: C reveals the tags bar",
              r.get("tagsDefault") is False
              and r.get("cOn", {}).get("tagsVisible") is True,
              json.dumps(r))
        check("hr-sentinel card: second C hides the tags bar again",
              r.get("cOff", {}).get("tagsVisible") is False,
              json.dumps(r))
        check("hr-sentinel card: keyboard C reveals tags too",
              r.get("keyCTags") is True, json.dumps(r))

    # Nothing to act on at all (no translation, More, definition, or
    # revealable furigana): the whole hint bar must disappear, not render
    # three inert buttons.
    r = render(build_html(funcs, hints, with_translation=False, with_more=False,
                          with_definition=False, with_ruby=False))
    check("targetless card: probe returned", r is not None)
    if r:
        check("targetless card: probe ran without errors",
              "err" not in r, r.get("err", ""))
        check("targetless card: all hints gated out and the bar removed",
              r.get("xOn", {}).get("hints") == []
              and r.get("xOn", {}).get("hintsBar") is False,
              json.dumps(r.get("xOn", {})))

    print()
    print(f"{PASS} passed, {FAIL} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
