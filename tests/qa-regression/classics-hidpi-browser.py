"""HiDPI cohort: actual source canvas, logical pointer placement and low-tier toggle."""
import argparse
import os
from playwright.sync_api import sync_playwright, expect

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',required=True);args=p.parse_args()
    ids=['mosaic-drop','lantern-labyrinth','ion-outpost','sproutbound','merge-foundry']
    with sync_playwright() as pw:
        with pw.chromium.launch(executable_path=os.environ.get('CHROME_BIN'),headless=True) as browser:
            for view,dpr,mobile in [({'width':1280,'height':800},2,False),({'width':390,'height':844},3,True)]:
                for slug in ids:
                    ctx=browser.new_context(viewport=view,device_scale_factor=dpr,is_mobile=mobile,has_touch=mobile,service_workers='block')
                    page=ctx.new_page();page.set_default_timeout(6000);errors=[];page.on('pageerror',lambda err:errors.append(str(err)))
                    res=page.goto(args.base.rstrip('/')+'/games/'+slug+'/index.html',wait_until='load');assert res and res.ok
                    canvas=page.locator('canvas')
                    page.wait_for_function('document.querySelector("canvas").width>760')
                    dimensions=canvas.evaluate('el=>({w:el.width,h:el.height,a:el.getContext("2d").getTransform().a,d:el.getContext("2d").getTransform().d})')
                    assert dimensions['w']<=1520 and dimensions['h']<=920
                    assert abs(dimensions['a']-dimensions['w']/760)<.001 and abs(dimensions['d']-dimensions['h']/460)<.001
                    (page.locator('#start').tap if mobile else page.locator('#start').click)()
                    expect(page.locator('#start')).to_be_hidden()
                    if slug=='mosaic-drop':
                        bounding=canvas.bounding_box()
                        scale=min(bounding['width']/760,bounding['height']/460)
                        x=bounding['x']+(bounding['width']-760*scale)/2+48*scale
                        y=bounding['y']+(bounding['height']-460*scale)/2+62*scale
                        canvas.scroll_into_view_if_needed()
                        bounding=canvas.bounding_box()
                        scale=min(bounding['width']/760,bounding['height']/460)
                        x=bounding['x']+(bounding['width']-760*scale)/2+48*scale
                        y=bounding['y']+(bounding['height']-460*scale)/2+62*scale
                        if mobile:page.touchscreen.tap(x,y)
                        else:page.mouse.click(x,y)
                        page.wait_for_function('document.querySelector("#info").textContent.match(/Score ([1-9]\\d*)/)')
                    else:
                        if mobile:
                            control=page.locator('[data-action]').first
                            control.tap()
                        else:
                            canvas.focus();page.keyboard.press('ArrowRight')
                    page.locator('#pause').click()
                    expect(page.locator('#pause')).to_have_text('Resume')
                    hud=page.locator('#info').inner_text()
                    page.locator('#graphicsQuality').click()
                    expect(page.locator('#graphicsQuality')).to_have_text('Graphics: Classic')
                    page.wait_for_function('document.querySelector("canvas").width===760 && document.querySelector("canvas").height===460')
                    expect(page.locator('#info')).to_have_text(hud)
                    page.locator('#graphicsQuality').click()
                    page.wait_for_function('document.querySelector("canvas").width>760')
                    expect(page.locator('#pause')).to_have_text('Resume')
                    assert not errors,errors
                    print('PASS',slug,view,'DPR',dpr,dimensions,flush=True)
                    ctx.close()
if __name__=='__main__':main()
