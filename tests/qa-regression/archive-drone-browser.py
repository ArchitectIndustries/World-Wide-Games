"""Playwright smoke for the opt-in Archive drone, against the built catalog."""
import os
from playwright.sync_api import sync_playwright, expect

base = os.environ.get("TPC_TEST_BASE", "http://127.0.0.1:8765").rstrip("/")
route = base + "/games/nexus-fighters/arena.html?stage=archive&sentinel=drone&quality=low&p1=arcanon&p2=arcanon&seed=51"
ledger = """window.archiveBeamStates=[]; new MutationObserver(rs=>{for(const r of rs){
  const state=r.target.getAttribute('data-archive-beam');
  if(state)window.archiveBeamStates.push(state);
  if(r.oldValue)window.archiveBeamStates.push(r.oldValue);
}}).observe(document,{subtree:true,attributes:true,attributeFilter:['data-archive-beam'],attributeOldValue:true});"""

def touch(session, kind, x=None, y=None):
    session.send("Input.dispatchTouchEvent", {"type":kind,"touchPoints":[] if x is None else [{"x":x,"y":y}]})

with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True, executable_path=os.getenv("CHROME_BIN"),
        args=["--enable-unsafe-swiftshader","--use-angle=swiftshader","--disable-dev-shm-usage"])
    for label,slot,touch_input,phone in [("desktop P1",0,False,False),("390px P1 touch",0,True,True),("390px P2 keyboard",1,False,True)]:
        ctx=b.new_context(viewport={"width":390,"height":844} if phone else {"width":700,"height":480},
            has_touch=phone,is_mobile=phone,service_workers="block",reduced_motion="reduce" if phone else "no-preference")
        p=ctx.new_page()
        p.add_init_script(ledger)
        errors=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.goto(route)
        expect(p.locator("#loadStatus")).to_have_text("Ready.",timeout=60000)
        p.locator("#mode").select_option("local")
        p.locator("#start").click()
        expect(p.locator("#game")).to_be_visible()
        expect(p.locator("html")).to_have_attribute("data-archive-sentinel","drone")
        p.wait_for_function("__nexusArena?.s.phase==='fight'",timeout=40000)
        p.evaluate("""() => {const [a,b]=__nexusArena.s.fighters;
          Object.assign(a,{x:0,z:0,facing:Math.PI/2}); Object.assign(b,{x:1.5,z:0,facing:-Math.PI/2});}""")
        before=p.evaluate("__nexusArena.s.fighters.map(f=>f.hp)")
        attack,away=("Numpad1","ArrowRight") if slot else ("f","a")
        if touch_input:
            session=ctx.new_cdp_session(p)
            box=p.locator("[data-b=light]").bounding_box()
            stick=p.locator("#stick").bounding_box()
            touch(session,"touchStart",box["x"]+box["width"]/2,box["y"]+box["height"]/2)
            touch(session,"touchEnd") # taps are buffered by the current controller code
        else:
            p.keyboard.down(attack)
        expect(p.locator(".archive-status")).to_contain_text(f"SENTINEL MARKS P{slot+1} · ARCANON",timeout=22000)
        if touch_input:
            touch(session,"touchStart",stick["x"]+2,stick["y"]+stick["height"]/2)
        else:
            p.keyboard.up(attack)
            p.keyboard.down(away)
        expect(p.locator("html")).to_have_attribute("data-archive-beam","charge")
        hit=p.evaluate("__nexusArena.s.fighters.map(f=>f.hp)")
        assert before[slot]==hit[slot] and hit[1-slot]<before[1-slot],(before,hit)
        p.wait_for_function("archiveBeamStates.includes('strike')",timeout=20000)
        assert p.evaluate("__nexusArena.s.fighters.map(f=>f.hp)")[slot]==before[slot]
        assert p.evaluate("__nexusArena.s.sentinel.warning")==0
        expect(p.locator(".archive-status")).to_have_text("")
        if touch_input:touch(session,"touchEnd")
        else:p.keyboard.up(away)
        assert not errors,errors
        print("PASS Archive drone",label,"actual hit, slot label, charge, locked strike and no damage on dodge",flush=True)
        ctx.close()
    b.close()
