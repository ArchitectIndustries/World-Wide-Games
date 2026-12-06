"""Built Convergence arena integration smoke using actual Blender GLBs and real inputs."""
import os
from playwright.sync_api import sync_playwright, expect
BASE=os.getenv("TPC_TEST_BASE","http://127.0.0.1:8765").rstrip("/")
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,executable_path=os.getenv("CHROME_BIN"),args=["--enable-unsafe-swiftshader","--use-angle=swiftshader"])
    ctx=browser.new_context(viewport={"width":1000,"height":720},service_workers="block",reduced_motion="reduce")
    p=ctx.new_page()
    errors=[]; assets=set()
    p.on("pageerror",lambda e:errors.append(str(e)))
    p.on("response",lambda r:assets.add(r.url.split("/")[-1]) if r.ok and r.url.endswith(".glb") else None)
    p.goto(BASE+"/games/nexus-fighters/arena.html",wait_until="domcontentloaded")
    expect(p.locator("#loadStatus")).to_have_text("Ready.",timeout=60000)
    assert len(assets)==4,assets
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
    p.locator("#start").click()
    expect(p.locator("#game")).to_be_visible()
    expect(p.locator("#roundLbl")).to_have_text("TRAINING GROUNDS",timeout=30000)
    assert not errors,errors
    print("PASS Convergence: four GLBs, training movement, pause/resume and fresh round",flush=True)
    ctx.close()
    browser.close()
