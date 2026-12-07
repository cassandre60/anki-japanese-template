#!/usr/bin/env python3
"""Back-card audio-button gating tests (content, not field presence).

`{{#Word Audio}}` / `{{#Sentence Audio}}` only test that a field is
non-empty. Yomitan/Jidoujisho exports can leave sentinels such as `null`,
`NULL`, padding whitespace, or placeholder text in an audio field; those
pass the conditional and used to render a dead 言葉/文 button.

Extracts `hasPlayableAudio` + `initAudioButtons` verbatim from the real
`Card 1 - Back.template.anki` and runs them in headless Chrome against
representative raw-audio-source shapes:

  1. native replay link          -> button kept
  2. raw [sound:...] tag         -> button kept
  3. <audio> element             -> button kept
  4. `null` sentinel             -> button removed
  5. padding whitespace          -> button removed
  6. empty source                -> button removed
  7. [sound:] with no filename   -> button removed
  8. junk next to a real button  -> junk removed, row kept
  9. row with only junk          -> row removed (no empty shell)

Run directly:  python3 tests/test_audio_gating.py
Wired into ./verify. Skipped gracefully without Chrome.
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
    """Extract the audio-gating functions verbatim from the back template."""
    with open(BACK, encoding="utf-8") as f:
        back = f.read()
    funcs = {}
    for name in ("hasPlayableAudio", "initAudioButtons"):
        m = re.search(
            rf"window\.{name} = function.*?^\s{{4}}\}};",
            back, re.DOTALL | re.MULTILINE)
        if not m:
            raise RuntimeError(f"{name} not found in back template")
        funcs[name] = m.group(0)
    return funcs


def wrapper(case, source_inner, with_source=True):
    source = (
        f'<span class="raw-audio-source" aria-hidden="true">{source_inner}</span>'
        if with_source else ""
    )
    return (
        f'<span class="audio-btn-wrapper" data-case="{case}">'
        '<button type="button" class="circular-audio-btn small-audio-btn">言葉</button>'
        f"{source}"
        "</span>"
    )


def row(row_id, *wrappers):
    return f'<div class="audio-row" id="{row_id}">' + "".join(wrappers) + "</div>"


def build_html(funcs):
    rows = "".join([
        row("row-link", wrapper(
            "replay-link",
            '<a class="replay-button soundLink" href="#" onclick="return false;"></a>')),
        row("row-raw", wrapper("raw-sound", "[sound:word.mp3]")),
        row("row-anki-play", wrapper("anki-play", "[anki:play:a:2]")),
        row("row-bogus-anki-play", wrapper("bogus-anki-play", "[anki:play:]")),
        row("row-audio", wrapper(
            "audio-element", '<audio src="word.mp3"></audio>')),
        row("row-null", wrapper("null-text", "null")),
        row("row-upper-null", wrapper("upper-null", "NULL")),
        row("row-whitespace", wrapper("whitespace", "\u3000\u3000")),
        row("row-empty", wrapper("empty", "")),
        row("row-no-source", wrapper("no-source", "", with_source=False)),
        row("row-bogus-sound", wrapper("bogus-sound", "[sound:]")),
        row("row-mixed",
            wrapper("mixed-junk", "null"),
            wrapper("mixed-real", "[sound:sentence.mp3]")),
        '<div class="audio-row" id="row-shell"></div>',
    ])
    return f"""<!doctype html><html><head><meta charset="utf-8"></head><body>
<div class="card-wrapper back-card"><div class="card-container">
<div class="hero-side hero-side-left">{rows}</div>
</div></div>
<script>
var report = {{}};
try {{
{funcs['hasPlayableAudio']}
{funcs['initAudioButtons']}
report.probe = {{
  link: window.hasPlayableAudio(document.querySelector('[data-case="replay-link"] .raw-audio-source')),
  rawSound: window.hasPlayableAudio(document.querySelector('[data-case="raw-sound"] .raw-audio-source')),
  ankiPlay: window.hasPlayableAudio(document.querySelector('[data-case="anki-play"] .raw-audio-source')),
  audioEl: window.hasPlayableAudio(document.querySelector('[data-case="audio-element"] .raw-audio-source')),
  nullText: window.hasPlayableAudio(document.querySelector('[data-case="null-text"] .raw-audio-source')),
  whitespace: window.hasPlayableAudio(document.querySelector('[data-case="whitespace"] .raw-audio-source')),
  empty: window.hasPlayableAudio(document.querySelector('[data-case="empty"] .raw-audio-source')),
  noSource: window.hasPlayableAudio(document.querySelector('[data-case="no-source"] .raw-audio-source')),
  bogusSound: window.hasPlayableAudio(document.querySelector('[data-case="bogus-sound"] .raw-audio-source')),
  bogusAnkiPlay: window.hasPlayableAudio(document.querySelector('[data-case="bogus-anki-play"] .raw-audio-source'))
}};
window.initAudioButtons();
report.kept = Array.from(document.querySelectorAll('.audio-btn-wrapper'))
  .map(function(w) {{ return w.getAttribute('data-case'); }});
report.rows = Array.from(document.querySelectorAll('.audio-row'))
  .map(function(r) {{ return r.id; }});
}} catch(e) {{ report.err = String(e && e.stack || e); }}
document.title = 'X' + JSON.stringify(report) + 'X';
</scr""" + "ipt></body></html>"


def render(html):
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "audio.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        try:
            out = subprocess.run(
                [CHROME, "--headless=new", "--disable-gpu",
                 "--no-sandbox", "--hide-scrollbars",
                 "--window-size=900,900",
                 "--virtual-time-budget=1500",
                 "--dump-dom", f"file://{path}"],
                capture_output=True, text=True, timeout=60, check=False,
            ).stdout
        except subprocess.TimeoutExpired:
            return None
    m = re.search(r"<title>X(.*?)X</title>", out, re.DOTALL)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return None


def main():
    if not CHROME:
        print("[SKIP] no headless Chrome found — audio-gating checks skipped")
        return 0
    funcs = load_functions()
    r = render(build_html(funcs))
    check("audio-gating probe returned", r is not None)
    if not r:
        print()
        print(f"{PASS} passed, {FAIL} failed")
        return 1
    if "err" in r:
        check("audio-gating probe ran without errors", False, r["err"])
        print()
        print(f"{PASS} passed, {FAIL} failed")
        return 1
    check("audio-gating probe ran without errors", True)

    probe = r["probe"]
    for key in ("link", "rawSound", "ankiPlay", "audioEl"):
        check(f"hasPlayableAudio: {key} is playable", probe[key] is True)
    for key in ("nullText", "whitespace", "empty", "noSource", "bogusSound", "bogusAnkiPlay"):
        check(f"hasPlayableAudio: {key} is NOT playable", probe[key] is False)

    expected_kept = {"replay-link", "raw-sound", "anki-play", "audio-element", "mixed-real"}
    check("buttons with playable audio survive",
          set(r["kept"]) == expected_kept, str(r["kept"]))
    check("sentinel/empty audio buttons are removed",
          not ({"null-text", "upper-null", "whitespace", "empty",
                "no-source", "bogus-sound", "mixed-junk"} & set(r["kept"])),
          str(r["kept"]))

    expected_rows = {"row-link", "row-raw", "row-anki-play", "row-audio", "row-mixed"}
    check("rows with a surviving button stay",
          set(r["rows"]) == expected_rows, str(r["rows"]))
    check("rows left empty by gating are removed",
          not ({"row-null", "row-upper-null", "row-whitespace", "row-empty",
                "row-no-source", "row-bogus-sound", "row-bogus-anki-play",
                "row-shell"} & set(r["rows"])),
          str(r["rows"]))

    print()
    print(f"{PASS} passed, {FAIL} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
