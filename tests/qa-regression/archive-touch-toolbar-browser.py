"""Exercise Archive touch toolbar and warning geometry at common portrait sizes."""
from playwright.sync_api import sync_playwright,expect
import os
BASE=os.getenv("TPC_TEST_BASE","http://127.0.0.1:8765").rstrip("/")
scan="""() => {const b=(x)=>{const n=document.querySelector(x);if(!n)return null;const r=n.getBoundingClientRect();const s=getComputedStyle(n);return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,height:r.height,w:r.width,styleBottom:s.bottom,display:s.display,text:n.textContent.trim()}};
return {toolbar:b('.toolbar'), warning:b('.archive-status'), pad:b('#padHud'), hud:b('.hud'), pause:b('#pauseBtn'), quit:b('#quitBtn'), hitbox:b('#hitboxBtn'), stick:b('#stick'), coarse:matchMedia('(pointer:coarse)').matches}}"""
rows={}
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROME_BIN'),args=['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-dev-shm-usage'])
    for stage,w,h in [('archive',320,568),('archive',390,844),('sanctum',390,844)]:
        case=f'{stage}-{w}'
        ctx=browser.new_context(viewport={'width':w,'height':h},has_touch=True,is_mobile=True,reduced_motion='reduce',service_workers='block')
        page=ctx.new_page(); errors=[]; page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(f'{BASE}/games/nexus-fighters/arena.html?quality=low&p1=arcanon&p2=raijin-kade&seed=7'+('&stage=archive&sentinel=drone' if stage=='archive' else ''))
        expect(page.locator('#loadStatus')).to_have_text('Ready.',timeout=60000)
        page.locator('#mode').select_option('training')
        page.locator('#start').tap()
        page.wait_for_function("__nexusArena?.s.phase==='fight'",timeout=35000)
        assert page.locator('#touch').is_visible()
        if stage=='archive':
            # Arm a deterministic warning fixture; let the actual game render its cue.
            page.evaluate("""() => {const g=__nexusArena,s=g.s,f=s.fighters[0];Object.assign(s.sentinel,{warning:72,target:0,x:f.x,z:f.z});}""")
            expect(page.locator('.archive-status')).to_contain_text('DODGE THE NOTCHED RING',timeout=4000)
        a=page.evaluate(scan)
        assert a['coarse'];rows[case]=a
        pause=page.locator('#pauseBtn');pause.tap();expect(page.locator('#pause')).to_be_visible()
        assert page.evaluate('__nexusArena.paused')
        page.locator('#resumeBtn').tap();expect(page.locator('#pause')).to_be_hidden()
        assert not page.evaluate('__nexusArena.paused')
        box=page.locator('#stick').bounding_box();x=box['x']+.06*box['width'];y=box['y']+.5*box['height']
        session=ctx.new_cdp_session(page); before=page.evaluate('__nexusArena.s.fighters[0].x')
        session.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
        try:page.wait_for_function('x=>__nexusArena.s.fighters[0].x<x-.30',arg=before,timeout=5000)
        finally:session.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
        # Keep the original real tap and strict exit assertion. Record input and
        # hit-testing only on failure; do not replace a failed tap with JS click.
        page.evaluate("""() => {
          window.quitTrace=[];
          for(const type of ['pointerdown','pointerup','pointercancel','click','touchstart','touchend']) {
            document.addEventListener(type,e=>{
              if(window.quitTrace.length<40)window.quitTrace.push({type, target:e.target?.id||e.target?.tagName,
                pointerId:e.pointerId, x:e.clientX,y:e.clientY,frame:window.__nexusArena?.s.frame});
            },{capture:true,passive:true});
          }
        }""")
        quit=page.locator('#quitBtn')
        quit_before=page.evaluate("""() => {
          const el=document.querySelector('#quitBtn'),r=el.getBoundingClientRect();
          const hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
          return {rect:[r.x,r.y,r.width,r.height],hit:hit?.id||hit?.tagName,
            focus:document.activeElement?.id,paused:window.__nexusArena?.paused,
            frame:window.__nexusArena?.s.frame};
        }""")
        try:
            quit.tap()
            expect(page.locator('#select')).to_be_visible()
        except Exception:
            print('QUIT TRACE',case,quit_before,page.evaluate("""() => ({
              events:window.quitTrace,game:!!window.__nexusArena,
              phase:window.__nexusArena?.s.phase,paused:window.__nexusArena?.paused,
              frame:window.__nexusArena?.s.frame,focus:document.activeElement?.id,
              selectHidden:document.querySelector('#select').hidden,
              gameHidden:document.querySelector('#game').hidden})"""),flush=True)
            raise
        expect(page.locator('#padStatus')).to_contain_text('No controller detected')
        assert not errors,(case,errors)
        ctx.close()
        print(case,{k:[round(v['top'],1),round(v['bottom'],1),v['styleBottom']] for k,v in a.items() if isinstance(v,dict)},flush=True)
    browser.close()
for w in [320,390]:
    c=rows[f'archive-{w}']
    assert c['toolbar']['bottom']+6<c['warning']['top'],c
    assert c['pad']['display']=='none' and c['toolbar']['top']>=c['hud']['bottom'],c
    assert c['pause']['top']==c['quit']['top']==c['hitbox']['top'] and c['quit']['right']<=w,c
d=rows['sanctum-390']
assert d['pad']['display']!='none' and d['warning'] is None and abs(float(d['toolbar']['styleBottom'][:-2])-(.46*844+8))<1,d
print('PASS Archive phone warning is clear of toolbar and HUD; default Sanctum touch dock preserved',flush=True)
