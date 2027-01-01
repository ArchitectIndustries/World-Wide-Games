"""Chromium touch emulation (not hardware): help text stays off the touch buttons and boards are fully visible."""
import argparse, os
from playwright.sync_api import sync_playwright
HELP = {'ashen-covenant': '.brand', 'ironlight-breach': '.brand', 'vanta-frontline': '.brand', 'cinderline-velocity': '.brand', 'glasswild-ascent': '.brand', 'moonwake-angler': '.tip', 'circuit-rush': '.tip', 'fluxward-conclave': '.tip', 'rune-depths': '.tip'}
TEXT = {'neon-serpent': '.brand', 'astral-menagerie': '.brand', 'orbit-breaker': '.guide', 'crownline-tactics': '#tip', 'lattice-armada': '.status', 'spectra-safari': '.msg', 'twinforge-expedition': '.msg', 'tidal-foundry': '.banner'}
BOARD = {'tidal-foundry': '#grid', 'echofall-caverns': '#c', 'neon-serpent': '#c', 'fluxward-conclave': '#c', 'rune-depths': '#c'}
args = argparse.ArgumentParser(); args.add_argument('--base', required=True); args = args.parse_args()
OVERLAP = """s=>{const p=document.querySelector(s);if(!p||!p.getClientRects().length)return [];const a=p.getBoundingClientRect();
return [...document.querySelectorAll('button')].filter(b=>b!==p&&b.getClientRects().length&&!p.contains(b)).filter(b=>{const r=b.getBoundingClientRect();
return Math.min(a.right,r.right)-Math.max(a.left,r.left)>2&&Math.min(a.bottom,r.bottom)-Math.max(a.top,r.top)>2}).map(b=>b.textContent.trim())}"""
CUT = """s=>{const e=document.querySelector(s),r=e.getBoundingClientRect();let top=0,bottom=innerHeight;for(let p=e.parentElement;p;p=p.parentElement)if(getComputedStyle(p).overflowY!=='visible'){const q=p.getBoundingClientRect();top=Math.max(top,q.top);bottom=Math.min(bottom,q.bottom)}
return r.top<top-2||r.bottom>bottom+2}"""
bad = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROME_BIN'), headless=True, args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    for game in sorted({*HELP, *TEXT, *BOARD}):
        for w, h in [(390, 844), (844, 390)]:
            page = browser.new_page(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True)
            page.goto(f'{args.base}/games/{game}/index.html', wait_until='load'); page.wait_for_timeout(120)
            where = f'{game} {w}x{h}'
            if game == 'lattice-armada': page.get_by_role('button', name='Launch').first.click()  # its start menu covers the status line
            sel = HELP.get(game) or TEXT.get(game)
            if sel:
                hit = page.evaluate(OVERLAP, sel)
                if hit: bad.append(f'{where}: {sel} overlaps {hit}')
            if game in BOARD and page.evaluate(CUT, BOARD[game]): bad.append(f'{where}: board is cut off')
            if game in HELP:
                toggle = page.locator('.wwg-help-toggle')
                if not toggle.count(): bad.append(f'{where}: no help button')
                else:
                    clash = page.evaluate(OVERLAP, '.wwg-help-toggle')
                    if clash: bad.append(f'{where}: help button overlaps {clash}')
                    # Dispatched directly: some games show a start screen above the button.
                    toggle.evaluate('b=>b.click()')
                    if not page.locator(HELP[game]).is_visible() or toggle.get_attribute('aria-expanded') != 'true': bad.append(f'{where}: help does not open')
                    page.locator(HELP[game]).evaluate('p=>p.click()')
                    if page.locator(HELP[game]).is_visible(): bad.append(f'{where}: help does not close')
            page.close()
        if game in HELP:
            page = browser.new_page(viewport={'width': 1280, 'height': 800}); page.goto(f'{args.base}/games/{game}/index.html', wait_until='load')
            if page.locator('.wwg-help-toggle').is_visible() or page.locator(HELP[game]).evaluate("p=>getComputedStyle(p).display") == 'none': bad.append(f'{game} desktop: help panel changed')
            page.close()
print('\n'.join(bad) or 'help and boards are clear'); raise SystemExit(bool(bad))
