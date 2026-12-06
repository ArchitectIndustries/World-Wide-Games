"""Real keyboard, touch and pointer verification of both Cipher Court dockets."""
import os
import re
from playwright.sync_api import sync_playwright, expect

BASE=os.getenv('TPC_TEST_BASE','http://127.0.0.1:8765').rstrip('/')
CULPRITS=['Mira Voss','Pax Neri','Niko Vale','Yara Quill','Ira Sable','Uma Finch',
          'Ari Tern','Rin Oriel','Tala Merin','Daro Wynn','Nera Kest','Kest Lumen']

def run(browser,mobile):
    ctx=browser.new_context(viewport={'width':390,'height':844} if mobile else {'width':1280,'height':800},
                            is_mobile=mobile,has_touch=mobile,service_workers='block')
    p=ctx.new_page()
    errors=[]
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.on('response',lambda r: errors.append(f'HTTP {r.status}: {r.url}') if r.status>=400 and r.request.resource_type in ('document','script','stylesheet') else None)
    p.add_init_script("""window.received=[];window.addEventListener('message',e=>{if(e.source===window&&e.data?.game==='cipher-court'&&e.data?.type==='wwg:game-event')window.received.push(e.data);});""")
    try:
        response=p.goto(BASE+'/games/cipher-court/index.html',wait_until='load',timeout=30000)
        assert response and response.ok
        expect(p.locator('#caseNo')).to_have_text('1/4')
        def click(selector):
            el=p.locator(selector)
            if mobile: el.tap()
            else: el.click()
        # Wrong first case accusation must consume a strike; restart clears it.
        wrong=p.locator('.suspect').filter(has_not_text='Mira Voss').first
        wrong.click()
        click('#accuse')
        expect(p.locator('#strikes')).to_have_text('1')
        click('#restart')
        expect(p.locator('#strikes')).to_have_text('0')
        # Native keyboard focus remains available; repeated reveal cannot remove all evidence.
        for mode,n in [('classic',4),('extended',12)]:
            p.locator('#docket').select_option(mode)
            click('#restart')
            expect(p.locator('#caseNo')).to_have_text('1/'+str(n))
            for i in range(n):
                expect(p.locator('#caseNo')).to_have_text(f'{i+1}/{n}')
                expect(p.locator('.suspect')).to_have_count(4 if i<4 else 5 if i<8 else 6)
                name=CULPRITS[i]
                target=p.locator('.suspect[data-name="'+name+'"]')
                if mobile:target.tap()
                else:
                    index=target.get_attribute('data-index')
                    target.focus()
                    p.keyboard.press('Digit'+str(int(index)+1))
                if 'Evidence sufficient' not in p.locator('#evidenceState').inner_text():
                    points=p.locator('#score').inner_text()
                    click('#accuse')
                    expect(p.locator('#message')).to_contain_text('not yet conclusive')
                    expect(p.locator('#caseNo')).to_have_text(f'{i+1}/{n}')
                    expect(p.locator('#score')).to_have_text(points)
                    expect(p.locator('#strikes')).to_have_text('0')
                    while 'Evidence sufficient' not in p.locator('#evidenceState').inner_text():
                        click('#reveal')
                click('#accuse')
                if i<n-1:expect(p.locator('#caseNo')).to_have_text(f'{i+2}/{n}')
            expect(p.locator('#message')).to_contain_text(f'All {n} cases completed')
            p.wait_for_function('(n)=>received.length===n',arg=1 if mode=='classic' else 2)
            earned=p.evaluate('received.at(-1)')
            assert earned['event']=='docket-solved' and earned['meta']['cases']==n and earned['meta']['strikes']==0
            if mode=='classic':assert earned['score']>0
            else:assert 'score' not in earned and earned['meta']['attemptValue']>0
            expect(p.locator('#accuse')).to_be_disabled()
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+2'), 'horizontal overflow'
            print('PASS',mode,n,'cases','mobile touch' if mobile else 'desktop keyboard',flush=True)
        click('#restart')
        expect(p.locator('#caseNo')).to_have_text('1/12')
        for strike in range(4):
            p.locator('.suspect').filter(has_not_text='Mira Voss').first.click()
            click('#accuse')
        p.wait_for_function('received.length===3')
        event=p.evaluate('received.at(-1)')
        assert event['event']=='docket-failed' and 'score' not in event
        assert not errors,errors
        print('PASS failure and restart','mobile' if mobile else 'desktop',flush=True)
    finally:
        ctx.close()

with sync_playwright() as pw:
    with pw.chromium.launch(headless=True,executable_path=os.getenv('CHROME_BIN')) as browser:
        run(browser,False)
        run(browser,True)
