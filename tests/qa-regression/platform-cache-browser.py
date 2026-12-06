"""Real Chromium cache-policy and Space Pirate UI checks against the built candidate.
Model-generated checkpoints intentionally isolate travel controls from manual mining;
the full resource, combat, and claim progression is covered by model tests.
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
      if(phase==='moon'){
        m.interact(s);
        for(const k of ['cell','relay']){const n=m.AREAS.moon.nodes.find(n=>n.kind===k);s.player={x:n.x,z:n.z};m.interact(s)}
        s.player={x:s.enemy.x,z:s.enemy.z};m.fire(s);
        for(let i=0;i<4;i++)m.step(s,.1,0,0);
        m.fire(s);
        const n=m.AREAS.moon.nodes.find(n=>n.kind==='depot');s.player={x:n.x,z:n.z};m.interact(s);
        s.player={...m.AREAS.moon.pad};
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

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,executable_path=os.getenv("CHROME_BIN"),args=["--enable-unsafe-swiftshader","--use-angle=swiftshader"])
        check_cache(browser)
        check_ui(browser)
        browser.close()
