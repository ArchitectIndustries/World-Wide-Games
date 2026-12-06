"""Regression for PR #3 against the current Aegis Verge controller.

The legacy debug fixture is permitted only on top-level about:blank. Inline
the exact local scripts into that fixture; never add a production debug API.
Forced completion is scenario setup, not a claim of a full played campaign.
"""
import os
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'games/aegis-verge/index.html'
CHROME = os.environ.get('CHROME_BIN') or os.environ.get('WWG_CHROMIUM')
BASE = os.environ.get('TPC_TEST_BASE', 'http://127.0.0.1:8765')
SCRIPT = re.compile(r'<script\s+src="([^"]+)"\s*></script>', re.I)
PRE = """<script>
const __fixtureStorage = new Map();
Object.defineProperty(window,'localStorage',{configurable:true,value:{
 getItem:k=>__fixtureStorage.has(k)?__fixtureStorage.get(k):null,
 setItem:(k,v)=>__fixtureStorage.set(k,String(v)),
 removeItem:k=>__fixtureStorage.delete(k)
}});
window.requestAnimationFrame=()=>0;
</script>"""

def fixture_source():
    src = GAME.read_text(encoding='utf-8')
    def inline(match):
        file = (GAME.parent / match[1]).resolve()
        assert file.is_relative_to(ROOT) and file.is_file(), match[1]
        code = file.read_text(encoding='utf-8')
        assert '</script' not in code.lower(), f'unsafe inline boundary: {file.name}'
        return '<script>' + code + '</script>'
    src, count = SCRIPT.subn(inline, src)
    assert count > 0 and not SCRIPT.search(src), 'missing local script fixture'
    at = src.lower().index('<script')
    return src[:at] + PRE + src[at:]

def read_state(page):
    return page.evaluate('window.__aegisVerge.state()')

def assert_visible_run(page, op):
    state = read_state(page)
    assert state['active'] and not state['finished'] and not state['defeated'], state
    assert state['op'] == op and state['relay'] == 0, state
    assert not page.locator('#done').is_visible(), 'results overlay covers new run'
    assert page.locator('#done').bounding_box() is None, 'hidden overlay retains layout'
    assert not page.locator('#continue').is_visible(), 'hidden Continue is reachable'

def finish_operation(page):
    page.evaluate('window.__aegisVerge.destroyCore()')
    state = read_state(page)
    assert state['finished'] and state['relay'] == 3, state
    assert page.locator('#done').is_visible(), 'missing completed-operation overlay'
    assert page.locator('#continue').is_visible(), 'missing Continue control'

def make_page(browser, mobile):
    context = browser.new_context(viewport=({'width':390,'height':844} if mobile else
        {'width':1280,'height':800}), is_mobile=mobile, has_touch=mobile,
        service_workers='block')
    page = context.new_page()
    errors = []
    page.on('pageerror', lambda err: errors.append(str(err)))
    page.set_default_timeout(12000)
    return context, page, errors

def run_fixture(browser, mobile):
    context, page, errors = make_page(browser, mobile)
    try:
        page.set_content(fixture_source(), wait_until='domcontentloaded', timeout=30000)
        page.wait_for_function('window.__aegisVerge?.engineReady() === true')
        page.locator('#start').click()
        assert_visible_run(page, 0)
        # The ranked chain must survive normal Continue.
        finish_operation(page)
        assert read_state(page)['rankedRun'] and read_state(page)['chainWins'] == 1
        page.locator('#continue').click()
        assert_visible_run(page, 1)
        assert read_state(page)['rankedRun'] and read_state(page)['chainWins'] == 1

        # R on the game canvas restarts the current operation, not the campaign.
        finish_operation(page)
        page.locator('#c').focus()
        page.keyboard.press('KeyR')
        assert_visible_run(page, 1)
        assert not read_state(page)['rankedRun'], 'restart must be unranked practice'
        page.evaluate("document.getElementById('continue').click()")
        assert_visible_run(page, 1)  # stale Continue cannot advance the live run

        # The completed second operation unlocked the third; digit selection
        # must remove the overlay and begin the selected operation in practice.
        finish_operation(page)
        assert read_state(page)['unlocked'] >= 3
        page.locator('#c').focus()
        page.keyboard.press('Digit3')
        assert_visible_run(page, 2)
        assert not read_state(page)['rankedRun']
        assert not errors, errors
        print('PASS fixture:', 'mobile' if mobile else 'desktop',
              'ranked Continue, R, digit selection, stale Continue guard', flush=True)
    finally:
        context.close()

def run_served(browser):
    context, page, errors = make_page(browser, False)
    try:
        response = page.goto(BASE + '/games/aegis-verge/index.html', wait_until='load', timeout=30000)
        assert response and response.ok, 'served game unavailable'
        assert page.evaluate("typeof window.__aegisVerge === 'undefined'"), 'debug fixture exposed on HTTP'
        page.locator('#start').click()
        assert not page.locator('#launch').is_visible()
        assert not page.locator('#done').is_visible()
        assert not errors, errors
        print('PASS served game: launch and no public debug interface', flush=True)
    finally:
        context.close()

with sync_playwright() as pw:
    with pw.chromium.launch(headless=True, executable_path=CHROME,
        args=['--no-sandbox','--use-angle=swiftshader','--enable-webgl',
              '--enable-unsafe-swiftshader','--ignore-gpu-blocklist']) as browser:
        run_fixture(browser, False)
        run_fixture(browser, True)
        run_served(browser)
