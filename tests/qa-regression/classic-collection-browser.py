"""Built-catalog smoke for the nine earlier Classic Arcade games.
Nexus has dedicated coverage in catalog-browser.py. Not full playthroughs.
"""
import os
import re
from playwright.sync_api import sync_playwright, expect

BASE=os.getenv('TPC_TEST_BASE','http://127.0.0.1:8765').rstrip('/')
CLASSICS=('mosaic-drop','lantern-labyrinth','ion-outpost','sproutbound',
          'merge-foundry','number-sanctuary','crossway-rush','blast-borough','steel-rebellion')
ALL=(*CLASSICS,'nexus-fighters','velocity-wilds','royal-tactics','kestrel-passage','prism-exchange')
VIEWS=((False,{'width':1280,'height':800}),(True,{'width':390,'height':844}))

def discover(browser):
    with browser.new_context(service_workers='block',viewport=VIEWS[0][1]) as ctx:
        p=ctx.new_page()
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        response=p.goto(BASE+'/',wait_until='load',timeout=30000)
        assert response and response.ok
        receipt_response=p.request.get(BASE+'/release.json')
        assert receipt_response.ok
        receipt=receipt_response.json()
        all_cards=p.locator('#gameGrid .game-card')
        expect(all_cards).to_have_count(receipt['catalogCount'],timeout=15000)
        assert set(all_cards.evaluate_all('(els)=>els.map(e=>e.dataset.id)'))=={g['id'] for g in receipt['games']}
        p.locator('#collectionFilter').select_option('Classic Arcade')
        cards=p.locator('#gameGrid .game-card')
        expect(cards).to_have_count(14)
        assert set(cards.evaluate_all('(els)=>els.map(e=>e.dataset.id)'))==set(ALL)
        p.locator('#collectionFilter').select_option('All')
        for title,id in [('Ironfall Frontier','ironfall-frontier'),('Quiet Protocol','quiet-protocol'),('Space Pirate','space-pirate')]:
            p.locator('#searchInput').fill(title)
            expect(p.locator('#gameGrid .game-card[data-id="'+id+'"]')).to_have_count(1)
        assert not errors,errors
        print('PASS discovery:',receipt['catalogCount'],'games, fourteen classics, Ironfall, Ghostline and Space Pirate',flush=True)

def play(browser,id,mobile,viewport):
    with browser.new_context(viewport=viewport,is_mobile=mobile,has_touch=mobile,service_workers='block') as ctx:
        p=ctx.new_page()
        p.set_default_timeout(12000)
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('response',lambda r:errors.append(f'HTTP {r.status}: {r.url}') if r.status>=400 and r.request.resource_type in ('document','script','stylesheet','image','font') else None)
        response=p.goto(BASE+'/games/'+id+'/index.html',wait_until='load',timeout=30000)
        assert response and response.ok
        start,pause=p.locator('#start'),p.locator('#pause')
        expect(p.locator('body')).to_have_attribute('data-game',id)
        expect(start).to_be_visible()
        expect(pause).to_be_disabled()
        p.locator('#mute').click()
        start.click()
        expect(pause).to_have_text('Pause')
        if id=='number-sanctuary':
            expect(p.locator('#board .cell')).to_have_count(81)
            cell=p.locator('#board .cell:not(.given)').first
            cell.click()
            p.get_by_role('button',name='Enter 1',exact=True).click()
            expect(cell).to_have_text('1')
            p.locator('#undo').click()
            expect(cell).to_have_text('')
            p.locator('#hint').click()
            expect(p.locator('#stats')).to_contain_text('Hints 1/3')
        elif id=='crossway-rush':
            expect(p.locator('#board .player')).to_have_count(1)
            p.locator('[data-move="1,0"]').click()
            expect(p.locator('#board .player')).to_have_attribute('aria-label','Courier, row 9, column 6')
        else:
            cv=p.locator('canvas')
            expect(cv).to_be_visible()
            box=cv.bounding_box()
            assert box and box['width']>100 and box['height']>80,box
            p.wait_for_function("()=>{const c=document.querySelector('canvas');return c&&c.getContext('2d').getImageData(10,10,1,1).data[3]>0;}")
            if id=='mosaic-drop':
                if mobile:p.locator('[data-action="action"]').tap()
                else:
                    cv.focus()
                    p.keyboard.press('Space')
                expect(p.locator('#info')).to_have_text(re.compile(r'Score [1-9]\d*'))
            elif id=='blast-borough':
                if mobile:p.locator('[data-action="bomb"]').tap()
                else:
                    cv.focus()
                    p.keyboard.press('Space')
                expect(p.locator('#info')).to_contain_text('Charges 1/')
            elif id=='merge-foundry':
                before=cv.evaluate('c=>c.toDataURL()')
                for action,key in [('left','ArrowLeft'),('down','ArrowDown'),('right','ArrowRight')]:
                    if mobile:p.locator('[data-action="'+action+'"]').tap()
                    else:
                        cv.focus()
                        p.keyboard.press(key)
                p.wait_for_timeout(120)
                assert cv.evaluate('c=>c.toDataURL()')!=before,'tile board did not respond'
            else:
                action={'lantern-labyrinth':'right','ion-outpost':'up','sproutbound':'action','steel-rebellion':'jump'}[id]
                key={'lantern-labyrinth':'ArrowRight','ion-outpost':'ArrowUp','sproutbound':'Space','steel-rebellion':'k'}[id]
                if mobile:p.locator('[data-action="'+action+'"]').tap()
                else:
                    cv.focus()
                    p.keyboard.down(key)
                    p.wait_for_timeout(200)
                    p.keyboard.up(key)
                expect(p.locator('#info')).to_contain_text('Score')
        pause.click()
        expect(pause).to_have_text('Resume')
        pause.click()
        expect(pause).to_have_text('Pause')
        p.locator('#restart').click()
        expect(start).to_be_visible()
        expect(pause).to_be_disabled()
        start.click()
        expect(pause).to_have_text('Pause')
        assert not errors,errors
        print('PASS',id,'mobile' if mobile else 'desktop','launch/input/pause/restart',flush=True)


def velocity(browser,mobile,viewport):
    with browser.new_context(viewport=viewport,is_mobile=mobile,has_touch=mobile,service_workers='block') as ctx:
        p=ctx.new_page()
        p.set_default_timeout(10000)
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        response=p.goto(BASE+'/games/velocity-wilds/index.html',wait_until='load')
        assert response and response.ok
        expect(p.locator('#level option')).to_have_count(5)
        expect(p.locator('#level option:disabled')).to_have_count(4)
        p.locator('#mute').click()
        p.locator('#start').click()
        expect(p.locator('#pause')).to_have_text('Pause')
        if mobile:
            button=p.locator('[data-action="right"]')
            button.scroll_into_view_if_needed()
            b=button.bounding_box()
            assert b
            p.mouse.move(b['x']+b['width']/2,b['y']+b['height']/2)
            p.mouse.down()
        else:
            p.keyboard.down('d')
        try:
            p.wait_for_function("()=>{const m=document.querySelector('#info').textContent.match(/Speed (\\d+)/);return m&&Number(m[1])>=40;}",timeout=4000)
        finally:
            if mobile:p.mouse.up()
            else:p.keyboard.up('d')
        p.locator('#pause').click()
        expect(p.locator('#pause')).to_have_text('Resume')
        snapshot=p.locator('#info').inner_text()
        p.wait_for_timeout(250)
        assert snapshot==p.locator('#info').inner_text(),'paused motion/time changed'
        p.locator('#pause').click()
        p.locator('#restart').click()
        expect(p.locator('#start')).to_be_visible()
        expect(p.locator('#pause')).to_be_disabled()
        assert not errors,errors
        print('PASS velocity-wilds', 'mobile pointer' if mobile else 'desktop',flush=True)


def royal(browser,mobile,viewport):
    with browser.new_context(viewport=viewport,is_mobile=mobile,has_touch=mobile,service_workers='block') as ctx:
        p=ctx.new_page()
        p.set_default_timeout(15000)
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        response=p.goto(BASE+'/games/royal-tactics/index.html',wait_until='load')
        assert response and response.ok
        p.locator('#mute').click()
        p.locator('#mode').select_option('local')
        p.locator('#start').click()
        expect(p.locator('#board .square')).to_have_count(64)
        def click(square):
            loc=p.locator('[data-square="'+square+'"]')
            if mobile:loc.tap()
            else:loc.click()
        def move(a,b):
            click(a)
            click(b)
        click('e2')
        expect(p.locator('[data-square="e4"]')).to_have_class(re.compile(r'legal'))
        click('e5')
        expect(p.locator('#history li')).to_have_count(0)
        for a,b in [('f2','f3'),('e7','e5'),('g2','g4'),('d8','h4')]:
            move(a,b)
        expect(p.locator('#status')).to_contain_text('Obsidian wins by checkmate')
        expect(p.locator('#history li').last).to_contain_text('Qh4#')
        p.locator('#flip').click()
        expect(p.locator('#board .square').first).to_have_attribute('data-square','h1')
        p.locator('#restart').click()
        p.locator('#mode').select_option('solo')
        p.locator('#difficulty').select_option('rookie')
        p.locator('#start').click()
        move('e2','e4')
        expect(p.locator('#history li').first.locator('span').last).not_to_have_text('—',timeout=15000)
        expect(p.locator('#status')).to_contain_text('Ivory to move')
        p.locator('#pause').click()
        expect(p.locator('#status')).to_contain_text('Paused')
        p.locator('#restart').click()
        expect(p.locator('#history li')).to_have_count(0)
        expect(p.locator('#start')).to_be_visible()
        assert not errors,errors
        print('PASS royal-tactics', 'mobile' if mobile else 'desktop',flush=True)

with sync_playwright() as pw:
    with pw.chromium.launch(headless=True,executable_path=os.getenv('CHROME_BIN')) as browser:
        discover(browser)
        for mobile,viewport in VIEWS:
            for id in CLASSICS:play(browser,id,mobile,viewport)
            velocity(browser,mobile,viewport)
            royal(browser,mobile,viewport)
