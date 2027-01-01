"""Wide-screen camera and bounded backing raster; real browser input plus controlled wildlife fixture."""
import argparse, os
from playwright.sync_api import sync_playwright, expect

def exercise(page, base, wrapper, mobile):
    url=base+('/game.html?id=spectra-safari' if wrapper else '/games/spectra-safari/index.html')
    response=page.goto(url,wait_until='load')
    assert response and response.ok
    frame=page.locator('#gameFrame').element_handle().content_frame() if wrapper else page.main_frame
    start=frame.locator('#startSurvey')
    expect(start).to_be_visible()
    expect(start).to_be_in_viewport()
    start.tap() if mobile else start.click()
    expect(frame.locator('#gate')).to_be_hidden()
    state=lambda: frame.evaluate('''() => ({x:cam.x,y:cam.y,scale:viewScale,w:innerWidth,h:innerHeight,bw:c.width,bh:c.height,dpr:devicePixelRatio,film,score,time,phase})''')
    initial=state()
    assert initial['bw']*initial['bh']<=8294400 and max(initial['bw'],initial['bh'])<=4096,initial
    assert abs(initial['x']-1100)<.001 and abs(initial['y']-675)<.001,initial
    if initial['w']>2200 or initial['h']>1350: assert initial['scale']>1,initial
    else:
        if initial['w']<=1980 and initial['h']<=1215: assert initial['scale']==1,initial
    page.keyboard.down('ArrowRight')
    page.wait_for_timeout(450)
    page.keyboard.up('ArrowRight')
    right=state()
    assert right['x']>initial['x']+2,(initial,right)
    page.keyboard.down('ArrowDown')
    page.wait_for_timeout(450)
    page.keyboard.up('ArrowDown')
    down=state()
    assert down['y']>right['y']+2,(right,down)
    # Static controlled wildlife: nearer common beats higher rarity; boundary is
    # measured in CSS pixels even when world projection or DPR differs.
    frame.evaluate('''() => {animals=[
      {sp:species[0],x:cam.x+50/viewScale,y:cam.y,vx:0,vy:0,phase:0},
      {sp:species[5],x:cam.x-71/viewScale,y:cam.y,vx:0,vy:0,phase:0}];
      // Keep animal 0 stationary despite its natural steering.
      animals.unshift({sp:species[1],x:cam.x-74/viewScale,y:cam.y,vx:0,vy:0,phase:0});
    }''')
    assert frame.evaluate('photoTarget().a.sp.n')=='Glasswing'
    frame.locator('#c').focus()
    page.keyboard.down('Space')
    page.keyboard.down('Space') # real repeated keydown, not a new photograph
    page.keyboard.up('Space')
    expect(frame.locator('#film')).to_have_text('11')
    expect(frame.locator('#msg')).to_contain_text('Glasswing photographed')
    first=state()['score']
    page.keyboard.press('Space')
    expect(frame.locator('#film')).to_have_text('10')
    assert state()['score']==first
    # Demonstrate the 72 CSS-pixel ring cutoff with a stationary controlled sample.
    boundary=frame.evaluate('''() => {const saved=animals;let a={sp:species[0],x:cam.x+71.9/viewScale,y:cam.y,vx:0,vy:0,phase:0};animals=[a];let inside=!!photoTarget();a.x=cam.x+72.1/viewScale;let outside=!!photoTarget();animals=saved;return [inside,outside]}''')
    assert boundary==[True,False],boundary
    frame.evaluate("dispatchEvent(new Event('blur'))")
    expect(frame.locator('#gate')).to_be_visible()
    paused=state()
    page.wait_for_timeout(250)
    assert state()['time']==paused['time'] and state()['film']==paused['film']
    start.tap() if mobile else start.click()
    expect(frame.locator('#gate')).to_be_hidden()
    assert state()['film']==10
    print('PASS',wrapper,mobile,initial,flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',required=True);a=p.parse_args()
    with sync_playwright() as pw:
        with pw.chromium.launch(executable_path=os.environ.get('CHROME_BIN'),headless=True) as browser:
            for w,h,dpr,wrapper,mobile in [(2560,1440,2,False,False),(3840,2160,2,False,False),(2560,1440,2,True,False),(390,844,3,True,True),(320,240,1,False,False)]:
                ctx=browser.new_context(viewport={'width':w,'height':h},device_scale_factor=dpr,has_touch=mobile,is_mobile=mobile,service_workers='block')
                page=ctx.new_page();page.set_default_timeout(8000);errors=[]
                page.on('pageerror',lambda err:errors.append(str(err)))
                exercise(page,a.base.rstrip('/'),wrapper,mobile)
                assert not errors,errors
                ctx.close()
if __name__=='__main__':main()
