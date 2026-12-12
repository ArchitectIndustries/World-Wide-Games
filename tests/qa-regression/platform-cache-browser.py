"""Real Chromium cache-policy and Space Pirate UI checks against the built candidate.
Desktop frontier acceptance starts a fresh expedition and uses real keyboard input.
Touch acceptance covers both a fresh expedition and a checkpoint-based recovery route.
"""
import json
import os
from playwright.sync_api import sync_playwright, expect

BASE=os.environ.get("TPC_TEST_BASE","http://127.0.0.1:8765").rstrip("/")
KEY="tpc:space-pirate:0.1"
GAME=BASE+"/games/space-pirate/index.html"

def check_cache(browser):
    with browser.new_context(service_workers="allow") as ctx:
        p=ctx.new_page()
        response=p.goto(BASE+"/",wait_until="domcontentloaded",timeout=60000)
        assert response and response.ok
        receipt=p.request.get(BASE+"/release.json").json()
        assert receipt["delivery"]["streamedGames"]==["space-pirate"]
        p.wait_for_function("()=>!!navigator.serviceWorker.controller",timeout=60000)
        entries=p.evaluate("""async name=>{
          const c=await caches.open(name);
          return (await c.keys()).map(r=>new URL(r.url).pathname+new URL(r.url).search)
        }""",receipt["cache"])
        assert len(entries)==receipt["delivery"]["precacheURLs"],len(entries)
        assert "/games/neon-serpent/index.html" in entries
        assert not any(x.startswith("/games/space-pirate/") for x in entries)
        ctx.set_offline(True)
        try:
            r=p.goto(BASE+"/games/neon-serpent/index.html",wait_until="domcontentloaded")
            assert r and r.ok
            expect(p.locator("body")).to_be_visible()
        finally:
            ctx.set_offline(False)
        r=p.goto(GAME,wait_until="domcontentloaded")
        assert r and r.ok
        expect(p.locator("#start")).to_be_visible(timeout=30000)
        p.wait_for_function("()=>document.querySelector('#renderer').textContent!=='INITIALIZING'",timeout=30000)
        expect(p.locator("#error")).to_be_hidden()
        stored=p.evaluate("""async name=>(await (await caches.open(name)).keys()).map(r=>new URL(r.url).pathname)""",receipt["cache"])
        assert not any(x.startswith("/games/space-pirate/") for x in stored)
        print("PASS sealed cache, legacy offline launch, streamed online game",flush=True)

def load_fixture(page,phase):
    save=page.evaluate("""async phase=>{
      const m=await import('./model.js'),s=m.newGame();
      for(const n of m.AREAS.home.nodes){s.player={x:n.x,z:n.z};m.interact(s)}
      s.player={...m.AREAS.home.pad};m.interact(s);
      if(phase==='moon'||phase==='vandal'){
        m.interact(s);
        for(const k of ['cell','relay']){const n=m.AREAS.moon.nodes.find(n=>n.kind===k);s.player={x:n.x,z:n.z};m.interact(s)}
        s.player={x:s.enemy.x,z:s.enemy.z};m.fire(s);
        for(let i=0;i<4;i++)m.step(s,.1,0,0);
        m.fire(s);
        const n=m.AREAS.moon.nodes.find(n=>n.kind==='depot');s.player={x:n.x,z:n.z};m.interact(s);
        s.player={...m.AREAS.moon.pad};
        if(phase==='vandal'){m.travel(s,'vandal');s.player={x:0,z:0};}
      }
      const c=m.checkpoint(s);if(!m.restore(c))throw Error('invalid fixture');return c;
    }""",phase)
    page.evaluate("({key,save})=>localStorage.setItem(key,JSON.stringify(save))",{"key":KEY,"save":save})
    # Avoid the active previous expedition's pagehide save overwriting our fixture.
    # Each fixture runs in a fresh page whose game is still at its title.
    page.reload(wait_until="domcontentloaded")
    expect(page.locator("#resume")).to_be_visible(timeout=30000)
    page.locator("#resume").click()
    expect(page.locator("#menu")).to_be_hidden()

def check_ui(browser):
    with browser.new_context(service_workers="block",viewport={"width":1000,"height":740},reduced_motion="reduce") as ctx:
        p=ctx.new_page()
        errors=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.goto(GAME,wait_until="domcontentloaded")
        expect(p.locator("#start")).to_be_visible()
        p.wait_for_function("()=>document.querySelector('#renderer').textContent!=='INITIALIZING'",timeout=30000)
        p.locator("#start").click()
        expect(p.locator("#menu")).to_be_hidden()
        expect(p.locator("#location")).to_contain_text("KESTREL")
        expect(p.locator("#fuel")).to_have_text("0 / 6")
        expect(p.locator("#flight")).to_be_hidden()
        p.keyboard.down("ArrowRight")
        p.wait_for_timeout(1100)
        p.keyboard.up("ArrowRight")
        p.keyboard.press("p")
        expect(p.locator("#paused")).to_be_visible()
        save=p.evaluate("key=>JSON.parse(localStorage.getItem(key))",KEY)
        assert save["player"]["x"]>0.1,save
        p.locator("#continue").click()
        expect(p.locator("#paused")).to_be_hidden()
        assert not errors,errors
        p.close()
    for phase in ("launch","moon"):
        with browser.new_context(service_workers="block",viewport={"width":1000,"height":740},reduced_motion="reduce") as ctx:
            p=ctx.new_page()
            errors=[]
            p.on("pageerror",lambda e:errors.append(str(e)))
            p.goto(GAME,wait_until="domcontentloaded")
            p.wait_for_function("()=>document.querySelector('#renderer').textContent!=='INITIALIZING'",timeout=30000)
            load_fixture(p,phase)
            if phase=="launch":
                expect(p.locator("#fuel")).to_have_text("6 / 6")
                expect(p.locator("#flight")).to_be_hidden()
                p.keyboard.press("e")
                expect(p.locator("#location")).to_contain_text("SELENE")
                expect(p.locator("#fuel")).to_have_text("0 / 20")
                expect(p.locator("#flight")).to_be_hidden()
            else:
                expect(p.locator("#fuel")).to_have_text("20 / 20")
                expect(p.locator("#flight")).to_be_visible()
                p.locator("#rime").click()
                expect(p.locator("#location")).to_contain_text("RIME IX")
                expect(p.locator("#fuel")).to_have_text("13 / 20")
                p.keyboard.press("e")
                expect(p.locator("#location")).to_contain_text("SELENE")
                expect(p.locator("#fuel")).to_have_text("6 / 20")
                expect(p.locator("#rime")).to_be_disabled()
                expect(p.locator("#vandal")).to_be_disabled()
            assert not errors,errors
    print("PASS Space Pirate launch, movement, pause, checkpoint resume and fuel/reserve gates",flush=True)


# Fresh keyboard/touch runs and a separate moon checkpoint recovery run use
# genuine browser inputs and the real game/render/save code.
# A bounded synthetic RAF clock removes dependence on software GPU throughput.
def check_frontier(browser, mobile=False, fresh=True, vandal_first=False):
    import hashlib
    from pathlib import Path
    label = 'keyboard-vandal-first' if vandal_first else 'touch-fresh' if mobile and fresh else 'touch-moon' if mobile else 'keyboard-fresh'
    frames = Path(os.environ.get('TPC_SPACE_PIRATE_FRAMES','space-pirate-screenshots'))
    frames.mkdir(parents=True, exist_ok=True)
    def capture(p, name):
        path = frames / (label + '-' + name + '.png')
        image = p.screenshot(path=str(path), animations='disabled')
        print('Space Pirate rendered frame',path.name,hashlib.sha256(image).hexdigest(),flush=True)
    viewport={"width":390,"height":844} if mobile else {"width":1000,"height":740}
    with browser.new_context(service_workers="block",viewport=viewport,
                             is_mobile=mobile,has_touch=mobile,device_scale_factor=1,
                             reduced_motion="reduce" if mobile else "no-preference") as ctx:
        p=ctx.new_page()
        errors=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.on("response",lambda r:errors.append("HTTP "+str(r.status)+" "+r.url) if r.status>=400 else None)
        p.add_init_script("""(() => {
          let t=performance.now(), id=0; const callbacks=new Map();
          requestAnimationFrame=fn=>{callbacks.set(++id,fn);return id};
          cancelAnimationFrame=id=>callbacks.delete(id);
          window.frontierFrames=n=>{for(let i=0;i<n;i++){
            t+=100; const frame=[...callbacks.values()];callbacks.clear();
            frame.forEach(fn=>fn(t));
          }};
        })()""")
        p.goto(GAME,wait_until="load")
        p.wait_for_function("()=>document.querySelector('#renderer').textContent!=='INITIALIZING'",timeout=30000)
        if not fresh:
            assert mobile
            load_fixture(p,"moon")
        else:
            expect(p.locator("#resume")).to_be_hidden()
            if mobile: p.locator("#start").tap()
            else: p.locator("#start").click()
        cdp=ctx.new_cdp_session(p) if mobile else None
        def tick(n=1):
            p.evaluate("n=>window.frontierFrames(n)",n)
        def click(selector):
            if mobile: p.locator(selector).tap()
            else: p.locator(selector).click()
            tick()
        def move(direction,n):
            if not n:return
            key={"up":"ArrowUp","down":"ArrowDown","left":"ArrowLeft","right":"ArrowRight"}[direction]
            if mobile:
                b=p.locator('[data-dir="'+direction+'"]').bounding_box()
                assert b
                cdp.send("Input.dispatchTouchEvent",{"type":"touchStart","touchPoints":[{"x":b["x"]+b["width"]/2,"y":b["y"]+b["height"]/2}]})
            else:p.keyboard.down(key)
            try:tick(n)
            finally:
                if mobile:cdp.send("Input.dispatchTouchEvent",{"type":"touchEnd","touchPoints":[]})
                else:p.keyboard.up(key)
        def action(selector,key):
            if mobile:click(selector)
            else:p.keyboard.press(key);tick()
        def saved():
            return p.evaluate("key=>JSON.parse(localStorage.getItem(key))",KEY)
        pos=[0,6] if fresh else [0,13]
        def walk(x,z):
            for i,target in enumerate((x,z)):
                delta=target-pos[i];n=round(abs(delta)/.72)
                move(("right" if delta>0 else "left") if i==0 else ("down" if delta>0 else "up"),n)
                pos[i]+=n*.72*(1 if delta>0 else -1)
        def use():
            action("#act","e")
        def fire(check=False):
            action("#fire","Space")
            if check:
                expect(p.locator("#combat-status")).to_contain_text("RECHARGING")
                capture(p,"vandal-pulse-recharging")
            tick(5)
            if check:
                expect(p.locator("#combat-status")).to_contain_text("READY")
        def refuel():
            walk(8,-15);use()
            expect(p.locator("#fuel")).to_have_text("20 / 20")
        def flight(id):
            walk(0,13)
            expect(p.locator("#flight")).to_be_visible()
            click("#"+id);pos[:]=[0,13]
        def return_moon():
            walk(0,13);use();pos[:]=[0,13]
            expect(p.locator("#location")).to_contain_text("SELENE")
            expect(p.locator("#thermal-status")).to_be_hidden()
        def check_plan_layout():
            # A horizontal gap is just as safe as a vertical gap in short landscape;
            # require clearance from every neighbouring panel and both touch clusters.
            for w,h in [(320,568),(390,844),(844,390),(568,320)]:
                p.set_viewport_size({"width":w,"height":h});tick()
                expect(p.locator("#flight")).to_be_visible()
                geometry=p.evaluate("""() => {
                  const rect=s=>{const r=document.querySelector(s).getBoundingClientRect();
                    return {left:r.left,top:r.top,right:r.right,bottom:r.bottom,width:r.width,height:r.height}};
                  return Object.fromEntries(['#flight','#route-plan','#rime','#vandal','.brief','.radar','.touch .pad','.touch .actions','.bottom'].map(s=>[s,rect(s)]));
                }""")
                capture(p,"route-plan-"+str(w)+"x"+str(h))
                def gap(a,b):
                    return max(b["left"]-a["right"],a["left"]-b["right"],b["top"]-a["bottom"],a["top"]-b["bottom"])
                panels=['#flight','.brief','.radar','.touch .pad','.touch .actions','.bottom']
                for i,a in enumerate(panels):
                    r=geometry[a]
                    assert r["left"]>=-1 and r["top"]>=-1 and r["right"]<=w+1 and r["bottom"]<=h+1,(w,h,a,geometry)
                    for other in panels[i+1:]:
                        assert gap(r,geometry[other])>=4,(w,h,a,other,geometry)
                assert geometry["#route-plan"]["width"]>0 and geometry["#route-plan"]["height"]>=32,(w,h,geometry)
                for button in ("#rime","#vandal"):
                    assert geometry[button]["height"]>=42,(w,h,button,geometry)
                print("PASS Space Pirate flight planner two-dimensional panel clearance",w,h,geometry,flush=True)
            p.set_viewport_size(viewport);tick()
        tick(2)
        assert p.locator("#menu").is_hidden()
        if mobile and not fresh:
            p.locator("#route-plan").select_option("vandal");tick()
            check_plan_layout()
        if fresh: capture(p, "kestrel-start")
        if not mobile:
            # Both physical bindings must remain independently held.
            p.keyboard.down("ArrowRight")
            p.keyboard.down("d")
            tick()
            p.keyboard.up("ArrowRight")
            tick(3)
            p.keyboard.up("d")
            click("#pause")
            before=saved()["player"]
            assert abs(before["x"]-2.88)<.03 and abs(before["z"]-6)<.03,before
            pos[:]=[before["x"],before["z"]]
            click("#continue")
        if fresh:
            # No seeded progress, no teleportation or save edits.
            sites=[("ore-1",-8,8),("ore-2",-15,-2),("ore-3",11,10),("ore-4",14,-10),
                   ("alloy-1",-5,-11),("alloy-2",19,2),("crystal-1",5,13),
                   ("crystal-2",-18,12),("crystal-3",8,-15),("fuel-1",-16,-13),("fuel-2",18,15)]
            for site,x,z in sites:
                walk(x,z);use()
                assert site in saved()["harvested"],(site,saved())
            walk(0,0);use()
            assert saved()["ship"] and saved()["fuel"]==6
            capture(p,"assembled-ship")
            use();pos[:]=[0,13]
            expect(p.locator("#location")).to_contain_text("SELENE")
            assert saved()["fuel"]==0
            walk(-12,2);use()
            assert saved()["cell"]
            walk(-9,-10);use()
            assert saved()["relay"]
            walk(0,0)
            for _ in range(2):fire()
            assert saved()["moonDefeated"],saved()
            refuel();walk(0,13)
            expect(p.locator("#flight")).to_be_visible()
        if vandal_first:
            assert fresh and not mobile
            p.locator("#route-plan").select_option("vandal");tick()
            expect(p.locator("#course")).to_contain_text("Launch to Vandal Reach (2 fuel after return)")
            flight("vandal")
            expect(p.locator("#route-plan")).to_have_value("auto")
            expect(p.locator("#location")).to_contain_text("VANDAL REACH")
            walk(0,0)
            for _ in range(3):fire()
            assert saved()["vandalDefeated"],saved()
            walk(9,-12);use()
            assert saved()["raided"] and not saved()["claimed"]
            return_moon()
            expect(p.locator("#fuel")).to_have_text("2 / 20")
            expect(p.locator("#rime")).to_be_disabled()
            p.locator("#route-plan").select_option("rime");tick()
            expect(p.locator("#course")).to_contain_text("Refuel for Rime IX (12 more fuel)")
            refuel();walk(0,13)
            expect(p.locator("#flight")).to_be_visible()
        p.locator("#route-plan").select_option("rime");tick()
        expect(p.locator("#course")).to_contain_text("Launch to Rime IX (6 fuel after return)")
        click("#rime")
        expect(p.locator("#route-plan")).to_have_value("auto")
        expect(p.locator("#location")).to_contain_text("RIME IX")
        expect(p.locator("#thermal-status")).to_contain_text("THERMAL SHELTER")
        expect(p.locator("#thermal-status")).to_have_attribute("data-state","sheltered")
        expect(p.locator("#course")).to_contain_text("Survey marker")
        walk(-10,-8)
        expect(p.locator("#thermal-status")).to_contain_text("COLD EXPOSURE")
        assert "COLD EXPOSURE" not in p.locator("#inventory").inner_text()
        assert int(p.locator("#health").inner_text().rstrip("%"))<100
        capture(p,"rime-exposed")
        use()
        assert saved()["surveyed"]
        tick(55)
        expect(p.locator("#health")).to_have_text("100%")
        expect(p.locator("#thermal-status")).to_contain_text("survey")
        expect(p.locator("#course")).to_contain_text("Claim beacon")
        capture(p,"rime-shelter")
        walk(9,-13);use()
        assert saved()["claimed"]
        capture(p,"rime-claimed")
        if mobile:
            # Intentional environmental defeat tests real recovery, not a state injection.
            tick(100);pos[:]=[0,13]
            expect(p.locator("#health")).to_have_text("100%")
            assert saved()["claimed"] and saved()["fuel"]==13
        else:
            walk(-10,-8);tick(55)
            expect(p.locator("#health")).to_have_text("100%")
        return_moon()
        expect(p.locator("#fuel")).to_have_text("6 / 20")
        if vandal_first:
            # Mandatory report wins over an explicit plan even when fuel is low.
            p.locator("#route-plan").select_option("vandal");tick()
            expect(p.locator("#course")).to_contain_text("Expedition debrief")
            expect(p.locator("#vandal")).to_be_disabled()
            print("PASS Space Pirate fresh Vandal-first route: 20 -> 2, refuel -> 20, Rime return -> 6; debrief precedence",flush=True)
        else:
            # Deliberately plan the next destination before leaving the landing pad.
            # This is actual browser select/change, followed by normal movement and input;
            # the native picker itself is not physical-device tested.
            expect(p.locator("#route-plan")).to_have_value("auto")
            expect(p.locator("#vandal")).to_be_disabled()
            if mobile:
                p.locator("#route-plan").select_option("vandal")
                tick()
            else:
                # Native keyboard navigation; selection must not steal focus.
                prior=saved()["player"]
                p.locator("#view").focus()
                p.keyboard.press("Tab")
                expect(p.locator("#pause")).to_be_focused()
                p.keyboard.press("Tab")
                expect(p.locator("#route-plan")).to_be_focused()
                for key, value in [("End","vandal"),("Home","auto"),("ArrowDown","rime"),("ArrowDown","vandal")]:
                    p.keyboard.press(key)
                    tick()
                    expect(p.locator("#route-plan")).to_have_value(value)
                    expect(p.locator("#route-plan")).to_be_focused()
                p.keyboard.press("Shift+Tab")
                expect(p.locator("#pause")).to_be_focused()
                p.keyboard.down("ArrowRight")
                p.keyboard.down("d")
                tick()
                p.keyboard.up("ArrowRight")
                tick()
                p.keyboard.up("d")
                tick(2)
                click("#pause")
                after=saved()["player"]
                assert abs(after["x"]-prior["x"]-1.44)<.03 and abs(after["z"]-prior["z"])<.03,(prior,after)
                pos[:]=[after["x"],after["z"]]
                click("#continue")
                print("PASS Space Pirate native Tab/arrow route revision and post-picker alias release",flush=True)
                # A plan is intentionally session-only, even before a launch.
                p.reload(wait_until="load")
                click("#resume")
                expect(p.locator("#route-plan")).to_have_value("auto")
                pos[:]=[saved()["player"]["x"],saved()["player"]["z"]]
                p.locator("#route-plan").select_option("vandal")
                tick()
            expect(p.locator("#course")).to_contain_text("Refuel for Vandal Reach (12 more fuel)")
            assert saved()["fuel"]==6
            capture(p,"vandal-planned-refuel")
            if mobile and fresh:
                check_plan_layout()
            refuel()
            expect(p.locator("#course")).to_contain_text("Launch to Vandal Reach (2 fuel after return)")
            flight("vandal")
            expect(p.locator("#route-plan")).to_have_value("auto")
            print("PASS Space Pirate planned Vandal route: 6 fuel -> depot -> 20 -> launch, plan reset",label,flush=True)
            expect(p.locator("#location")).to_contain_text("VANDAL REACH")
            expect(p.locator("#combat-status")).to_contain_text("DRONE 90/90")
            expect(p.locator("#combat-status")).to_contain_text("OUT OF RANGE")
            assert p.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")==mobile
            if mobile and fresh:
                for w,h in [(320,568),(844,390),(568,320),(390,844)]:
                    p.set_viewport_size({"width":w,"height":h})
                    tick()
                    geometry=p.evaluate("""() => {
                      const r=s=>document.querySelector(s).getBoundingClientRect();
                      const brief=r('.brief'),radar=r('.radar'),pad=r('.touch .pad'),actions=r('.touch .actions');
                      return {briefBottom:brief.bottom,briefRight:brief.right,radarLeft:radar.left,
                        padTop:pad.top,actionsTop:actions.top};
                    }""")
                    assert geometry["briefBottom"]<=min(geometry["padTop"],geometry["actionsTop"]),(w,h,geometry)
                    assert geometry["briefRight"]<=geometry["radarLeft"],(w,h,geometry)
                    print("PASS Space Pirate pulse HUD clearance",w,h,geometry,flush=True)
            walk(0,0)
            expect(p.locator("#combat-status")).to_contain_text("READY")
            fire(check=True)
            expect(p.locator("#combat-status")).to_contain_text("DRONE 60/90")
            for _ in range(2):fire()
            assert saved()["vandalDefeated"],saved()
            expect(p.locator("#combat-status")).to_be_hidden()
            walk(9,-12)
            capture(p,"vandal-sealed")
            use()
            assert saved()["raided"]
            tick(8)
            capture(p,"vandal-recovered")
            return_moon()
            expect(p.locator("#fuel")).to_have_text("2 / 20")
        refuel()
        assert saved()["debriefed"]
        expect(p.locator("#objective")).to_contain_text("Expedition complete")
        click("#pause")
        p.reload(wait_until="load")
        click("#resume")
        expect(p.locator("#objective")).to_contain_text("Expedition complete")
        assert saved()["claimed"] and saved()["raided"] and saved()["debriefed"]
        expect(p.locator("#route-plan")).to_have_value("auto")
        capture(p,"debrief-reloaded")
        pos[:]=[saved()["player"]["x"],saved()["player"]["z"]]
        flight("vandal")
        expect(p.locator("#location")).to_contain_text("VANDAL REACH")
        expect(p.locator("#fuel")).to_have_text("11 / 20")
        walk(9,-12)
        click("#pause")
        before=saved()
        click("#continue")
        capture(p,"vandal-revisited")
        use()
        assert saved()==before,(before,saved())
        assert saved()["raided"] and saved()["debriefed"]
        return_moon()
        expect(p.locator("#fuel")).to_have_text("2 / 20")
        assert saved()["raided"] and saved()["debriefed"]
        assert not errors,errors
        print("PASS Space Pirate Rime claim/shelter, Vandal combat/cache, debrief/reload; "+("fresh touch expedition" if mobile and fresh else "moon-fixture touch" if mobile else "fresh keyboard expedition and independent alias inputs"),flush=True)


# Same viewport and checkpoint, actual pulse button input and actual WebGL draw
# calls. This short fixture supplements (does not replace) the fresh expeditions.
def check_pulse_trace(browser):
    from pathlib import Path
    import hashlib
    frames=Path(os.environ.get('TPC_SPACE_PIRATE_FRAMES','space-pirate-screenshots'))
    frames.mkdir(parents=True,exist_ok=True)
    for reduced in (False,True):
        mode="reduced" if reduced else "normal"
        with browser.new_context(service_workers="block",viewport={"width":390,"height":844},
                                 is_mobile=True,has_touch=True,device_scale_factor=1,
                                 reduced_motion="reduce" if reduced else "no-preference") as ctx:
            p=ctx.new_page()
            errors=[]
            p.on("pageerror",lambda e:errors.append(str(e)))
            p.add_init_script("""(() => {
              let t=performance.now(),id=0;
              const callbacks=new Map();
              requestAnimationFrame=fn=>{callbacks.set(++id,fn);return id};
              cancelAnimationFrame=id=>callbacks.delete(id);
              let lineDraws=0;
              for(const C of [window.WebGLRenderingContext,window.WebGL2RenderingContext]){
                if(!C)continue;
                for(const name of ['drawArrays','drawElements']){
                  if(!Object.prototype.hasOwnProperty.call(C.prototype,name))continue;
                  const original=C.prototype[name];
                  C.prototype[name]=function(mode,...args){
                    if(mode===this.LINES||mode===this.LINE_LOOP||mode===this.LINE_STRIP)lineDraws++;
                    return original.call(this,mode,...args);
                  };
                }
              }
              window.traceFrames=n=>{const result=[];for(let i=0;i<n;i++){
                lineDraws=0;t+=100;const frame=[...callbacks.values()];callbacks.clear();
                frame.forEach(fn=>fn(t));result.push(lineDraws);
              }return result};
            })()""")
            p.goto(GAME,wait_until="load")
            expect(p.locator("#renderer")).to_have_text("WEBGL 3D",timeout=30000)
            load_fixture(p,"vandal")
            def tick(n=1):
                return p.evaluate("n=>window.traceFrames(n)",n)
            def capture(label):
                path=frames/("pulse-390-"+mode+"-"+label+".png")
                data=p.screenshot(path=str(path),animations="disabled")
                print("Space Pirate matched pulse frame",path.name,hashlib.sha256(data).hexdigest(),flush=True)
            assert tick(2)==[0,0]
            expect(p.locator("#combat-status")).to_contain_text("DRONE 90/90")
            expect(p.locator("#combat-status")).to_contain_text("READY")
            for shot in range(3):
                p.locator("#fire").tap()
                during=tick()[0]
                if shot<2:
                    expect(p.locator("#combat-status")).to_contain_text("DRONE "+str(60-30*shot)+"/90")
                    expect(p.locator("#combat-status")).to_contain_text("RECHARGING")
                else:
                    expect(p.locator("#combat-status")).to_be_hidden()
                    expect(p.locator("#notice")).to_contain_text("Drone disabled")
                    assert p.evaluate("key=>JSON.parse(localStorage.getItem(key)).vandalDefeated",KEY)
                if shot in (0,2):capture("first-hit" if shot==0 else "finishing-hit")
                assert (during==0 if reduced else during>0),(mode,shot,during)
                expired=tick()[0]
                assert expired==0,(mode,shot,expired)
                if shot in (0,2):capture("first-expired" if shot==0 else "finishing-expired")
                assert tick(3)==[0,0,0]
                if shot<2:expect(p.locator("#combat-status")).to_contain_text("READY")
                print("PASS Space Pirate actual GL line draw and expiry",mode,shot+1,during,expired,flush=True)
            assert not errors,errors

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,executable_path=os.getenv("CHROME_BIN"),args=["--enable-unsafe-swiftshader","--use-angle=swiftshader"])
        check_cache(browser)
        check_ui(browser)
        check_frontier(browser)
        check_frontier(browser, mobile=True, fresh=False)
        check_frontier(browser, mobile=True, fresh=True)
        check_frontier(browser, vandal_first=True)
        check_pulse_trace(browser)
        browser.close()
