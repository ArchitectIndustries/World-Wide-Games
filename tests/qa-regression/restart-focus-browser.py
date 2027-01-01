"""Real Chromium: mouse-click Restart, then press Space. Restart must not fire again.

Also checks that Restart stays keyboard operable. Usage: --base http://127.0.0.1:8765 [--game id]
"""
import argparse, json, os, pathlib
from playwright.sync_api import sync_playwright
root = pathlib.Path(__file__).resolve().parents[2]
GAMES = json.loads((root / 'tests/qa-regression/restart-focus-games.json').read_text())
args = argparse.ArgumentParser(); args.add_argument('--base', required=True); args.add_argument('--game')
args = args.parse_args()
COUNT = "id=>{window.__clicks=0;document.addEventListener('click',e=>{if(e.target.closest('button')?.id===id)window.__clicks++},true)}"
failed = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROME_BIN'), headless=True)
    for game, button in GAMES.items():
        if args.game and game != args.game: continue
        page = browser.new_page(viewport={'width': 1280, 'height': 900}); errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(f'{args.base}/games/{game}/index.html', wait_until='load')
        target = page.locator('#' + button)
        if not target.is_visible() or not target.is_enabled():
            # Some games only offer Restart once a run is under way.
            for start in page.locator('button:visible').all():
                if any(w in start.inner_text().lower() for w in ('start', 'begin')): start.click(); break
        page.evaluate(COUNT, button)
        target.click(); page.keyboard.press('Space'); page.wait_for_timeout(40)
        pointer = page.evaluate('window.__clicks')
        page.evaluate('window.__clicks=0')
        keyboard = None
        if target.is_visible() and target.is_enabled():
            target.focus(); page.keyboard.press('Enter'); page.wait_for_timeout(40)
            keyboard = page.evaluate('window.__clicks')
        ok = pointer == 1 and keyboard in (1, None) and not errors
        print(('ok  ' if ok else 'FAIL'), game, {'pointer_then_space': pointer, 'keyboard_enter': keyboard, 'errors': errors[:2]}, flush=True)
        if not ok: failed.append(game)
        page.close()
raise SystemExit('failed: ' + ', '.join(failed) if failed else 0)
