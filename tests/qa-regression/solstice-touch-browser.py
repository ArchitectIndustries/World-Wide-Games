"""Real Chromium multi-touch dispatch and pointer-capture fault injection.
No game state mutation; one explicit browser capture release exercises lostpointercapture.
Emulated touchscreen, not physical device or complete campaign.
"""
import os
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=os.environ.get("CHROME_BIN"), headless=True,
        args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
    )
    context = browser.new_context(viewport={"width": 390, "height": 844},
                                  is_mobile=True, has_touch=True, device_scale_factor=1,
                                  reduced_motion="reduce")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("response", lambda r: errors.append(f"HTTP {r.status}: {r.url}") if r.status >= 400 and not r.url.endswith("/favicon.ico") else None)
    # Observe native pointer IDs; Chromium CDP touch IDs and DOM pointer IDs differ.
    page.add_init_script("""window.qaTouchIds={}; window.qaCaptureEvents=[]; for(const type of ['gotpointercapture','lostpointercapture','pointercancel','pointerup']) document.addEventListener(type,e=>{window.qaCaptureEvents.push({type,id:e.pointerId,target:e.target.id});},true); document.addEventListener('pointerdown',e=>{
      const owner=e.target.closest('#stick,#touchPulse,#touchSprint,#world');
      if(owner)window.qaTouchIds[owner.id]=e.pointerId;
    },true);""")
    cdp = context.new_cdp_session(page)
    def point(selector, id, x_fraction=.5, y_fraction=.5):
        b = page.locator(selector).bounding_box()
        assert b, selector
        return {"id": id, "x": b["x"]+b["width"]*x_fraction, "y": b["y"]+b["height"]*y_fraction}
    def send(kind, points=()):
        cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": list(points)})
    def wait(js):
        page.wait_for_function(js, timeout=15000)
    try:
        page.goto(os.environ.get("SOLSTICE_BASE","http://127.0.0.1:8765").rstrip("/")+
                  "/games/solstice-wilds/index.html?seed=qa-touch&muted=1&motion=reduce", wait_until="load")
        page.locator("#startButton").click(timeout=30000)
        wait("()=>document.getElementById('menu').hidden && !document.getElementById('touchControls').hidden")
        stick=point("#stick", 1, .5, .18)
        pulse=point("#touchPulse", 2)
        send("touchStart", [stick])
        wait("()=>document.getElementById('stickThumb').style.transform !== ''")
        send("touchStart", [stick, pulse])
        wait("()=>document.getElementById('touchPulse').classList.contains('active')")
        assert page.locator("#stickThumb").evaluate("(e)=>e.style.transform !== ''")
        assert page.locator("#touchPulse").evaluate("(e)=>e.hasPointerCapture(window.qaTouchIds.touchPulse)")
        # Commit pending implicit/explicit capture with actual movement first.
        # A sub-threshold 2px movement can be coalesced by Chromium and never
        # process a pending capture transition. Observe native events explicitly.
        pulse["x"] -= 18
        send("touchMove", [stick, pulse])
        wait("()=>window.qaCaptureEvents.some(e=>e.type==='gotpointercapture'&&e.id===window.qaTouchIds.touchPulse)")
        page.locator("#touchPulse").evaluate("(e)=>e.releasePointerCapture(window.qaTouchIds.touchPulse)")
        pulse["x"] += 30
        send("touchMove", [stick, pulse])
        wait("()=>window.qaCaptureEvents.some(e=>e.type==='lostpointercapture'&&e.id===window.qaTouchIds.touchPulse)")
        wait("()=>!document.getElementById('touchPulse').classList.contains('active')")
        assert page.locator("#stickThumb").evaluate("(e)=>e.style.transform !== ''")
        send("touchEnd")
        wait("()=>document.getElementById('stickThumb').style.transform === ''")
        # Both action buttons can be independently held and are cleared on release.
        sprint=point("#touchSprint",3)
        pulse=point("#touchPulse",4)
        send("touchStart", [sprint])
        send("touchStart", [sprint,pulse])
        wait("()=>['touchSprint','touchPulse'].every(id=>document.getElementById(id).classList.contains('active'))")
        send("touchEnd")
        wait("()=>['touchSprint','touchPulse'].every(id=>!document.getElementById(id).classList.contains('active'))")
        page.locator("#pauseButton").click()
        assert page.locator("#pauseMenu").is_visible()
        page.locator("#resumeButton").click()
        wait("()=>document.getElementById('pauseMenu').hidden && !document.getElementById('touchControls').hidden")
        assert not errors, errors
        print("PASS emulated mobile: simultaneous joystick/pulse, isolated native capture loss, dual action release, pause/resume; no state mutation", flush=True)
    except Exception:
        print('Native capture event trace:', page.evaluate('window.qaCaptureEvents'), flush=True)
        print('Browser errors:', errors, flush=True)
        raise
    finally:
        context.close()
        browser.close()
