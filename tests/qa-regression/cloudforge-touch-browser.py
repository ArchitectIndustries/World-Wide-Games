"""Actual Chromium input acceptance; read-only state assertions, explicit capture fault injection."""
import os
from playwright.sync_api import sync_playwright

URL=os.environ.get("CLOUDFORGE_BASE","http://127.0.0.1:8765").rstrip("/")+"/games/cloudforge-pinball/index.html"
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get("CHROME_BIN"),headless=True)
    context=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1)
    page=context.new_page()
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.on("response",lambda r:errors.append("HTTP "+str(r.status)+" "+r.url) if r.status>=400 and not r.url.endswith("/favicon.ico") else None)
    cdp=context.new_cdp_session(page)
    def wait(js):
        page.wait_for_function(js,timeout=15000)
    def point(selector,id):
        b=page.locator(selector).bounding_box()
        assert b,selector
        return {"id":id,"x":b["x"]+b["width"]/2,"y":b["y"]+b["height"]/2}
    def send(kind,points=()):
        cdp.send("Input.dispatchTouchEvent",{"type":kind,"touchPoints":list(points)})
    try:
        page.goto(URL,wait_until="load")
        wait("()=>typeof pointerFlippers!=='undefined'&&!focusPaused")
        page.locator("#launch").tap()
        assert page.locator("#balls").inner_text()=="2"
        wait("()=>Number(document.getElementById('score').textContent)>0")
        left_point=point("#left",1)
        right_point=point("#right",2)
        send("touchStart",[left_point])
        wait("()=>left&&!right&&pointerFlippers.left.size===1")
        send("touchStart",[left_point,right_point])
        wait("()=>left&&right&&pointerFlippers.right.size===1")
        send("touchEnd")
        wait("()=>!left&&!right&&pointerFlippers.left.size===0&&pointerFlippers.right.size===0")
        # Deliberately simulate an unsupported/failed capture API on one element.
        page.evaluate("()=>{const b=document.getElementById('left');b.setPointerCapture=()=>{throw new DOMException('QA capture fault','NotFoundError')}}")
        send("touchStart",[point("#left",3)])
        wait("()=>!left&&pointerFlippers.left.size===0")
        send("touchEnd")
        page.evaluate("()=>delete document.getElementById('left').setPointerCapture")
        send("touchStart",[point("#left",4)])
        wait("()=>left&&pointerFlippers.left.size===1")
        send("touchEnd")
        wait("()=>!left")
        page.keyboard.down("ArrowLeft")
        wait("()=>left")
        send("touchStart",[point("#right",5)])
        wait("()=>left&&right")
        send("touchEnd")
        wait("()=>left&&!right")
        page.keyboard.up("ArrowLeft")
        wait("()=>!left&&!right")
        page.keyboard.press("r")
        wait("()=>document.getElementById('balls').textContent==='3'&&document.getElementById('score').textContent==='0'")
        assert not errors,errors
        print("PASS Cloudforge actual emulated touch: serve/score, independent flippers, injected capture failure/recovery, keyboard ownership, reset",flush=True)
    finally:
        context.close()
        browser.close()
