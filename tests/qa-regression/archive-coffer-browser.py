"""Normal-input Archive coffer pickup, throw, credited hit and dodge from default spawns."""
import os
from playwright.sync_api import sync_playwright, expect
base=os.environ.get("TPC_TEST_BASE","http://127.0.0.1:8765").rstrip("/")
url=base+"/games/nexus-fighters/arena.html?stage=archive&sentinel=drone&quality=low&p1=arcanon&p2=raijin-kade&seed=7"

def touch(cdp, kind, x=None, y=None):
    cdp.send("Input.dispatchTouchEvent",{"type":kind,"touchPoints":[] if x is None else [{"x":x,"y":y}]})

with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv("CHROME_BIN"),headless=True,args=["--enable-unsafe-swiftshader","--use-angle=swiftshader","--disable-dev-shm-usage"])
    for mobile in [False,True]:
        ctx=b.new_context(viewport={"width":390,"height":844} if mobile else {"width":860,"height":560},is_mobile=mobile,has_touch=mobile,reduced_motion="reduce",service_workers="block")
        p=ctx.new_page(); errors=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.goto(url);expect(p.locator("#loadStatus")).to_have_text("Ready.",timeout=60000)
        p.locator("#mode").select_option("local");p.locator("#start").click()
        p.wait_for_function("__nexusArena?.s.phase==='fight'",timeout=45000)
        assert p.evaluate("__nexusArena.s.fighters.map(f=>f.char)")==["arcanon","raijin-kade"]
        assert p.evaluate("__nexusArena.s.objects.filter(o=>o.kind==='crate').length")==2
        assert p.evaluate("Array.from(__nexusArena.props.values()).every(m=>m.getObjectByName('Coffer_GlazedBody'))")
        home=p.evaluate("__nexusArena.s.fighters.map(f=>f.hp)")
        if mobile:
            cdp=ctx.new_cdp_session(p);stick=p.locator("#stick").bounding_box();grab=p.locator("[data-b=interact]").bounding_box()
            touch(cdp,"touchStart",stick["x"]+stick["width"]*.80,stick["y"]+stick["height"]*.20)
        else:
            p.keyboard.down("d");p.keyboard.down("w")
        p.wait_for_function("Math.hypot(__nexusArena.s.fighters[0].x+2.4,__nexusArena.s.fighters[0].z-1.8)<1.25",timeout=15000)
        if mobile:
            touch(cdp,"touchEnd")
        else:
            p.keyboard.up("d");p.keyboard.up("w")
        def interact():
            if mobile:
                touch(cdp,"touchStart",grab["x"]+grab["width"]/2,grab["y"]+grab["height"]/2);touch(cdp,"touchEnd")
            else:p.keyboard.press("t")
        interact()
        p.wait_for_function("__nexusArena.s.fighters[0].held>=0&&__nexusArena.s.fighters[0].state==='idle'",timeout=12000)
        interact()
        p.wait_for_function("hp=>__nexusArena.s.fighters[1].hp<hp",arg=home[1],timeout=10000)
        assert p.evaluate("__nexusArena.s.fighters[1].hp")==home[1]-14
        expect(p.locator(".archive-status")).to_contain_text("SENTINEL MARKS P1 · ARCANON",timeout=10000)
        if mobile:
            touch(cdp,"touchStart",stick["x"]+2,stick["y"]+stick["height"]/2)
        else:p.keyboard.down("a")
        p.wait_for_function("__nexusArena.s.sentinel.warning===0",timeout=14000)
        assert p.evaluate("__nexusArena.s.fighters[0].hp")==home[0]
        if mobile:touch(cdp,"touchEnd")
        else:p.keyboard.up("a")
        assert not errors,errors
        print("PASS",("390px touch" if mobile else "desktop keyboard"),"Arcanon vs. Raijin: default spawns, authored coffer visible, grab, throw for 14, Sentinel marks thrower, escape without damage",flush=True)
        ctx.close()
    b.close()
