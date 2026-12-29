"""Actual catalog-wrapper smoke for both new original classics."""
import argparse
import os
from playwright.sync_api import sync_playwright, expect

def activate(locator, mobile):
    if mobile:
        locator.tap()
    else:
        locator.click()

def flyer(page, mobile):
    game=page.frame_locator('#gameFrame')
    expect(game.get_by_role('heading',name='Kestrel Passage')).to_be_visible()
    expect(game.locator('#mode')).to_have_text('Ready')
    activate(game.locator('#lift'),mobile)
    expect(game.locator('#mode')).to_have_text('Flying')
    activate(game.locator('#pause'),mobile)
    expect(game.locator('#mode')).to_have_text('Paused')
    page.wait_for_timeout(900)
    expect(game.locator('#mode')).to_have_text('Paused')
    activate(game.locator('#pause'),mobile)
    expect(game.locator('#mode')).to_have_text('Flying')
    expect(game.locator('#mode')).to_have_text('Landed',timeout=5000)
    expect(game.locator('#status')).to_contain_text('Flight ended')
    expect(game.locator('#score')).to_have_text('0')
    activate(game.locator('#restart'),mobile)
    expect(game.locator('#mode')).to_have_text('Ready')
    if mobile:
        activate(game.locator('#sky'),mobile)
    else:
        game.locator('#sky').focus()
        page.keyboard.press('Space')
    expect(game.locator('#mode')).to_have_text('Flying')

def prism(page,mobile):
    game=page.frame_locator('#gameFrame')
    expect(game.get_by_role('heading',name='Prism Exchange')).to_be_visible()
    cells=game.locator('.gem')
    expect(cells).to_have_count(64)
    expect(game.locator('#moves')).to_have_text('24')
    activate(cells.nth(0),mobile)
    expect(cells.nth(0)).to_have_attribute('aria-pressed','true')
    activate(cells.nth(0),mobile)
    expect(cells.nth(0)).to_have_attribute('aria-pressed','false')
    if mobile:
        game.locator('#hint').tap()
    else:
        game.locator('#hint').focus()
        page.keyboard.press('Space')
        expect(game.locator('#hint')).to_be_focused()
    expect(game.locator('#moves')).to_have_text('24')
    expect(game.locator('#score')).to_have_text('0')
    hinted=game.locator('.gem[data-hint="true"]')
    expect(hinted).to_have_count(2)
    indices=hinted.evaluate_all('els => els.map(el=>Number(el.dataset.index))')
    for i in indices:
        label=cells.nth(i).get_attribute('aria-label')
        assert label.endswith(', suggested move')
        expect(game.locator('#status')).to_contain_text(label.removesuffix(', suggested move'))
    activate(cells.nth(indices[0]),mobile)
    activate(cells.nth(indices[1]),mobile)
    expect(game.locator('#moves')).to_have_text('23')
    assert int(game.locator('#score').inner_text())>=30
    activate(game.locator('#pause'),mobile)
    expect(cells.nth(0)).to_be_disabled()
    activate(game.locator('#pause'),mobile)
    expect(cells.nth(0)).to_be_enabled()
    if not mobile:
        cells.nth(0).focus()
        page.keyboard.press('ArrowRight')
        expect(cells.nth(1)).to_be_focused()
        page.keyboard.press('Space')
        expect(cells.nth(1)).to_have_attribute('aria-pressed','true')
        page.keyboard.press('Escape')
        expect(cells.nth(1)).to_have_attribute('aria-pressed','false')
    activate(game.locator('#restart'),mobile)
    expect(game.locator('#moves')).to_have_text('24')
    expect(game.locator('#score')).to_have_text('0')

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',required=True);args=p.parse_args()
    with sync_playwright() as pw:
        with pw.chromium.launch(executable_path=os.environ.get('CHROME_BIN'),headless=True) as browser:
            for mobile,viewport in [(False,{'width':1280,'height':800}),(True,{'width':390,'height':844})]:
                for slug,play in [('kestrel-passage',flyer),('prism-exchange',prism)]:
                    ctx=browser.new_context(viewport=viewport,is_mobile=mobile,has_touch=mobile,service_workers='block')
                    page=ctx.new_page();page.set_default_timeout(8000);errors=[]
                    page.on('pageerror',lambda err: errors.append(str(err)))
                    response=page.goto(args.base.rstrip('/')+'/game.html?id='+slug,wait_until='load')
                    assert response and response.ok
                    play(page,mobile)
                    assert not errors,errors
                    print('PASS',slug,viewport,flush=True)
                    ctx.close()
if __name__=='__main__':main()
