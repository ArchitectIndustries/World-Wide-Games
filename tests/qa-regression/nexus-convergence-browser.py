"""Built Convergence arena integration smoke using actual Blender GLBs and real inputs."""
import os
from playwright.sync_api import sync_playwright, expect
BASE=os.getenv("TPC_TEST_BASE","http://127.0.0.1:8765").rstrip("/")

# Real browser controller race from untouched normal spawns, independent of the
# source fixture. A synthetic RAF clock controls timing, not match state.
def check_archive_natural_race(browser):
    for p1 in ("arcanon", "raijin-kade"):
        p2 = "raijin-kade" if p1 == "arcanon" else "arcanon"
        for dash in (False, True):
            with browser.new_context(viewport={"width":540,"height":360},device_scale_factor=1,
                                     service_workers="block",reduced_motion="reduce") as ctx:
                p=ctx.new_page()
                errors=[]
                p.on("pageerror",lambda e:errors.append(str(e)))
                p.add_init_script("""(() => {
                  const pads=[0,1].map(index=>({index,mapping:'standard',connected:true,axes:[0,0,0,0],
                    buttons:Array.from({length:17},()=>({pressed:false,value:0}))}));
                  Object.defineProperty(navigator,'getGamepads',{configurable:true,value:()=>pads});
                  let id=0,t=null;const callbacks=new Map();
                  requestAnimationFrame=fn=>{callbacks.set(++id,fn);return id};
                  cancelAnimationFrame=id=>callbacks.delete(id);
                  window.runArchiveRace=withDash=>{
                    const game=window.__nexusArena,s=game.s;
                    if(s.frame!==0)throw Error('Expected untouched match start: '+s.frame);
                    t=game.last;
                    let before=null;
                    for(let frame=1;frame<=168;frame++){
                      s.fighters.forEach((f,i)=>{
                        const d=Math.hypot(f.x,f.z),moving=frame>=89&&d>.05;
                        pads[i].axes[0]=moving?-f.x/d:0;
                        pads[i].axes[1]=moving?-f.z/d:0;
                        const pressed=withDash&&frame===126&&f.char==='arcanon';
                        pads[i].buttons[5]={pressed,value:pressed?1:0};
                      });
                      t+=1000/60+0.000001;
                      const pending=[...callbacks.values()];callbacks.clear();
                      pending.forEach(fn=>fn(t));
                      if(s.frame!==frame)throw Error('Clock advanced to '+s.frame+' expected '+frame);
                      if(frame===167)before={res:s.fighters.map(f=>f.res),
                        fragments:s.fragments.map(q=>[q.value,q.age,q.x,q.z])};
                    }
                    return {before,mode:game.mode,training:s.training,stage:s.layout.id,
                      fighters:s.fighters.map(f=>({char:f.char,res:f.res,distance:Math.hypot(f.x,f.z)})),
                      collections:s.events.filter(e=>e.type==='collect').map(e=>e.who),
                      remaining:s.fragments.length};
                  };
                })()""")
                p.goto(BASE+"/games/nexus-fighters/arena.html?stage=archive&sentinel=drone&seed=7&p1="+p1+"&p2="+p2,wait_until="domcontentloaded")
                expect(p.locator("#loadStatus")).to_have_text("Ready.",timeout=60000)
                p.locator("#mode").select_option("local")
                p.locator("#quality").select_option("low")
                p.locator("#motion").select_option("reduced")
                p.locator("#start").click()
                expect(p.locator("#game")).to_be_visible(timeout=30000)
                result=p.evaluate("withDash=>window.runArchiveRace(withDash)",dash)
                assert result["mode"]=="local" and not result["training"] and result["stage"]=="the-archive",result
                assert result["before"]=={"res":[0,0],"fragments":[[34,19,0,0]]},result
                assert all(f["distance"]<1 for f in result["fighters"]),result
                assert len(result["collections"])==1 and result["remaining"]==0,result
                winner=result["fighters"][result["collections"][0]]
                assert winner["char"]==("arcanon" if dash else "raijin-kade"),result
                assert winner["res"]==34 and sum(f["res"] for f in result["fighters"])==34,result
                assert not errors,errors
                print("PASS Archive natural Resonance controller race",p1,dash,result,flush=True)

with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,executable_path=os.getenv("CHROME_BIN"),args=["--enable-unsafe-swiftshader","--use-angle=swiftshader"])
    ctx=browser.new_context(viewport={"width":1000,"height":720},service_workers="block",reduced_motion="reduce")
    p=ctx.new_page()
    errors=[]; assets=set()
    p.on("pageerror",lambda e:errors.append(str(e)))
    p.on("response",lambda r:assets.add(r.url.split("/")[-1]) if r.ok and r.url.endswith(".glb") else None)
    p.goto(BASE+"/games/nexus-fighters/arena.html",wait_until="domcontentloaded")
    expect(p.locator("#loadStatus")).to_have_text("Ready.",timeout=60000)
    # The distant vista streams in after the match can start, so it may or may not have landed yet.
    assert assets-{"sanctum-vista.glb"}=={"arcanon.glb","raijin-kade.glb","arcane-sanctum.glb","sanctum-props.glb"},assets
    p.locator("#mode").select_option("training")
    p.locator("#quality").select_option("low")
    p.locator("#motion").select_option("reduced")
    p.locator("#start").click()
    expect(p.locator("#game")).to_be_visible(timeout=30000)
    expect(p.locator("#roundLbl")).to_have_text("TRAINING GROUNDS",timeout=30000)
    p.wait_for_function("()=>window.__nexusArena?.s.phase==='fight'",timeout=30000)
    start=p.evaluate("()=>{const f=window.__nexusArena.s.fighters[0];return [f.x,f.z]}")
    p.keyboard.down("d")
    try:
        p.wait_for_function("start=>{const f=window.__nexusArena.s.fighters[0];return Math.hypot(f.x-start[0],f.z-start[1])>.15}",arg=start,timeout=10000)
    finally:p.keyboard.up("d")
    # Exercise real combat state, not merely locomotion. A fixture places both
    # fighters on flat ground in range; all attacks enter via browser key/pad input.
    def ready_fighter():
        p.wait_for_function("()=>['idle','run','guard'].includes(window.__nexusArena.s.fighters[0].state)",timeout=15000)
    p.evaluate("""() => {
       const [a,b]=window.__nexusArena.s.fighters;
       Object.assign(a,{x:0,z:0,y:0,vx:0,vz:0,vy:0,grounded:true,facing:Math.PI/2});
       Object.assign(b,{x:1.5,z:0,y:0,vx:0,vz:0,vy:0,grounded:true,facing:-Math.PI/2});
    }""")
    ready_fighter()
    hp=p.evaluate("()=>window.__nexusArena.s.fighters[1].hp")
    p.keyboard.press("f")
    p.wait_for_function("hp=>window.__nexusArena.s.fighters[1].hp<hp",arg=hp,timeout=10000)
    ready_fighter()
    p.keyboard.press("g")
    p.wait_for_function("()=>window.__nexusArena.s.fighters[0].move==='H' && window.__nexusArena.s.fighters[0].state==='attack'",timeout=10000)
    ready_fighter()
    p.keyboard.press("h")
    p.wait_for_function("()=>window.__nexusArena.s.fighters[0].move==='S' && window.__nexusArena.s.fighters[0].state==='attack'",timeout=10000)
    ready_fighter()
    p.keyboard.down("u")
    p.wait_for_function("()=>window.__nexusArena.s.fighters[0].state==='guard'",timeout=10000)
    p.keyboard.up("u")
    ready_fighter()
    p.keyboard.press("Space")
    p.wait_for_function("()=>window.__nexusArena.s.fighters[0].y>.1",timeout=10000)
    ready_fighter()
    print("PASS Convergence keyboard: short tap damage, heavy, special, guard and jump",flush=True)
    # Standard controller in a non-zero browser slot. User activation is provided by the page click.
    p.evaluate("""() => {
      const pad={index:3,mapping:'standard',connected:true,axes:[0,0,0,0],buttons:Array.from({length:17},()=>({pressed:false,value:0}))};
      Object.defineProperty(navigator,'getGamepads',{configurable:true,value:()=>[null,null,null,pad]});
      window.testPad=pad;
    }""")
    def wait_pad_ready(locator):
        # Neutral must be sampled by the actual gamepad loop, not inferred
        # from elapsed wall-clock time on a software-rendered CI runner.
        expect(locator).to_have_text("1 controller detected · ready",timeout=20000)

    wait_pad_ready(p.locator("#padHud"))
    # Test an attack from the controller on the same real simulation.
    ready_fighter()
    p.evaluate("()=>window.testPad.buttons[2]={pressed:true,value:1}")
    p.wait_for_function("()=>window.__nexusArena.s.fighters[0].state==='attack' && window.__nexusArena.s.fighters[0].move==='L1'",timeout=10000)
    p.evaluate("()=>window.testPad.buttons[2]={pressed:false,value:0}")
    ready_fighter()
    p.evaluate("()=>window.testPad.buttons[3]={pressed:true,value:1}")
    p.wait_for_function("()=>window.__nexusArena.s.fighters[0].state==='attack' && window.__nexusArena.s.fighters[0].move==='H'",timeout=10000)
    p.evaluate("()=>window.testPad.buttons[3]={pressed:false,value:0}")
    ready_fighter()
    p.evaluate("()=>window.testPad.buttons[6]={pressed:true,value:1}")
    p.wait_for_function("()=>window.__nexusArena.s.fighters[0].state==='guard'",timeout=10000)
    p.evaluate("()=>window.testPad.buttons[6]={pressed:false,value:0}")
    ready_fighter()
    print("PASS Convergence controller: light, heavy and guard",flush=True)
    xy=p.evaluate("()=>{const f=window.__nexusArena.s.fighters[0];return [f.x,f.z]}")
    p.evaluate("()=>window.testPad.axes[1]=-.9")
    p.wait_for_function("xy=>{const f=window.__nexusArena.s.fighters[0];return Math.hypot(f.x-xy[0],f.z-xy[1])>.15}",arg=xy,timeout=10000)
    p.evaluate("()=>window.testPad.axes[1]=0")
    p.evaluate("()=>window.testPad.buttons[9]={pressed:true,value:1}")
    expect(p.locator("#pause")).to_be_visible(timeout=10000)
    expect(p.locator("#padHud")).not_to_have_text("1 controller detected · ready")
    # Holding Start across the transition must not immediately unpause.
    p.wait_for_timeout(350)
    expect(p.locator("#pause")).to_be_visible()
    p.evaluate("()=>window.testPad.buttons[9]={pressed:false,value:0}")
    wait_pad_ready(p.locator("#padHud"))
    p.evaluate("()=>window.testPad.buttons[0]={pressed:true,value:1}")
    expect(p.locator("#pause")).to_be_hidden(timeout=20000)
    p.evaluate("()=>window.testPad.buttons[0]={pressed:false,value:0}")
    wait_pad_ready(p.locator("#padHud"))
    print("PASS Convergence controller: pause, held-button protection, neutral rearm and resume",flush=True)
    p.locator("#pauseBtn").click()
    expect(p.locator("#pause")).to_be_visible()
    frame=p.evaluate("()=>window.__nexusArena.s.frame")
    p.wait_for_timeout(400)
    assert p.evaluate("()=>window.__nexusArena.s.frame")==frame
    p.locator("#resumeBtn").click()
    expect(p.locator("#pause")).to_be_hidden()
    p.wait_for_function("frame=>window.__nexusArena.s.frame>frame",arg=frame,timeout=10000)
    p.locator("#quitBtn").click()
    expect(p.locator("#select")).to_be_visible()
    assert p.evaluate("()=>window.__nexusArena===null")
    # Keep the start button released until the first post-quit neutral poll
    # advertises readiness again, rather than trusting the pre-quit status.
    p.evaluate("()=>window.testPad.buttons[9]={pressed:false,value:0}")
    wait_pad_ready(p.locator("#padStatus"))
    assert p.evaluate("()=>document.hasFocus()")
    assert p.evaluate("()=>document.activeElement.id")== "start"
    p.evaluate("()=>window.testPad.buttons[9]={pressed:true,value:1}")
    expect(p.locator("#game")).to_be_visible(timeout=30000)
    p.evaluate("()=>window.testPad.buttons[9]={pressed:false,value:0}")
    expect(p.locator("#roundLbl")).to_have_text("TRAINING GROUNDS",timeout=30000)
    assert not errors,errors
    print("PASS Convergence: four GLBs, training movement, pause/resume and fresh round",flush=True)
    ctx.close()
    mobile=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,service_workers="block",reduced_motion="reduce")
    phone=mobile.new_page()
    phone.goto(BASE+"/game.html?id=nexus-fighters",wait_until="domcontentloaded")
    catalog=phone.frame_locator("#gameFrame")
    expect(catalog.locator(".roster[data-slot=\"0\"] button")).to_have_count(8,timeout=30000)
    expect(catalog.get_by_role("link",name="Legacy Classic (16 fighters) →")).to_be_visible()
    expect(catalog.locator("#loadStatus")).to_have_text("Ready.",timeout=60000)
    catalog.locator("#mode").select_option("training")
    catalog.locator("#quality").select_option("low")
    catalog.locator("#start").tap()
    expect(catalog.locator("#roundLbl")).to_have_text("TRAINING GROUNDS")
    expect(catalog.locator("#touch")).to_be_visible()
    catalog.locator('#touch [data-b=jump]').tap(timeout=5000)
    catalog.locator("#pauseBtn").tap(timeout=5000)
    expect(catalog.locator("#pause")).to_be_visible()
    catalog.locator("#resumeBtn").tap(timeout=5000)
    expect(catalog.locator("#pause")).to_be_hidden()
    print("PASS Convergence: 390px catalog iframe has tappable jump, pause and resume",flush=True)
    mobile.close()
    # Each newly supported arcade game must start/pause/resume from actual polled
    # standard Gamepad API input (synthetic hardware, real browser page).
    padctx=browser.new_context(viewport={"width":1000,"height":720},service_workers="block")
    pp=padctx.new_page()
    # add_init_script evaluates a script, unlike page.evaluate(function).
    pp.add_init_script("""(() => {
      const pad={index:2,mapping:'standard',connected:true,axes:[0,0],buttons:Array.from({length:17},()=>({pressed:false,value:0}))};
      window.testPadReads=0;
      Object.defineProperty(navigator,'getGamepads',{configurable:true,value:()=>{window.testPadReads++;return [null,null,pad];}});
      window.testPad=pad;
    })();""")
    failures=[]
    pp.on("pageerror",lambda e:failures.append(str(e)))
    def neutral_polled():
        before=pp.evaluate("()=>window.testPadReads")
        pp.wait_for_function("n=>window.testPadReads>=n+3",arg=before,timeout=15000)

    def press_until(i,check):
        pp.evaluate("(i)=>window.testPad.buttons[i]={pressed:true,value:1}",i)
        try:
            check()
        finally:
            pp.evaluate("(i)=>window.testPad.buttons[i]={pressed:false,value:0}",i)
        neutral_polled()
    for gid in ['mosaic-drop','lantern-labyrinth','ion-outpost','sproutbound','merge-foundry','number-sanctuary','crossway-rush','blast-borough','steel-rebellion','velocity-wilds']:
        pp.goto(BASE+'/games/'+gid+'/index.html',wait_until='domcontentloaded')
        pp.locator('body').click(position={"x":5,"y":5})
        assert pp.evaluate("()=>window.testPad?.index===2 && typeof window.testPadReads==='number'"), f'{gid}: controller init script did not execute'
        print('Checking native controller: '+gid,flush=True)
        neutral_polled()
        press_until(9,lambda: expect(pp.locator('#start')).to_be_hidden(timeout=15000))
        expect(pp.locator('#pause')).to_have_text('Pause',timeout=15000)
        press_until(9,lambda: expect(pp.locator('#pause')).to_have_text('Resume',timeout=15000))
        press_until(9,lambda: expect(pp.locator('#pause')).to_have_text('Pause',timeout=15000))
        print('PASS native controller start/pause/resume: '+gid,flush=True)
    assert not failures,failures
    padctx.close()
    check_archive_natural_race(browser)
    browser.close()

