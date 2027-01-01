"""Chromium touch emulation (not hardware): button labels fit and direction keys sit where they point."""
import argparse, os
from playwright.sync_api import sync_playwright
GAMES = ['ashen-covenant', 'astral-menagerie', 'chronofold-courier', 'cinderline-velocity', 'deepwater-signal', 'fluxward-conclave', 'forgeflow', 'frostline-rescue', 'glasswing-polo', 'ironlight-breach', 'lantern-line', 'mosslight-vale', 'rootsong-architect', 'skyvault-cartographer', 'spectra-safari', 'tetherline-salvage', 'twinforge-expedition', 'windward-cargo']
args = argparse.ArgumentParser(); args.add_argument('--base', required=True); args = args.parse_args()
CHECK = """()=>{const bad=[],all=[...document.querySelectorAll('button')].filter(b=>b.getClientRects().length);
for(const b of all){const r=document.createRange();r.selectNodeContents(b);const t=r.getBoundingClientRect(),q=b.getBoundingClientRect();
  if(t.width&&(t.right>q.right+1||t.left<q.left-1))bad.push('label wider than button: '+b.textContent.trim())}
const find=re=>all.filter(b=>re.test(b.textContent.trim())),L=find(/^(◀|←|LEFT)$/i),R=find(/^(▶|→|RIGHT)$/i);
L.forEach((l,i)=>{if(R[i]&&l.getBoundingClientRect().left>=R[i].getBoundingClientRect().left)bad.push('left key is right of the right key')});return bad}"""
bad = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROME_BIN'), headless=True)
    for game in GAMES:
        for w, h in [(390, 844), (844, 390)]:
            page = browser.new_page(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True)
            page.goto(f'{args.base}/games/{game}/index.html', wait_until='load'); page.wait_for_timeout(60)
            out = page.evaluate(CHECK)
            if out: bad.append(f'{game} {w}x{h}: {sorted(set(out))}')
            page.close()
print('\n'.join(bad) or 'all touch labels fit'); raise SystemExit(bool(bad))
