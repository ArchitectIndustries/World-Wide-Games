"""Interaction smoke, not a full campaign or release qualification. Python 3.10+."""
import argparse
import hashlib
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect


def hidden(page, selector):
    overlay = page.locator(selector)
    expect(overlay).to_be_hidden()
    assert overlay.bounding_box() is None, f'{selector} still has a layout box'
    assert overlay.evaluate('el => !el.contains(document.elementFromPoint(innerWidth/2, innerHeight/2))'), f'{selector} intercepts center'


# Lattice deliberately encloses game state in an IIFE. Observe the actual
# rendered ship instead of assuming a public mutable debug variable.
LATTICE_SHIP_X = """() => {
    const canvas = document.querySelector('#game');
    const ctx = canvas.getContext('2d');
    const w = canvas.width, h = canvas.height;
    const scale = Math.min(w / 960, h / 600);
    const top = Math.floor((h - 600 * scale) / 2 + 480 * scale);
    const bottom = Math.min(h, Math.ceil((h - 600 * scale) / 2 + 560 * scale));
    const pixels = ctx.getImageData(0, top, w, bottom - top).data;
    let sum = 0, count = 0;
    for (let i = 0; i < pixels.length; i += 4) {
        if (pixels[i] === 230 && pixels[i+1] === 251 && pixels[i+2] === 255 && pixels[i+3] === 255) {
            sum += (i / 4) % w;
            count++;
        }
    }
    return count >= 8 ? sum / count / (w / innerWidth) : null;
}"""


def lattice(page, mobile):
    expect(page.locator('#launchBtn')).to_be_visible()
    page.locator('#launchBtn').click()
    hidden(page, '#menu')
    expect(page.locator('#pauseBtn')).to_have_text('Pause')
    expect(page.locator('#hullHud')).to_have_text('4')
    page.wait_for_function(f'() => ({LATTICE_SHIP_X})() !== null', polling=100)
    x = page.evaluate(LATTICE_SHIP_X)
    if mobile:
        button = page.locator('[data-key="ArrowRight"]')
        expect(button).to_be_visible()
        # Real mouse hold on a touch-layout pointer control; not native touch hardware.
        box = button.bounding_box()
        page.mouse.move(box['x']+box['width']/2, box['y']+box['height']/2)
        page.mouse.down()
    else:
        page.keyboard.down('ArrowRight')
    try:
        page.wait_for_function(f'x => {{ const current = ({LATTICE_SHIP_X})(); return current !== null && current > x+3; }}', arg=x, timeout=3000, polling=100)
    finally:
        if mobile:
            page.mouse.up()
        else:
            page.keyboard.up('ArrowRight')
    page.locator('#pauseBtn').click()
    expect(page.locator('#resumeBtn')).to_be_visible()
    expect(page.locator('#pauseBtn')).to_have_text('Paused')
    paused_x = page.evaluate(LATTICE_SHIP_X)
    assert paused_x is not None
    page.keyboard.down('ArrowRight')
    page.wait_for_timeout(150)
    page.keyboard.up('ArrowRight')
    assert abs(page.evaluate(LATTICE_SHIP_X) - paused_x) < 1, 'ship moved while paused'
    page.locator('#resumeBtn').click()
    hidden(page, '#menu')
    expect(page.locator('#pauseBtn')).to_have_text('Pause')
    page.keyboard.press('r')
    hidden(page, '#menu')
    expect(page.locator('#hullHud')).to_have_text('4')
    expect(page.locator('#scoreHud')).to_have_text('0')
    page.wait_for_function(f'() => {{ const current = ({LATTICE_SHIP_X})(); return current !== null && Math.abs(current-innerWidth/2)<3; }}', polling=100)


def astral(page, mobile):
    expect(page.locator('#ov')).to_be_visible()
    page.locator('[data-s="0"]').click()
    hidden(page, '#ov')
    expect(page.locator('#active')).to_contain_text('Flarefin')
    page.locator('#guideBtn').click()
    expect(page.locator('#ov')).to_be_visible()
    x = page.evaluate('state.x')
    page.keyboard.down('ArrowRight')
    page.wait_for_timeout(150)
    page.keyboard.up('ArrowRight')
    assert page.evaluate('state.x') == x, 'movement through guide'
    page.locator('#next').click()
    hidden(page, '#ov')
    page.keyboard.down('ArrowRight')
    try:
        page.wait_for_function('x => state.x > x+3', arg=x, timeout=3000)
    finally:
        page.keyboard.up('ArrowRight')
    page.reload(wait_until='load')
    expect(page.locator('#active')).to_contain_text('Flarefin')
    hidden(page, '#ov')


def orbit(page, mobile):
    page.locator('#help').click()
    expect(page.locator('#ov')).to_be_visible()
    x = page.evaluate('player.x')
    page.keyboard.down('ArrowRight')
    page.wait_for_timeout(150)
    page.keyboard.up('ArrowRight')
    assert page.evaluate('player.x') == x, 'movement through guide'
    page.locator('#closeHelp').click()
    hidden(page, '#ov')
    page.keyboard.down('ArrowRight')
    try:
        page.wait_for_function('x => player.x > x+3', arg=x, timeout=3000)
    finally:
        page.keyboard.up('ArrowRight')
    page.keyboard.press('r')
    expect(page.locator('#hp')).to_have_text('3 / 3')
    expect(page.locator('#sec')).to_have_text('1 / 3')


def candidate_lattice(page, mobile):
    # Playwright's second down on an already-held key sets KeyboardEvent.repeat.
    # Keep R held while steering, then repeat R: the ship must not reset.
    page.keyboard.down('r')
    try:
        page.wait_for_function(f'() => {{ const x = ({LATTICE_SHIP_X})(); return x !== null && Math.abs(x-innerWidth/2)<3; }}', polling=100)
        page.keyboard.down('ArrowRight')
        try:
            page.wait_for_function(f'() => {{ const x = ({LATTICE_SHIP_X})(); return x !== null && x>innerWidth/2+15; }}', polling=100)
        finally:
            page.keyboard.up('ArrowRight')
        x = page.evaluate(LATTICE_SHIP_X)
        page.keyboard.down('r')
        page.wait_for_timeout(100)
        after = page.evaluate(LATTICE_SHIP_X)
        assert after is not None and abs(after-x)<3, 'held restart reset the displaced ship'
    finally:
        page.keyboard.up('r')
    page.keyboard.press('r')
    page.wait_for_function(f'() => {{ const x = ({LATTICE_SHIP_X})(); return x !== null && Math.abs(x-innerWidth/2)<3; }}', polling=100)


def candidate_astral_start(page):
    expect(page.locator('#ov')).to_be_visible()
    expect(page.locator('#next')).to_be_hidden()
    assert page.locator('.panel').evaluate('el => el.inert')
    assert page.locator('.touch').evaluate('el => el.inert')
    page.keyboard.press('Escape')
    expect(page.locator('#ov')).to_be_visible()
    assert page.evaluate('state.party.length') == 0


def candidate_astral_after(page, mobile):
    # Reload has already verified the starter. Open/close an informational
    # overlay, verify focus restoration, and hold the same key across it.
    page.locator('#guideBtn').click()
    expect(page.locator('#ov')).to_be_visible()
    assert page.locator('.panel').evaluate('el => el.inert')
    page.keyboard.down('ArrowRight')
    try:
        page.locator('#next').click()
        hidden(page, '#ov')
        assert page.evaluate("document.activeElement.id") == 'c'
        assert not page.locator('.panel').evaluate('el => el.inert')
        x = page.evaluate('state.x')
        page.keyboard.down('ArrowRight')
        page.wait_for_timeout(150)
        assert page.evaluate('state.x') == x, 'repeated key revived movement after modal'
    finally:
        page.keyboard.up('ArrowRight')
    page.keyboard.down('ArrowRight')
    try:
        page.wait_for_function('x => state.x > x+3', arg=x, timeout=3000)
    finally:
        page.keyboard.up('ArrowRight')


# Aurora is an ES module: observe the actual rendered paddle rings, not private
# controller state. Limit sampling to the horizontal test lanes, away from rails.
AURORA_PADDLE_X = """player => {
    const c = document.querySelector('#rink'), ctx = c.getContext('2d');
    const sx = c.width/600, sy = c.height/860;
    const x0 = Math.floor(85*sx), y0 = Math.floor((player === 0 ? 645 : 125)*sy);
    const w = Math.floor(430*sx), h = Math.floor(90*sy);
    const data = ctx.getImageData(x0,y0,w,h).data;
    let sum = 0, n = 0;
    for (let i=0; i<data.length; i+=4) {
        const [r,g,b] = [data[i],data[i+1],data[i+2]];
        const match = player === 0 ? r<140 && g>205 && b>180 : r>225 && g>105 && g<175 && b>95 && b<175;
        if (match) { sum += x0+(i/4)%w; n++; }
    }
    return n>=8 ? sum/n/sx : null;
}"""


def aurora_x(page, player):
    return page.evaluate(AURORA_PADDLE_X, player)


def aurora_wait_x(page, player, threshold, direction=1):
    page.wait_for_function(
        f'([player,threshold,direction]) => {{ const x=({AURORA_PADDLE_X})(player); return x!==null && direction*(x-threshold)>0; }}',
        arg=[player, threshold, direction], timeout=3000, polling=50)


def aurora(page, mobile):
    expect(page.locator('#start')).to_have_text('Start match')
    page.locator('input[value="local"]').check()
    page.locator('#start').click()
    hidden(page, '#overlay')
    expect(page.locator('#player-score')).to_have_text('0')
    expect(page.locator('#rival-score')).to_have_text('0')
    expect(page.locator('#player-name')).to_have_text('CYAN')
    for player, key in [(0, 'ArrowRight'), (1, 'a')]:
        page.wait_for_function(f'p => ({AURORA_PADDLE_X})(p)!==null', arg=player)
        x = aurora_x(page, player)
        direction = 1 if player == 0 else -1
        page.keyboard.down(key)
        try:
            aurora_wait_x(page, player, x+direction*20, direction)
        finally:
            page.keyboard.up(key)
    page.locator('#pause').click()
    expect(page.locator('#overlay')).to_be_visible()
    before = [aurora_x(page, i) for i in range(2)]
    scores = [page.locator(s).inner_text() for s in ('#player-score','#rival-score')]
    page.keyboard.down('ArrowRight')
    page.wait_for_timeout(160)
    page.keyboard.up('ArrowRight')
    assert all(a is not None and b is not None and abs(a-b)<2 for a,b in zip(before,[aurora_x(page,i) for i in range(2)])), 'paddle moved while paused'
    assert scores == [page.locator(s).inner_text() for s in ('#player-score','#rival-score')], 'score changed while paused'
    page.locator('#start').click()
    hidden(page, '#overlay')
    page.keyboard.press('r')
    expect(page.locator('#player-score')).to_have_text('0')
    expect(page.locator('#rival-score')).to_have_text('0')
    page.wait_for_function(f'() => [0,1].every(p => {{ const x=({AURORA_PADDLE_X})(p); return x!==null && Math.abs(x-300)<5; }})')
    # Native mouse pointer events, including in emulated narrow layout.
    box = page.locator('#rink').bounding_box()
    assert box is not None
    page.mouse.move(box['x']+box['width']*420/600, box['y']+box['height']*690/860)
    page.mouse.down()
    try:
        aurora_wait_x(page, 0, 330)
    finally:
        page.mouse.up()
    page.keyboard.press('r')
    hidden(page, '#overlay')


def candidate_aurora(page, mobile):
    # Restart leaves the original directional key physically held; repeating it
    # must not repopulate the cleared input. Check both players independently.
    for player, key in [(0, 'ArrowRight'), (1, 'd')]:
        page.keyboard.press('r')
        page.keyboard.down(key)
        try:
            aurora_wait_x(page, player, 320)
            page.keyboard.press('p')
            expect(page.locator('#overlay')).to_be_visible()
            page.locator('#start').click()
            hidden(page, '#overlay')
            before = aurora_x(page, player)
            assert before is not None
            page.keyboard.down(key)
            page.wait_for_timeout(180)
            after = aurora_x(page, player)
            assert after is not None and abs(after-before)<3, 'stale repeat revived movement after resume'
        finally:
            page.keyboard.up(key)
        # Fresh press must still work.
        page.keyboard.down(key)
        try:
            aurora_wait_x(page, player, before+12)
        finally:
            page.keyboard.up(key)
    page.keyboard.press('r')
    hidden(page, '#overlay')


def candidate_orbit(page, mobile):
    # Use ordinary keyboard events and read-only controller observations.
    # No fabricated terminal state; loss-to-retry remains a separate gate.
    page.keyboard.press('r')
    page.keyboard.down('p')
    try:
        assert page.evaluate('paused'), 'first pause did not suspend play'
        page.keyboard.down('p')
        assert page.evaluate('paused'), 'held pause toggled play'
    finally:
        page.keyboard.up('p')
    page.keyboard.press('p')
    assert not page.evaluate('paused'), 'fresh pause press did not resume'

    page.keyboard.down('r')
    try:
        page.keyboard.down('ArrowRight')
        try:
            page.wait_for_function('() => player.x > W/2+15', timeout=3000)
        finally:
            page.keyboard.up('ArrowRight')
        page.keyboard.down('r')
        assert page.evaluate('player.x > W/2+10'), 'held restart erased movement'
    finally:
        page.keyboard.up('r')
    page.keyboard.press('r')
    assert page.evaluate('Math.abs(player.x-W/2)<2'), 'fresh restart did not center ship'

    page.keyboard.down('ArrowRight')
    page.keyboard.down('Space')
    try:
        page.wait_for_function('() => player.x > W/2+8 && lastShot > 0', timeout=3000)
        page.keyboard.press('p')
        assert page.evaluate('paused && player.v === 0'), 'pause retained momentum'
        page.keyboard.press('p')
        assert not page.evaluate('paused'), 'resume failed'
        before = page.evaluate('({x:player.x,last:lastShot})')
        page.keyboard.down('ArrowRight')
        page.keyboard.down('Space')
        page.wait_for_timeout(180)
        after = page.evaluate('({x:player.x,last:lastShot,right:!!keys.right,fire:!!keys.primary})')
        assert abs(after['x']-before['x']) < 1 and not after['right'], 'stale repeat revived movement'
        assert after['last'] == before['last'] and not after['fire'], 'stale repeat revived firing'
    finally:
        page.keyboard.up('ArrowRight')
        page.keyboard.up('Space')
    page.keyboard.down('ArrowRight')
    page.keyboard.down('Space')
    try:
        page.wait_for_function('b => player.x > b.x+3 && lastShot > b.last', arg=before, timeout=3000)
    finally:
        page.keyboard.up('ArrowRight')
        page.keyboard.up('Space')
    page.keyboard.press('r')
    expect(page.locator('#hp')).to_have_text('3 / 3')
    expect(page.locator('#sec')).to_have_text('1 / 3')



# Read visible fighter armor pixels, rather than adding production test hooks.
NEXUS_X = """player => {
    const c = document.querySelector('#screen'), ctx = c.getContext('2d');
    const rgb = player === 0 ? [100,225,223] : [200,147,228];
    const x0 = 30, y0 = 270, w = 900, h = 170;
    const pixels = ctx.getImageData(x0,y0,w,h).data;
    let sum=0,n=0;
    for(let i=0;i<pixels.length;i+=4){
        if(pixels[i]===rgb[0]&&pixels[i+1]===rgb[1]&&pixels[i+2]===rgb[2]&&pixels[i+3]===255){sum+=x0+(i/4)%w;n++;}
    }
    return n>20?sum/n:null;
}"""


def nexus(page, mobile):
    expect(page.locator('#start')).to_be_visible()
    page.locator('#graphicsMode').select_option('2d')
    page.locator('#mode').select_option('local')
    page.locator('#p1').select_option('vela')
    page.locator('#p2').select_option('rampart')
    page.locator('#start').click()
    expect(page.locator('#setup')).to_be_hidden()
    expect(page.locator('#p2pad')).to_be_visible()
    expect(page.locator('#status')).to_contain_text('Local duel')
    page.wait_for_function(f'() => [0,1].every(p=>({NEXUS_X})(p)!==null)', polling=50)
    if mobile:
        button = page.locator('[data-player="0"][data-action="right"]')
        button.scroll_into_view_if_needed()
        box = button.bounding_box()
        assert box is not None
        page.mouse.move(box['x']+box['width']/2, box['y']+box['height']/2)
        page.mouse.down()
    else:
        page.keyboard.down('d')
    try:
        page.wait_for_function(f'() => {{const a=({NEXUS_X})(0), b=({NEXUS_X})(1);return a!==null&&b!==null&&a>b-64;}}',timeout=5000,polling=50)
    finally:
        if mobile:
            page.mouse.up()
        else:
            page.keyboard.up('d')
    if mobile:
        page.locator('[data-player="0"][data-action="light"]').click()
    else:
        page.keyboard.press('f')
    page.wait_for_function("() => {const t=document.querySelector('#detail').textContent;return /Rampart (\\d+)\\/124 HP/.test(t)&&Number(t.match(/Rampart (\\d+)\\/124 HP/)[1])<124;}",timeout=3000)
    page.wait_for_timeout(600)
    page.keyboard.down('d')
    try:
        page.keyboard.press('p')
        expect(page.locator('#pause')).to_have_text('Resume')
        snapshot = page.locator('#detail').inner_text()
        page.wait_for_timeout(200)
        assert snapshot == page.locator('#detail').inner_text(), 'paused clock or health changed'
        page.keyboard.press('p')
        expect(page.locator('#pause')).to_have_text('Pause')
        page.wait_for_function(f'() => ({NEXUS_X})(0)!==null',polling=50)
        x = page.evaluate(NEXUS_X,0)
        page.keyboard.down('d')
        page.wait_for_timeout(180)
        y = page.evaluate(NEXUS_X,0)
        assert y is not None and abs(y-x)<3, 'held repeat restored stale movement'
    finally:
        page.keyboard.up('d')
    page.locator('#exit').click()
    expect(page.locator('#setup')).to_be_visible()
    expect(page.locator('#replayWatch')).to_be_enabled()
    page.locator('.replay-panel summary').click()
    page.locator('#replaySave').click()
    assert 'nexus-4.0-r1' in page.locator('#replayText').input_value()
    page.locator('#replayWatch').click()
    expect(page.locator('#replayHud')).to_contain_text('unranked')
    page.locator('#exit').click()
    expect(page.locator('#setup')).to_be_visible()
    page.locator('#mode').select_option('solo')
    page.locator('#start').click()
    expect(page.locator('#status')).to_contain_text('Rival 1/15')
    expect(page.locator('#p2pad')).to_be_hidden()
    expect(page.locator('#detail')).to_contain_text('Kestrel')
    page.locator('#exit').click()
    page.locator('#mode').select_option('training')
    expect(page.locator('#p1 option')).to_have_count(16)
    expect(page.locator('#stageSelect option')).to_have_count(8)
    page.locator('[data-fighter="nyx"]').click()
    expect(page.locator('#p1')).to_have_value('nyx')
    page.locator('#stageSelect').select_option('4')
    page.locator('#dummySelect').select_option('low')
    page.locator('#start').click()
    expect(page.locator('#status')).to_contain_text('Training')
    expect(page.locator('#resetPractice')).to_be_visible()
    expect(page.locator('#detail')).to_contain_text('Nyx 88/88 HP')
    page.keyboard.press('b')
    expect(page.locator('#moveReadout')).to_contain_text('SUPER',timeout=3000)
    page.locator('#resetPractice').click()
    expect(page.locator('#moveReadout')).to_contain_text('SUPER READY')
    page.locator('#exit').click()
    expect(page.locator('#setup')).to_be_visible()
    page.locator('#graphicsMode').select_option('3d')
    page.locator('#cinemaMode').select_option('reduced')
    page.locator('#musicMode').select_option('off')
    page.locator('[data-fighter="umbra"]').click()
    page.locator('#stageSelect').select_option('7')
    page.locator('#start').click()
    expect(page.locator('#detail')).to_contain_text('Umbra 100/100 HP')
    expect(page.locator('#musicButton')).to_have_text('Music off')
    page.locator('#musicButton').click()
    expect(page.locator('#musicButton')).to_have_text('Music on')
    page.locator('#musicButton').click()
    expect(page.locator('#rendererStatus')).to_contain_text('WebGL',timeout=5000)
    # On a WebGL-capable Chromium context, demand actual mesh rendering.
    supported=page.evaluate("()=>{const c=document.createElement('canvas');return !!c.getContext('webgl');}")
    if supported:
        expect(page.locator('#rendererStatus')).to_contain_text('3D · WebGL mesh rendering')
        colors=page.evaluate("()=>{const c=document.querySelector('#screen'),p=c.getContext('2d').getImageData(50,120,860,350).data;const s=new Set();for(let i=0;i<p.length;i+=80)s.add(p[i]+','+p[i+1]+','+p[i+2]);return s.size;}")
        assert colors>50,'3D render appears blank'
    else:
        expect(page.locator('#rendererStatus')).to_contain_text('2D fallback')
    page.locator('#exit').click()
    if not mobile:
        # Real WebRTC loopback between two independent driver instances.
        # The in-memory test separately exercises delayed full rounds.
        peer = page.evaluate("""async () => {
            const E=window.TPC_NEXUS,C=window.TPC_NEXUS_COMPETITIVE,O=window.TPC_NEXUS_ONLINE;
            if(typeof RTCPeerConnection!=='function') return {supported:false};
            let a,b,da,db,closed=false,err='';
            const pending=[[],[]],send=(i,raw)=>{const d=i===0?da:db;if(d)d.receive(raw);else pending[i].push(raw);};
            const ready=(i,info)=>{const d=O.driver(C,E,info.config,info.session,info.localIndex,info.send);if(i===0)da=d;else db=d;for(const raw of pending[i])d.receive(raw);pending[i]=[];};
            const opts=i=>({onReady:info=>ready(i,info),onPacket:raw=>send(i,raw),onClose:r=>{closed=true;err=r;}});
            const sleep=ms=>new Promise(r=>setTimeout(r,ms));
            try {
                a=O.pairing(C,E,opts(0));b=O.pairing(C,E,opts(1));
                const offer=await a.host({p1:'vela',p2:'rampart',arena:0}),answer=await b.join(offer);await a.accept(answer);
                const deadline=performance.now()+12000;
                while((!da||!db)&&!closed&&performance.now()<deadline)await sleep(20);
                if(!da||!db)throw Error(err||'WebRTC loopback connection timed out');
                const end=performance.now()+12000;
                while((da.stats().tick<120||db.stats().tick<120||da.stats().confirmed<120||db.stats().confirmed<120)&&performance.now()<end){
                    for(const [i,d] of [[0,da],[1,db]])for(let j=0;j<4&&d.stats().tick<120;j++){const n=d.stats().tick;if(!d.step({axis:i?-1:1,light:n%25===2,technique:n%47===6}))break;}
                    if(da.status==='failed'||db.status==='failed')throw Error(da.failure+' / '+db.failure);await sleep(4);
                }
                return {supported:true,frames:da.stats().confirmed,other:db.stats().confirmed,match:da.digest===db.digest,rollbacks:da.stats().rollbacks+db.stats().rollbacks};
            } finally {a?.close();b?.close();}
        }""")
        assert peer['supported'] and peer['frames'] == peer['other'] == 120 and peer['match'], f'WebRTC loopback not confirmed: {peer}'
        print('PASS Nexus real WebRTC direct loopback:', peer, flush=True)



def iron_meridian(page, mobile):
    # Enter the new mode from the existing game rather than bypassing its menu.
    page.get_by_role('link', name='Sentinel Command preview').click()
    expect(page.locator('#start')).to_be_visible()
    page.locator('#start').click()
    hidden(page, '#overlay')
    expect(page.locator('#sentinels')).to_have_text('Sentinels 2')
    x = float(page.locator('#field').get_attribute('data-player-x'))
    if mobile:
        btn = page.locator('[data-key="ArrowRight"]')
        expect(btn).to_be_visible()
        box = btn.bounding_box()
        page.mouse.move(box['x']+box['width']/2, box['y']+box['height']/2)
        page.mouse.down()
    else:
        page.keyboard.down('ArrowRight')
    try:
        page.wait_for_function("x => Number(document.querySelector('#field').dataset.playerX) > x+8", arg=x)
    finally:
        if mobile: page.mouse.up()
        else: page.keyboard.up('ArrowRight')
    page.locator('[data-order="follow"]').click()
    expect(page.locator('#status')).to_contain_text('follow')
    page.locator('#build').click()
    expect(page.locator('#sentinels')).to_have_text('Sentinels 3')
    page.locator('#pause').click()
    expect(page.locator('#resume')).to_be_visible()
    before = page.locator('#field').get_attribute('data-player-x')
    page.wait_for_timeout(150)
    assert page.locator('#field').get_attribute('data-player-x') == before
    page.locator('#resume').click()
    hidden(page, '#overlay')
    page.locator('#pause').click()
    page.locator('#restart').click()
    hidden(page, '#overlay')
    expect(page.locator('#sentinels')).to_have_text('Sentinels 2')
    if not mobile:
        # Mock the browser Gamepad API, not physical controller hardware.
        page.add_init_script("""(() => {
            window.qaPad = {connected: true, axes: [0,0,0,0], pressed: []};
            Object.defineProperty(navigator, 'getGamepads', {configurable:true, value:()=> {
               const p = window.qaPad; return p.connected ? [{index:0, axes:p.axes,
                  buttons:Array.from({length:16},(_,i)=>({pressed:p.pressed.includes(i),value:p.pressed.includes(i)?1:0}))}] : [];
            }});
        })();""")
        page.reload(wait_until='load')
        expect(page.locator('#start')).to_be_visible()
        page.wait_for_timeout(150)
        def pad(pressed, axes=None, connected=True):
            page.evaluate("p => Object.assign(window.qaPad,p)", {"pressed":pressed,"axes":axes or [0,0,0,0],"connected":connected})
            page.wait_for_timeout(130)
        pad([0])
        hidden(page,'#overlay')
        pad([])
        x = float(page.locator('#field').get_attribute('data-player-x'))
        pad([], [1,0,0,0])
        page.wait_for_function("x => Number(document.querySelector('#field').dataset.playerX) > x+8", arg=x)
        pad([])
        pad([3])
        expect(page.locator('#status')).to_contain_text('hold')
        pad([])
        pad([9])
        expect(page.locator('#resume')).to_be_visible()
        # Holding Start must not immediately re-confirm the resume button.
        page.wait_for_timeout(180)
        expect(page.locator('#resume')).to_be_visible()
        pad([])
        pad([15])
        expect(page.locator('#restart')).to_be_focused()
        pad([])
        pad([14])
        expect(page.locator('#resume')).to_be_focused()
        pad([])
        pad([0])
        hidden(page,'#overlay')
        pad([])
        pad([],connected=False)
        expect(page.locator('#resume')).to_be_visible()
        pad([0],connected=True)
        expect(page.locator('#resume')).to_be_visible()
        pad([])
        pad([0])
        hidden(page,'#overlay')
        pad([])


def game_paths(game):
    prefix = f'games/{game}/'
    names = ['index.html', 'game.js', 'engine.js', 'style.css'] if game == 'aurora-hockey' else ['index.html']
    paths = [prefix+name for name in names]
    if game == 'iron-meridian':
        paths.extend(prefix + name for name in ['tactical.html','tactical-engine.js','tactical-view.js'])
    if game == 'orbit-breaker':
        paths.append('assets/wwg-input.js')
    if game == 'nexus-fighters':
        paths.extend(['assets/nexus-fighters-rules.js','assets/nexus-fighters-play.js','assets/nexus-fighters.css','assets/nexus-fighters-3d.js','assets/nexus-fighters-mastery.js','assets/nexus-fighters-presentation.js','assets/nexus-fighters-competitive.js','assets/nexus-fighters-online.js'])
        paths.extend('assets/nexus-fighters/'+name+'.svg' for name in ["vela","kestrel","rampart","solenne","nyx","orion","astra","bront","mirage","riven","sage","cinder","equinox","titan","zephyr","umbra"])
    return paths


def decode_receipt(response):
    # Do not follow authentication redirects or log response bodies, URLs or cookies.
    media = response.headers.get('content-type', '').split(';', 1)[0].strip().lower()
    media_label = 'json' if media == 'application/json' or media.endswith('+json') else 'html' if media == 'text/html' else 'other/missing'
    detail = f'HTTP {response.status}, content-type={media_label}'
    if 300 <= response.status < 400:
        raise AssertionError(f'release receipt redirected ({detail}); preview access or routing must be verified')
    if response.status in (401, 403):
        raise AssertionError(f'release receipt access denied ({detail}); authorized preview access required')
    if not response.ok:
        raise AssertionError(f'release receipt unavailable ({detail})')
    if media_label != 'json':
        raise AssertionError(f'release receipt not JSON ({detail}); possible protection page or wrong route')
    try:
        receipt = response.json()
    except ValueError:
        raise AssertionError(f'release receipt malformed JSON ({detail})') from None
    if not isinstance(receipt, dict):
        raise AssertionError(f'release receipt must be a JSON object ({detail})')
    return receipt


def verify_receipt(browser, base, expected_commit, expected_root, games):
    # An HTTP 200 or deployment status is not proof of identity.
    request = browser.new_context(service_workers='block')
    try:
        response = request.request.get(f'{base}/release.json', timeout=15000, max_redirects=0)
        receipt = decode_receipt(response)
        assert receipt.get('commit') == expected_commit, f'receipt commit mismatch: {receipt.get("commit")}'
        assert receipt.get('sourceDirty') is False, 'release receipt reports dirty source'
        ids = [game['id'] for game in receipt['games']]
        assert len(ids) == len(set(ids)) == receipt['catalogCount'], 'invalid catalog registration count'
        assert len(ids) >= 92 and 'cyber-wars' in ids, 'established catalog not retained'
        for game in games:
            for relative in game_paths(game):
                expected = hashlib.sha256((expected_root / relative).read_bytes()).hexdigest()
                assert receipt['sha256'][relative] == expected, f'receipt hash mismatch: {relative}'
                served = request.request.get(f'{base}/{relative}', timeout=15000, max_redirects=0)
                assert served.ok and hashlib.sha256(served.body()).hexdigest() == expected, f'deployed bytes mismatch: {relative}'
        print('Verified receipt:', expected_commit, len(ids), 'unique registrations', flush=True)
    finally:
        request.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--base', required=True)
    parser.add_argument('--chrome', default=os.getenv('CHROME_BIN'))
    parser.add_argument('--game', choices=['lattice-armada', 'astral-menagerie', 'orbit-breaker', 'aurora-hockey', 'nexus-fighters', 'iron-meridian'])
    parser.add_argument('--candidate-checks', action='store_true')
    parser.add_argument('--expected-root', type=Path)
    parser.add_argument('--expected-commit')
    args = parser.parse_args()
    if args.expected_commit and not args.expected_root:
        parser.error('--expected-commit requires --expected-root')
    if args.candidate_checks and args.game not in ('lattice-armada', 'astral-menagerie', 'aurora-hockey', 'orbit-breaker'):
        parser.error('--candidate-checks requires a supported repair game')
    games = [('lattice-armada', lattice), ('astral-menagerie', astral), ('orbit-breaker', orbit), ('aurora-hockey', aurora), ('nexus-fighters', nexus), ('iron-meridian', iron_meridian)]
    if args.game:
        games = [(game, play) for game, play in games if game == args.game]
    failures = []
    with sync_playwright() as pw:
        with pw.chromium.launch(executable_path=args.chrome, headless=True) as browser:
            print('Browser:', browser.version, flush=True)
            if args.expected_commit:
                verify_receipt(browser, args.base.rstrip('/'), args.expected_commit, args.expected_root, [game for game, _ in games])
            for mobile, viewport in [(False, {'width': 1280, 'height': 800}), (True, {'width': 390, 'height': 844})]:
                for game, play in games:
                    context = browser.new_context(viewport=viewport, is_mobile=mobile, has_touch=mobile, service_workers='block')
                    page = context.new_page()
                    page.set_default_timeout(5000)
                    errors = []
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    page.on('response', lambda response: errors.append(f'HTTP {response.status}: {response.url}') if response.status >= 400 and response.request.resource_type in ('document','script','stylesheet','image','font','media') else None)
                    name = f'{game} {viewport["width"]}x{viewport["height"]}'
                    try:
                        response = page.goto(f'{args.base.rstrip("/")}/games/{game}/index.html', wait_until='load', timeout=15000)
                        assert response and response.ok, 'game document unavailable'
                        if args.expected_root:
                            expected = (args.expected_root / 'games' / game / 'index.html').read_bytes()
                            assert hashlib.sha256(response.body()).digest() == hashlib.sha256(expected).digest(), 'served game bytes differ from exact checkout'
                            for relative in game_paths(game)[1:]:
                                asset = context.request.get(f'{args.base.rstrip(chr(47))}/{relative}', timeout=15000, max_redirects=0)
                                assert asset.ok and hashlib.sha256(asset.body()).digest() == hashlib.sha256((args.expected_root / relative).read_bytes()).digest(), f'served asset bytes differ: {relative}'
                        if args.candidate_checks and game == 'astral-menagerie':
                            candidate_astral_start(page)
                        play(page, mobile)
                        if args.candidate_checks:
                            if game == 'lattice-armada':
                                candidate_lattice(page, mobile)
                            elif game == 'astral-menagerie':
                                candidate_astral_after(page, mobile)
                            elif game == 'aurora-hockey':
                                candidate_aurora(page, mobile)
                            elif game == 'orbit-breaker':
                                candidate_orbit(page, mobile)
                        assert not errors, '; '.join(errors)
                        print('PASS', name, flush=True)
                    except Exception as exc:
                        failures.append(name)
                        print('FAIL', name, str(exc), 'page errors:', errors, flush=True)
                    finally:
                        context.close()
    if failures:
        raise SystemExit(f'{len(failures)} browser smoke cases failed: {", ".join(failures)}')
    print(f'{len(games)*2} browser smoke cases passed; full campaigns, native devices and service worker remain separate.')


if __name__ == '__main__':
    main()
