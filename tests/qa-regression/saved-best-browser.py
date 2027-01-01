"""Damaged saved best scores must show as 0, and good ones unchanged.
Before the fix Orchard Slice and Mosaic Memory showed "[object Object]"."""
import json,os,sys
from playwright.sync_api import sync_playwright
BASE=os.environ.get('BASE_URL','http://127.0.0.1:8765')
GAMES={'orchard-slice':['wwg:orchard-slice:classic:best','wwg:orchard-slice:zen:best'],'mosaic-memory':['wwg:mosaic-memory:best']}
CASES=[('{"a":1}','0'),('[1,2]','0'),('"x"','0'),('null','0'),('-5','0'),('not json','0'),('120','120')]
bad=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROME_BIN'))
    for game,keys in GAMES.items():
        for raw,want in CASES:
            page=b.new_page();page.add_init_script('for(const k of %s)localStorage.setItem(k,%s)'%(json.dumps(keys),json.dumps(raw)))
            page.goto(f'{BASE}/games/{game}/');got=page.locator('#best').inner_text()
            if got!=({'mosaic-memory':f'Local expedition best: {want} points.'}.get(game,want)):bad.append(f'{game} saved {raw}: showed {got!r}, expected {want!r}')
            page.close()
    b.close()
print('\n'.join(bad) or 'saved best scores are safe');sys.exit(bool(bad))
