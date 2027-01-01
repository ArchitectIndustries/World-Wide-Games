"""The objective panel must not sit under the touch pad on landscape phones,
including with the combat and thermal lines and the flight planner showing."""
import itertools,os,sys
from playwright.sync_api import sync_playwright
BASE=os.environ.get('BASE_URL','http://127.0.0.1:8765')
CHECK='''([combat,thermal,flight])=>{const show=(id,on,t)=>{const e=document.getElementById(id);e.hidden=!on;if(t)e.textContent=t};
show('combat-status',combat,'Pulse ready. Drone at 12 m, two shots left.');show('thermal-status',thermal,'Suit cooling. Return to the shelter soon.');show('flight',flight);
const box=s=>[...document.querySelectorAll(s)].filter(e=>e.getClientRects().length).map(e=>[e.id||e.dataset.dir||e.className,e.getBoundingClientRect()]);
const out=[];for(const [a,r] of box('.brief,.radar'))for(const [b,q] of box('.touch button'))if(Math.min(r.right,q.right)-Math.max(r.left,q.left)>1&&Math.min(r.bottom,q.bottom)-Math.max(r.top,q.top)>1)out.push(a+' over '+b);return out}'''
bad=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROME_BIN'),args=['--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    for w,h in [(844,390),(667,375),(932,430)]:
        page=b.new_page(viewport={'width':w,'height':h},is_mobile=True,has_touch=True)
        page.goto(BASE+'/games/space-pirate/');page.wait_for_timeout(1500);page.locator('#start').click();page.wait_for_timeout(1000)
        page.keyboard.press('p')  # hold the HUD still while its states are laid out
        for s in itertools.product([False,True],repeat=3):
            # The flight planner is never shown together with a drone fight.
            if s[0] and s[2]:continue
            for hit in page.evaluate(CHECK,list(s)):bad.append(f'{w}x{h} combat={s[0]} thermal={s[1]} flight={s[2]}: {hit}')
        page.close()
    b.close()
print('\n'.join(bad) or 'objective panel is clear of the pad');sys.exit(bool(bad))
