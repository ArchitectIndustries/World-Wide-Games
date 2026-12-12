"""Actual browser interaction smoke for Ironfall. No debug state mutation."""
import hashlib
import json
import re
import sys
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

    def use_until(predicate):
        # A wall-clock 180 ms press can fall between two software-rendered
        # animation frames on a busy CI runner. Keep the actual input held
        # until its visible consequence is observed, with a bounded timeout.
        hold("e", predicate)

    def wait_menu(title):
        page.wait_for_function(
            "(s)=>!document.getElementById('menu').hidden && document.getElementById('heading').textContent===s",
            arg=title, timeout=18000,
        )

    def wait_gate_started():
        page.wait_for_function(
            "()=>/GATE OPENING|DISABLE SENTINEL/.test(document.getElementById('hud').textContent)",
            timeout=18000,
        )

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
        use_until(lambda: wait_menu("Haven workshop"))
        assert page.locator("#heading").inner_text() == "Haven workshop"
        assert page.locator("#buy-armor").is_disabled()
        assert page.locator("#buy-capacitor").is_disabled()
        assert "Banked salvage 0" in page.locator("#workshop-status").inner_text()
        page.locator("#start").click()
        wait_hud("HAVEN OUTPOST")
        hold("d", lambda: page.wait_for_function("()=>{const s=document.getElementById('hud').textContent;return s.includes('Workshop 5m')&&s.includes('Mara 5m');}", timeout=18000))
        hold("w", lambda: wait_hud("E · depart for Foundry"))
        use_until(lambda: wait_hud("RESTORE GATE"))
        wait_hud("RESTORE GATE")
        assert page.locator("#menu").is_hidden()
        hold("q", lambda: wait_hud("EVADE RECHARGING"))
        wait_hud("EVADE READY")
        hold("w", lambda: wait_hud("E / INTERACT · restore gate"))
        use_until(wait_gate_started)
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
    except Exception:
        # Keep the failed state and visible HUD for diagnosing intermittent
        # game failures without changing or retrying the game itself.
        device = "mobile" if mobile else "desktop"
        try:
            print("FAIL", device, "HUD:", hud.inner_text(timeout=2000),
                  "menu:", page.locator("#heading").inner_text(timeout=2000), flush=True)
            page.screenshot(path=str(CAPTURE / (device + "-failure.png")), timeout=5000)
        except Exception as diagnostic_error:
            print("Failure capture unavailable:", str(diagnostic_error), flush=True)
        raise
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
    def use_until(predicate):
        page.keyboard.down("e")
        try:
            predicate()
        finally:
            page.keyboard.up("e")
    try:
        page.goto(URL,wait_until="load")
        page.locator("#start").click()
        wait_hud("HAVEN OUTPOST")
        hold("w","Foundry 10m")
        hold("a","E · workshop")
        use_until(lambda: page.wait_for_function("()=>!document.getElementById('menu').hidden && document.getElementById('heading').textContent==='Haven workshop'", timeout=18000))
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
        use_until(lambda: wait_hud("RESTORE GATE"))
        wait_hud("INTEGRITY "+str(health)+"/"+str(health))
        wait_hud(label.upper())
        assert page.evaluate("JSON.parse(localStorage.getItem('theplayingclub.ironfall.profile.v1')).kit")==kit
        assert not errors,errors
        print("PASS explicit "+kit+" profile fixture: shop purchase, equip, re-equip, reload and expedition stats",flush=True)
    finally:
        context.close()


# A fixed animation-frame clock lets the browser deliver exact movement intervals.
# Gameplay, rendering, input handlers, message delivery, and storage all run live.
FRAME_CLOCK = """
if (location.pathname.endsWith('/games/ironfall-frontier/index.html')) {
  let t = performance.now(), id = 0;
  const callbacks = new Map();
  requestAnimationFrame = fn => { callbacks.set(++id, fn); return id; };
  cancelAnimationFrame = id => callbacks.delete(id);
  window.activeFrames = 0;
  window.playFrames = (count, until = '') => {
    for (let i = 0; i < count; i++) {
      if (document.querySelector('#menu').hidden) window.activeFrames++;
      t += 50;
      const frame = [...callbacks.values()];
      callbacks.clear();
      frame.forEach(fn => fn(t));
      if (until && document.querySelector('#hud').textContent.includes(until)) break;
    }
  };
} else if (location.pathname.endsWith('/game.html')) {
  window.earned = [];
  addEventListener('message', event => {
    if (event.origin === location.origin && event.source === document.querySelector('#gameFrame').contentWindow &&
        event.data?.type === 'wwg:game-event') window.earned.push(event.data);
  });
}
"""


def keyboard_alias_ownership(browser):
    """Native Chromium events, deterministic frame clock, visible Haven distances."""
    context = browser.new_context(viewport={"width": 780, "height": 560}, reduced_motion="reduce",
                                  service_workers="block")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.add_init_script(FRAME_CLOCK)
    def step(n):
        page.evaluate("(n)=>playFrames(n)", n)
    def distance():
        return int(re.search(r"Foundry (\d+)m", page.locator("#hud").inner_text()).group(1))
    try:
        page.goto(URL)
        page.locator("#start").click()
        step(1)
        assert "HAVEN OUTPOST" in page.locator("#hud").inner_text()
        page.keyboard.down("w")
        page.keyboard.down("ArrowUp")
        step(8)
        before = distance()
        page.keyboard.up("w")
        step(12)
        after = distance()
        assert before - after >= 2, (before, after, "ArrowUp must survive W release")
        page.keyboard.up("ArrowUp")
        step(12)
        assert distance() == after
        page.keyboard.down("ArrowDown")
        page.keyboard.down("s")
        step(8)
        before = distance()
        page.keyboard.up("ArrowDown")
        step(12)
        after = distance()
        assert after - before >= 2, (before, after, "S must survive ArrowDown release")
        page.keyboard.up("s")
        step(12)
        assert distance() == after
        page.keyboard.down("w")
        page.keyboard.press("Escape")
        assert page.locator("#heading").inner_text() == "Haven paused"
        page.keyboard.press("Escape")
        step(1)
        before = distance()
        page.keyboard.down("w")  # repeated held physical key after reset
        step(12)
        assert distance() == before, "stale repeat must not restart movement"
        page.keyboard.up("w")
        page.keyboard.down("w")
        step(12)
        page.keyboard.up("w")
        assert before - distance() >= 2
        assert not errors, errors
        print("PASS Ironfall native keyboard alias ownership, neutral release and pause/rearm", flush=True)
    finally:
        context.close()


def catalog_extraction(browser, region):
    """Existing profile makes Ashwood available. Every objective uses normal keyboard input."""
    context = browser.new_context(viewport={"width": 780, "height": 560}, reduced_motion="reduce",
                                  service_workers="block")
    errors = []
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.add_init_script(FRAME_CLOCK)
    # This older v1 shape intentionally omits fields introduced for Ashwood.
    if region == 'ashwood':
        profile = {"version": 1, "salvage": 0, "expeditions": 6, "armor": 2, "capacitor": 2,
                   "serial": 6, "active": None, "accord": "restore"}
        page.add_init_script("if (!localStorage.getItem('theplayingclub.ironfall.profile.v1')) "
                             "localStorage.setItem('theplayingclub.ironfall.profile.v1'," + json.dumps(json.dumps(profile)) + ");")

    def frame_for_game():
        game = page.locator("#gameFrame").element_handle().content_frame()
        game.wait_for_url("**/games/ironfall-frontier/index.html*")
        return game

    def step(frames, until=""):
        game.evaluate("([n, s]) => playFrames(n, s)", [frames, until])

    def move(key, frames):
        page.keyboard.down(key)
        try:
            step(frames)
        finally:
            page.keyboard.up(key)

    def hud():
        return game.locator("#hud").inner_text()

    def use():
        move("e", 1)
        step(1)

    def capture(name):
        (CAPTURE / (name + ".png")).write_bytes(game.locator("#view").screenshot())

    def stored(key, default="{}"):
        return page.evaluate("([k,d])=>JSON.parse(localStorage.getItem(k)||d)", [key, default])

    def enter():
        game.locator("#start").click(force=True)
        step(1)
        assert "HAVEN OUTPOST" in hud()

    def depart():
        move("s" if region == "ashwood" else "w", 20 if region == "ashwood" else 72)
        assert "depart for " + ("Ashwood" if region == "ashwood" else "Foundry") in hud(), hud()
        move("e", 1)
        game.evaluate("window.activeFrames = 0")
        step(1)

    event = region + "-extracted"
    key = "ironfall-frontier:" + event
    try:
        page.goto(BASE.rstrip("/") + "/?q=Ironfall+Frontier")
        page.locator('#gameGrid a[aria-label="Play Ironfall Frontier"]').click()
        page.wait_for_url("**/game.html?id=ironfall-frontier")
        game = frame_for_game()
        enter()
        assert not page.evaluate("earned.length") and not stored("wwg:events").get(key)
        depart()
        assert game.locator("#view").evaluate("(c)=>!!c.getContext('webgl')")
        page.keyboard.press("Escape")
        assert game.locator("#heading").inner_text() == "Expedition paused"
        step(40)
        page.keyboard.press("Escape")
        if region == "ashwood":
            assert "RELAYS 0/2" in hud()
            capture("ashwood-arrival")
            page.keyboard.down("Space")
            move("w", 36)
            use()
            assert "CACHE RECOVERED" in hud()
            move("a", 40)
            move("w", 28)
            assert "RELAYS 1/2" in hud()
            move("s", 16)
            move("d", 80)
            move("w", 32)
            assert "RELAYS 2/2" in hud()
            move("s", 32)
            move("a", 40)
            move("w", 48)
            capture("ashwood-station")
            use()
            assert "RETURN SOUTH" in hud()
            move("s", 104)
        else:
            bearing = game.locator("#survey-bearing")
            destination = game.locator("#survey-target")
            assert game.locator("#survey-course").is_visible(), "Foundry course must be visible"
            assert destination.inner_text().startswith("Maintenance console · "), destination.inner_text()
            initial_arrow = bearing.inner_text()
            initial_direction = bearing.get_attribute("aria-label")
            canvas = game.locator("#view").bounding_box()
            cx, cy = canvas["x"] + canvas["width"] * .6, canvas["y"] + canvas["height"] * .65
            page.mouse.move(cx, cy)
            page.mouse.down()
            page.mouse.move(cx + 175, cy)
            step(1)
            assert bearing.inner_text() != initial_arrow
            assert bearing.get_attribute("aria-label") != initial_direction
            page.mouse.move(cx, cy)
            page.mouse.up()
            step(1)
            assert bearing.inner_text() == initial_arrow

            # Lose one unarmed expedition deliberately, and confirm retry grants no credit.
            move("d", 36)
            step(460)
            assert game.locator("#heading").inner_text() == "Signal lost", hud()
            assert not page.evaluate("earned.length") and not stored("wwg:events").get(key)
            enter()
            depart()
            page.keyboard.down("Space")
            move("d", 36)
            step(24)
            move("a", 36)
            assert "CORES 1/3" in hud()
            move("w", 68)
            use()
            assert destination.inner_text().startswith("Gate opening · wait · "), destination.inner_text()
            step(16)
            assert "DISABLE SENTINEL" in hud()
            assert destination.inner_text().startswith("Guarded Sentinel · "), destination.inner_text()
            for i in range(5):
                step(120, "SWEEP · LEAVE MARKED SECTOR")
                if "DISABLE SENTINEL" not in hud():
                    break
                assert "SWEEP · LEAVE MARKED SECTOR" in hud(), hud()
                move("s", 16)
                step(6)
                move("w", 16)
                step(20)
            assert "RECOVER CORES" in hud(), hud()
            assert destination.inner_text().startswith("Reactor core · "), destination.inner_text()
            move("w", 22)
            move("a", 40)
            assert "CORES 2/3" in hud(), hud()
            move("d", 68)
            move("w", 6)
            move("d", 20)
            assert "CORES 3/3" in hud(), hud()
            assert destination.inner_text().startswith("South extraction · "), destination.inner_text()
            move("a", 20)
            move("s", 6)
            move("a", 28)
            move("s", 100)
        page.keyboard.up("Space")
        expected_heading = "Ashwood survey complete" if region == "ashwood" else "Foundry recovered"
        assert game.locator("#heading").inner_text() == expected_heading, hud()
        message = game.locator("#message").inner_text()
        assert "Banked" in message
        reported_seconds = int(re.search(r"Expedition time (\d+) seconds", message).group(1))
        step(4)
        # Read the event from the parent frame and check the shell's own persistence.
        events = page.evaluate("earned")
        assert len(events) == 1, f"{expected_heading} with {events} earned catalog events"
        result = events[0]
        assert result["event"] == event and stored("wwg:events").get(key) == 1
        assert page.evaluate("k=>WWG_EVENT_RULES.isMilestoneKey(k)", key)
        assert page.evaluate("k=>WWG_EVENT_RULES.isCompletionKey(k)", key) == (region == "ashwood")
        duration = result["duration"]
        assert reported_seconds <= duration <= reported_seconds + 1
        assert duration == round(duration, 1)
        assert abs(duration - game.evaluate("activeFrames / 20")) <= .051, (duration, game.evaluate("activeFrames"))
        history = stored("wwg:run-history", "[]")
        if region == "ashwood":
            assert result["score"] == duration and len(history) == 1
            assert history[0]["score"] == history[0]["duration"] == duration
            assert history[0]["event"] == event and stored("wwg:scores")["ironfall-frontier"] == duration
            assert "lower is better" in page.locator("#localBest").inner_text()
            profile = stored("theplayingclub.ironfall.profile.v1")
            assert profile["ashwoodExpeditions"] == 1 and profile["ashwoodRecord"] is True
            assert profile["salvage"] == 4 and profile["expeditions"] == 7
        else:
            assert "score" not in result and not history and "ironfall-frontier" not in stored("wwg:scores")
        page.reload()
        game = frame_for_game()
        enter()
        if region == "ashwood":
            assert "BANKED SALVAGE 4" in hud()
        assert stored("wwg:events")[key] == 1 and not page.evaluate("earned.length")
        page.goto(BASE.rstrip("/") + "/?q=Ironfall+Frontier")
        page.locator("#statusFilter").select_option("Cleared")
        assert page.locator('#gameGrid [data-id="ironfall-frontier"]').count() == (1 if region == "ashwood" else 0)
        assert not errors, errors
        print("PASS", region, "catalog extraction, active seconds", duration, "and reload", flush=True)
    finally:
        context.close()


with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=os.environ.get("CHROME_BIN"),
        headless=True,
        args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
    )
    try:
        if len(sys.argv) > 1:
            if 'foundry' in sys.argv[1:]:
                keyboard_alias_ownership(browser)
            for mission in sys.argv[1:]:
                assert mission in ("foundry", "ashwood")
                catalog_extraction(browser, mission)
            sys.exit(0)
        keyboard_alias_ownership(browser)
        run(browser, False)
        run(browser, True)
        faction_fixture(browser,'restore','relay','Relay resonator',100)
        faction_fixture(browser,'dismantle','guild','Guild runner',85)
        catalog_extraction(browser, "foundry")
        catalog_extraction(browser, "ashwood")
    finally:
        browser.close()
