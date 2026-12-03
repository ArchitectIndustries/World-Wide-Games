"""Actual browser interaction smoke for Ironfall. No debug state mutation."""
import hashlib
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = os.environ.get("IRONFALL_BASE", "http://127.0.0.1:8765")
URL = BASE.rstrip("/") + "/games/ironfall-frontier/index.html"
CAPTURE = Path(os.environ.get("IRONFALL_SCREENSHOTS", "ironfall-screenshots"))
CAPTURE.mkdir(parents=True, exist_ok=True)


def run(browser, mobile):
    context = browser.new_context(
        viewport={"width": 390, "height": 844} if mobile else {"width": 1280, "height": 800},
        is_mobile=mobile, has_touch=mobile, device_scale_factor=1,
        reduced_motion="reduce",
    )
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda message: errors.append(message.text + " @ " + str(message.location.get("url", ""))) if message.type == "error" else None)
    page.on("response", lambda response: errors.append("HTTP " + str(response.status) + " " + response.url) if response.status >= 400 else None)
    page.on("requestfailed", lambda request: errors.append("Request failed " + request.url + " " + str(request.failure)))
    cdp = context.new_cdp_session(page) if mobile else None
    hud = page.locator("#hud")

    def wait_hud(needle, timeout=18000):
        page.wait_for_function("(s)=>document.getElementById('hud').textContent.includes(s)", arg=needle, timeout=timeout)

    def down(key):
        if not mobile:
            page.keyboard.down(key)
            return
        button = page.locator('[data-key="' + key + '"]')
        assert button.is_visible(), f"touch {key} missing"
        box = button.bounding_box()
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": box["x"] + box["width"]/2, "y": box["y"] + box["height"]/2}]})

    def up(key):
        if mobile:
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        else:
            page.keyboard.up(key)

    def hold(key, predicate):
        down(key)
        try:
            predicate()
        finally:
            up(key)

    def use():
        hold("e", lambda: page.wait_for_timeout(180))

    try:
        page.goto(URL, wait_until="load")
        assert page.locator("#start").inner_text() == "Enter Haven"
        page.locator("#start").click()
        wait_hud("HAVEN OUTPOST")
        assert page.locator("#menu").is_hidden()
        assert page.locator("#view").evaluate("(c)=>!!c.getContext('webgl')")
        device = "mobile" if mobile else "desktop"
        initial_bytes = page.locator("#view").screenshot()
        initial = hashlib.sha256(initial_bytes).hexdigest()
        (CAPTURE / (device + "-haven.png")).write_bytes(initial_bytes)
        page.locator("#sound").click()
        assert page.locator("#sound").get_attribute("aria-pressed") == "false"
        hold("w", lambda: wait_hud("Foundry 10m"))
        hold("a", lambda: wait_hud("E · workshop"))
        use()
        assert page.locator("#heading").inner_text() == "Haven workshop"
        assert page.locator("#buy-armor").is_disabled()
        assert page.locator("#buy-capacitor").is_disabled()
        assert "Banked salvage 0" in page.locator("#workshop-status").inner_text()
        page.locator("#start").click()
        wait_hud("HAVEN OUTPOST")
        hold("d", lambda: page.wait_for_function("()=>{const s=document.getElementById('hud').textContent;return s.includes('Workshop 5m')&&s.includes('Mara 5m');}", timeout=18000))
        hold("w", lambda: wait_hud("E · depart for Foundry"))
        use()
        wait_hud("RESTORE GATE")
        assert page.locator("#menu").is_hidden()
        hold("q", lambda: wait_hud("EVADE RECHARGING"))
        wait_hud("EVADE READY")
        hold("w", lambda: wait_hud("restore gate"))
        use()
        wait_hud("DISABLE SENTINEL")
        assert page.locator("#view").evaluate("(c)=>c.getContext('webgl').getError()===0")
        page.locator("#pause").click()
        assert page.locator("#heading").inner_text() == "Expedition paused"
        before = hud.inner_text()
        page.wait_for_timeout(250)
        assert hud.inner_text() == before
        page.locator("#start").click()
        wait_hud("DISABLE SENTINEL")
        assert page.locator("#menu").is_hidden()
        later_bytes = page.locator("#view").screenshot()
        later = hashlib.sha256(later_bytes).hexdigest()
        (CAPTURE / (device + "-foundry.png")).write_bytes(later_bytes)
        assert initial != later
        page.reload(wait_until="load")
        assert page.locator("#start").inner_text() == "Enter Haven"
        page.locator("#start").click()
        wait_hud("BANKED SALVAGE 0")
        assert page.locator("#sound").get_attribute("aria-pressed") == "false"
        page.locator("#sound").click()
        assert page.locator("#sound").get_attribute("aria-pressed") == "true"
        assert not errors, errors
        print(("mobile touch" if mobile else "desktop keyboard") + " Haven workshop, travel, evade, gate, pause/resume, mute persistence, reload PASS; canvas hashes " + initial[:12] + " -> " + later[:12], flush=True)
    finally:
        context.close()


def faction_fixture(browser, choice, kit, label, health):
    # Explicit saved-profile fixture; tests shop controls and persistence,
    # not organically earning the Accord or completing combat.
    context=browser.new_context(viewport={"width":1280,"height":800}, reduced_motion="reduce")
    page=context.new_page()
    errors=[]
    page.on("pageerror",lambda error: errors.append(str(error)))
    profile={"version":1,"salvage":6,"expeditions":1,"armor":0,"capacitor":0,
             "serial":1,"active":None,"accord":choice}
    import json
    page.add_init_script("if (!localStorage.getItem('theplayingclub.ironfall.profile.v1')) localStorage.setItem('theplayingclub.ironfall.profile.v1', "+json.dumps(json.dumps(profile))+");")
    def wait_hud(text):
        page.wait_for_function("(s)=>document.getElementById('hud').textContent.includes(s)",arg=text,timeout=18000)
    def hold(key,text):
        page.keyboard.down(key)
        try: wait_hud(text)
        finally: page.keyboard.up(key)
    def use():
        page.keyboard.press("e",delay=180)
    try:
        page.goto(URL,wait_until="load")
        page.locator("#start").click()
        wait_hud("HAVEN OUTPOST")
        hold("w","Foundry 10m")
        hold("a","E · workshop")
        use()
        assert page.locator("#buy-kit").is_visible()
        assert label in page.locator("#buy-kit").inner_text()
        page.locator("#buy-kit").click()
        assert "Banked salvage 1" in page.locator("#workshop-status").inner_text()
        assert page.locator("#buy-kit").is_hidden()
        page.locator("#equip-kit").click()
        assert page.locator("#equip-kit").is_disabled()
        assert label in page.locator("#faction-status").inner_text()
        page.locator("#equip-standard").click()
        assert page.locator("#equip-standard").is_disabled()
        page.locator("#equip-kit").click()
        page.locator("#start").click()
        wait_hud(label)
        (CAPTURE/(kit+"-haven.png")).write_bytes(page.locator("#view").screenshot())
        page.reload(wait_until="load")
        page.locator("#start").click()
        wait_hud(label)
        hold("w","E · depart for Foundry")
        use()
        wait_hud("INTEGRITY "+str(health)+"/"+str(health))
        wait_hud(label.upper())
        assert page.evaluate("JSON.parse(localStorage.getItem('theplayingclub.ironfall.profile.v1')).kit")==kit
        assert not errors,errors
        print("PASS explicit "+kit+" profile fixture: shop purchase, equip, re-equip, reload and expedition stats",flush=True)
    finally:
        context.close()


def ashwood_fixture(browser):
    # Explicit prior-Foundry save fixture. All Ashwood gameplay uses real input.
    import json
    context=browser.new_context(viewport={"width":1280,"height":800}, reduced_motion="reduce")
    page=context.new_page()
    errors=[]
    page.on("pageerror",lambda error: errors.append(str(error)))
    page.on("response",lambda response: errors.append("HTTP "+str(response.status)+" "+response.url) if response.status>=400 else None)
    page.on("requestfailed",lambda request: errors.append("Request failed "+request.url+" "+str(request.failure)))
    profile={"version":1,"salvage":0,"expeditions":6,"armor":2,"capacitor":2,
             "serial":6,"active":None,"accord":"restore"}
    page.add_init_script("if (!localStorage.getItem('theplayingclub.ironfall.profile.v1')) localStorage.setItem('theplayingclub.ironfall.profile.v1', "+json.dumps(json.dumps(profile))+");")
    def wait_hud(text, timeout=25000):
        page.wait_for_function("(s)=>document.getElementById('hud').textContent.includes(s)",arg=text,timeout=timeout)
    def use():
        page.keyboard.press("e",delay=180)
    def grid():
        return page.evaluate("""()=>{const m=document.getElementById('hud').textContent.match(/SURVEY GRID (-?[0-9.]+), (-?[0-9.]+)/);return m?[Number(m[1]),Number(m[2])]:null}""")
    def walk(axis,target):
        index=0 if axis=="x" else 1
        current=grid()[index]
        if abs(current-target)<=.26:
            return
        positive=current<target
        key=("d" if positive else "a") if axis=="x" else ("s" if positive else "w")
        page.keyboard.down(key)
        try:
            page.wait_for_function("""({index,target,positive})=>{if(!document.getElementById('menu').hidden)return true;const m=document.getElementById('hud').textContent.match(/SURVEY GRID (-?[0-9.]+), (-?[0-9.]+)/);if(!m)return false;const v=Number(m[index+1]);return positive?v>=target-.23:v<=target+.23}""",arg={"index":index,"target":target,"positive":positive},timeout=45000)
        finally:
            page.keyboard.up(key)
        if not page.locator("#menu").is_hidden():
            assert page.locator("#heading").inner_text()=="Ashwood survey complete"
    try:
        page.goto(URL,wait_until="load")
        page.locator("#start").click()
        wait_hud("HAVEN OUTPOST")
        page.keyboard.down("s")
        try: wait_hud("E · depart for Ashwood")
        finally: page.keyboard.up("s")
        use()
        wait_hud("ASHWOOD BASIN")
        wait_hud("RELAYS 0/2")
        (CAPTURE/"ashwood-arrival.png").write_bytes(page.locator("#view").screenshot())
        page.keyboard.down("Space")
        try:
            walk("z",3);use();wait_hud("CACHE RECOVERED")
            walk("x",-10);walk("z",-4);wait_hud("RELAYS 1/2")
            walk("z",0);walk("x",10);walk("z",-8);wait_hud("RELAYS 2/2")
            walk("z",0);walk("x",0);walk("z",-12)
            (CAPTURE/"ashwood-station.png").write_bytes(page.locator("#view").screenshot())
            use();wait_hud("RETURN SOUTH")
            walk("z",14)
        finally:
            page.keyboard.up("Space")
        assert page.locator("#heading").inner_text()=="Ashwood survey complete"
        saved=page.evaluate("JSON.parse(localStorage.getItem('theplayingclub.ironfall.profile.v1'))")
        assert saved["ashwoodExpeditions"]==1 and saved["ashwoodRecord"] is True
        assert saved["salvage"]==4 and saved["expeditions"]==7
        page.reload(wait_until="load")
        page.locator("#start").click()
        wait_hud("BANKED SALVAGE 4")
        assert page.evaluate("JSON.parse(localStorage.getItem('theplayingclub.ironfall.profile.v1')).ashwoodRecord") is True
        assert not errors,errors
        print("PASS Ashwood fixture unlock and input-only complete survey/extraction/record reload",flush=True)
    finally:
        context.close()


with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=os.environ.get("CHROME_BIN"),
        headless=True,
        args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
    )
    try:
        run(browser, False)
        run(browser, True)
        faction_fixture(browser,'restore','relay','Relay resonator',100)
        faction_fixture(browser,'dismantle','guild','Guild runner',85)
        ashwood_fixture(browser)
    finally:
        browser.close()
