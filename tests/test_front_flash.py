#!/usr/bin/env python3
"""Front anti-flash regression: the sentence must never paint before a
mature word-mode swap, and a dead/throttled script must never blank the front.

Reported bug (card 1729075329042, 外国, interval 447 >= 365): the whole
sentence appeared for a fraction of a second, then disappeared, leaving only
the bare word. Cause: `ca0293a` removed the `visibility:hidden` gate from the
front container so the sentence painted from the first frame, while the
mature-word-mode decision is an async AnkiConnect lookup (~30ms) that then
toggled `.word-mode` (sentence hidden, word shown).

This suite loads the REAL stylesheet and asserts the CSS contract that makes
the flash impossible. It never waits on the wall clock: the reveal animation
is *scrubbed* with `Animation.finish()`, so the result is deterministic under
headless virtual time.

  1. At first paint the front container is hidden, so the sentence cannot
     appear before the mode is decided.
  2. The container carries the bounded CSS gate (`front-reveal-gate`,
     0s duration, 800ms delay, forwards) and its finished state is visible —
     a JS-independent net, so a blank front is impossible even if the card
     script dies.
  3. With the gate finished, exactly one of sentence/word is displayed in
     each mode (never both), and the back card is not gated.
  4. Real front-script async race tests (card 1730152268967 shape):
     fast (160ms), busy Anki (450ms), and stalled (900ms) lookups never
     paint the sentence and then swap to the word.

Run directly:  python3 tests/test_front_flash.py
Skipped gracefully when headless Chrome is absent.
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
CSS = os.path.join(ROOT, "Card 1 - Style.css")
FRONT = os.path.join(ROOT, "Card 1 - Front.template.anki")
CHROME = shutil.which("google-chrome-stable") or shutil.which("chromium")

PASS = 0
FAIL = 0

# `scrub` finishes the gate animation (simulating the 400ms cap elapsing)
# without depending on timers or virtual-time animation clocks.
PROBE = """(() => {
  const c = document.querySelector('.card-container');
  const sent = document.querySelector('.sentence-display');
  const word = document.querySelector('.front-word-display');
  const cs = c ? getComputedStyle(c) : null;
  const vis = (el) => el ? getComputedStyle(el).visibility : null;
  const disp = (el) => el ? getComputedStyle(el).display : null;
  const out = {
    containerVisibility: vis(c),
    sentenceVisibility: vis(sent),
    sentenceDisplay: disp(sent),
    wordDisplay: disp(word),
    animationName: cs ? cs.animationName : null,
    animationDuration: cs ? cs.animationDuration : null,
    animationDelay: cs ? cs.animationDelay : null,
    animationFillMode: cs ? cs.animationFillMode : null,
  };
  out.sentencePainted = out.sentenceVisibility === 'visible'
    && out.sentenceDisplay !== 'none';
  // Scrub the gate to its end state (what the 400ms cap produces).
  if (c && typeof c.getAnimations === 'function') {
    for (const a of c.getAnimations()) { try { a.finish(); } catch (e) {} }
  }
  out.afterCapVisibility = vis(c);
  out.afterCapSentenceVisible = vis(sent) === 'visible' && disp(sent) !== 'none';
  out.afterCapWordVisible = vis(word) === 'visible' && disp(word) !== 'none';
  return out;
})()"""


def build_html(css, wrapper_class, selector=".card-container"):
    return f"""<!doctype html><html><head><meta charset="utf-8">
<style>{css}</style></head><body>
<div class="card"><div class="card-wrapper {wrapper_class}">
  <div class="card-container">
    <div class="front-word-display">外国</div>
    <div class="sentence-display">彼は<b>外国</b>へ行った。</div>
  </div>
</div></div>
<script>document.title = JSON.stringify({PROBE});</script>
</body></html>"""


BACK_HTML = """<!doctype html><html><head><meta charset="utf-8">
<style>__CSS__</style></head><body>
<div class="card"><div class="card-wrapper back-card"><div class="card-container">
  <div class="word-display">外国</div>
</div></div></div>
<script>document.title = JSON.stringify(
  {v: getComputedStyle(document.querySelector('.card-container')).visibility});</script>
</body></html>"""


def render(html, width=1440, height=900):
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "front.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        try:
            out = subprocess.run(
                [CHROME, "--headless=new", "--disable-gpu",
                 "--no-sandbox", "--hide-scrollbars",
                 f"--window-size={width},{height}",
                 "--virtual-time-budget=3000",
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


def check(name, cond, detail=""):
    global PASS, FAIL
    tag = "PASS" if cond else "FAIL"
    print(f"[{tag}] {name}" + (f" ({detail})" if detail and not cond else ""))
    if cond:
        PASS += 1
    else:
        FAIL += 1


def render_card_1730152268967_html(css, front_script, find_ms, info_ms):
    """Run the real front script + real CSS on card 1730152268967's shape
    with mocked QtWebEngine UA and configurable AnkiConnect latencies."""
    card_info = {
        "cardId": 1730152268967,
        "interval": 461,
        "fields": {
            "Expression": {"value": "写真を撮る"},
            "Sentence": {"value": "（まる子の母）おっ お父さん<br>まる子が あそこで踊ってるわよ<br>（まる子の父）よし <b>写真を撮ろう</b>"},
            "cloze-body": {"value": ""},
        },
    }
    return f"""<!doctype html><html><head><meta charset="utf-8">
<style>{css}</style>
<script>
Object.defineProperty(navigator, 'userAgent', {{
  value: 'Mozilla/5.0 QtWebEngine/6.11',
  configurable: true
}});
window.__flashTrace = [];
window.__recordState = function(tag) {{
  const c = document.querySelector('.card-container');
  const s = document.querySelector('.sentence-display');
  const w = document.querySelector('.front-word-display');
  const wr = document.querySelector('.card-wrapper');
  if (!c) return;
  const cVis = getComputedStyle(c).visibility;
  const sVis = s ? getComputedStyle(s).visibility : 'none';
  const sDisp = s ? getComputedStyle(s).display : 'none';
  const wVis = w ? getComputedStyle(w).visibility : 'none';
  const wDisp = w ? getComputedStyle(w).display : 'none';
  window.__flashTrace.push({{
    tag,
    cVisible: cVis === 'visible',
    sentencePainted: cVis === 'visible' && sVis === 'visible' && sDisp !== 'none',
    wordPainted: cVis === 'visible' && wVis === 'visible' && wDisp !== 'none',
    wordMode: wr ? wr.classList.contains('word-mode') : false,
  }});
}};
window.fetch = function(url, opts) {{
  const body = JSON.parse((opts && opts.body) || '{{}}');
  const delay = body.action === 'findCards' ? {find_ms} : {info_ms};
  const result = body.action === 'findCards' ? [1730152268967] : [{json.dumps(card_info)}];
  return new Promise((resolve, reject) => {{
    const sig = opts && opts.signal;
    if (sig && sig.aborted) {{
      reject(new DOMException('Aborted', 'AbortError'));
      return;
    }}
    let timer = null;
    if (sig) {{
      sig.addEventListener('abort', () => {{
        if (timer) clearTimeout(timer);
        reject(new DOMException('Aborted', 'AbortError'));
      }}, {{ once: true }});
    }}
    timer = setTimeout(() => {{
      resolve({{ json: () => Promise.resolve({{ result, error: null }}) }});
    }}, delay);
  }});
}};
</script>
</head><body class="card nightMode">
<div class="card-wrapper">
  <div class="card-container">
    <div class="front-word-display">写真を撮る</div>
    <div class="cloze-probe" hidden>
      <span class="cloze-pre"></span>
      <span class="cloze-mid"></span>
      <span class="cloze-suf"></span>
    </div>
    <div class="tags-probe" hidden>yomitan</div>
    <div class="sentence-display">（まる子の母）おっ お父さん<br>まる子が あそこで踊ってるわよ<br>（まる子の父）よし <b>写真を撮ろう</b></div>
  </div>
</div>
<script>
// Observe any visibility / class / style mutations on container/wrapper
(() => {{
  const c = document.querySelector('.card-container');
  const wr = document.querySelector('.card-wrapper');
  const mo = new MutationObserver(() => window.__recordState('mut'));
  mo.observe(c, {{ attributes: true }});
  mo.observe(wr, {{ attributes: true }});
  window.__recordState('init');
  for (const ms of [50, 150, 350, 410, 460, 660, 760, 820, 950, 1200]) {{
    setTimeout(() => window.__recordState('t' + ms), ms);
  }}
  setTimeout(() => {{
    const tr = window.__flashTrace;
    const everSent = tr.some(x => x.sentencePainted);
    const everWord = tr.some(x => x.wordPainted);
    const last = tr[tr.length - 1] || {{}};
    let swappedSentToWord = false;
    let sawSent = false;
    for (const x of tr) {{
      if (x.sentencePainted) sawSent = true;
      if (sawSent && x.wordPainted && !x.sentencePainted) swappedSentToWord = true;
    }}
    document.title = JSON.stringify({{
      everSent,
      everWord,
      swappedSentToWord,
      finalVisible: !!last.cVisible,
      finalWordMode: !!last.wordMode,
      finalSentencePainted: !!last.sentencePainted,
      finalWordPainted: !!last.wordPainted,
    }});
  }}, 1300);
}})();
</script>
{front_script}
</body></html>"""


def main():
    if not CHROME:
        print("[SKIP] no headless Chrome found — front anti-flash checks skipped")
        return 0
    with open(CSS, encoding="utf-8") as f:
        css = f.read()

    # 1+2. First paint + the CSS-only reveal contract (sentence mode).
    base = render(build_html(css, ""))
    check("front anti-flash: probe returned", base is not None)
    if base:
        check("front anti-flash: container hidden at first paint (sentence cannot flash)",
              base["containerVisibility"] == "hidden",
              f"visibility={base['containerVisibility']}")
        check("front anti-flash: sentence not painted at first paint",
              base["sentencePainted"] is False,
              f"sentencePainted={base['sentencePainted']}")
        check("front anti-flash: bounded JS-independent gate present (0s/800ms/forwards)",
              base["animationName"] == "front-reveal-gate"
              and base["animationDuration"] == "0s"
              and base["animationDelay"] == "0.8s"
              and base["animationFillMode"] == "forwards",
              f"name={base['animationName']} dur={base['animationDuration']} "
              f"delay={base['animationDelay']} fill={base['animationFillMode']}")
        check("front anti-flash: gate end state reveals without any script (no blank front)",
              base["afterCapVisibility"] == "visible",
              f"afterCap={base['afterCapVisibility']}")
        check("front anti-flash: sentence mode shows exactly one block",
              base["afterCapSentenceVisible"] and not base["afterCapWordVisible"],
              f"sent={base['afterCapSentenceVisible']} word={base['afterCapWordVisible']}")

    # 3. Word mode: exactly one block, never both.
    word = render(build_html(css, "word-mode"))
    if word:
        check("front anti-flash: word mode shows exactly one block (never both)",
              word["afterCapWordVisible"] and not word["afterCapSentenceVisible"],
              f"sent={word['afterCapSentenceVisible']} word={word['afterCapWordVisible']}")

    # 4. The gate is front-only.
    back = render(BACK_HTML.replace("__CSS__", css))
    check("front anti-flash: back card container is not gated",
          back is not None and back.get("v") == "visible", str(back))

    # 5. Real front-script async race tests (card 1730152268967 shape).
    with open(FRONT, encoding="utf-8") as f:
        front_src = f.read()
    m_script = re.search(r"(<script>[\s\S]*</script>)\s*$", front_src)
    check("front anti-flash: extracted front script", m_script is not None)
    if m_script:
        front_script = m_script.group(1)

        fast = render(render_card_1730152268967_html(css, front_script, 100, 60))
        check("card 1730152268967 (160ms): probe returned", fast is not None)
        if fast:
            check("card 1730152268967 (160ms): sentence never painted, word shown",
                  fast["everSent"] is False and fast["finalWordPainted"] is True
                  and fast["swappedSentToWord"] is False,
                  json.dumps(fast))

        busy = render(render_card_1730152268967_html(css, front_script, 250, 200))
        check("card 1730152268967 (450ms busy Anki): probe returned", busy is not None)
        if busy:
            check("card 1730152268967 (450ms busy Anki): sentence never flashes before word",
                  busy["everSent"] is False and busy["finalWordPainted"] is True
                  and busy["swappedSentToWord"] is False,
                  json.dumps(busy))

        stalled = render(render_card_1730152268967_html(css, front_script, 450, 450))
        check("card 1730152268967 (900ms stalled): probe returned", stalled is not None)
        if stalled:
            check("card 1730152268967 (900ms stalled): never swaps sentence to word after reveal",
                  stalled["swappedSentToWord"] is False and stalled["finalVisible"] is True,
                  json.dumps(stalled))

    print()
    print(f"{PASS} passed, {FAIL} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())