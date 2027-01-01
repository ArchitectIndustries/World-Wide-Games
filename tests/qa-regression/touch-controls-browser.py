"""Chromium touch emulation (not hardware): every touch control is reachable on wide touch screens."""
import argparse, os
from playwright.sync_api import sync_playwright
GAMES = {'atlas-below': '.touch', 'deepwater-signal': '.touch', 'kiteglass-drift': '.touch', 'neon-stack': '.mobile', 'rift-relay': '.touch', 'tetherline-salvage': '.touch', 'twinforge-expedition': '.touch', 'vector-shatter': '.touch', 'windward-cargo': '.touch'}
SIZES = [(667, 375), (844, 390), (932, 430), (820, 1180), (1180, 820)]
args = argparse.ArgumentParser(); args.add_argument('--base', required=True); args = args.parse_args()
bad = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROME_BIN'), headless=True)
    for game, sel in GAMES.items():
        for w, h in SIZES:
            page = browser.new_page(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True)
            page.goto(f'{args.base}/games/{game}/index.html', wait_until='load'); page.wait_for_timeout(60)
            out = page.evaluate("""sel=>[...document.querySelectorAll(sel+' button')].filter(b=>{const r=b.getBoundingClientRect();
              return !r.width||r.left<-1||r.top<-1||r.right>innerWidth+1||r.bottom>innerHeight+1}).map(b=>b.textContent.trim())""", sel)
            if out: bad.append(f'{game} {w}x{h}: {out}')
            page.close()
print('\n'.join(bad) or 'all touch controls on screen'); raise SystemExit(bool(bad))
