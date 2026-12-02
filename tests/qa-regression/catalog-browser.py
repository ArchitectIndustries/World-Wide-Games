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
            relative = f'games/{game}/index.html'
            expected = hashlib.sha256((expected_root / relative).read_bytes()).hexdigest()
            assert receipt['sha256'][relative] == expected, f'receipt hash mismatch: {relative}'
        print('Verified receipt:', expected_commit, len(ids), 'unique registrations', flush=True)
    finally:
        request.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--base', required=True)
    parser.add_argument('--chrome', default=os.getenv('CHROME_BIN'))
    parser.add_argument('--game', choices=['lattice-armada', 'astral-menagerie', 'orbit-breaker'])
    parser.add_argument('--candidate-checks', action='store_true')
    parser.add_argument('--expected-root', type=Path)
    parser.add_argument('--expected-commit')
    args = parser.parse_args()
    if args.expected_commit and not args.expected_root:
        parser.error('--expected-commit requires --expected-root')
    if args.candidate_checks and args.game not in ('lattice-armada', 'astral-menagerie'):
        parser.error('--candidate-checks requires a supported repair game')
    games = [('lattice-armada', lattice), ('astral-menagerie', astral), ('orbit-breaker', orbit)]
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
                        if args.candidate_checks and game == 'astral-menagerie':
                            candidate_astral_start(page)
                        play(page, mobile)
                        if args.candidate_checks:
                            if game == 'lattice-armada':
                                candidate_lattice(page, mobile)
                            elif game == 'astral-menagerie':
                                candidate_astral_after(page, mobile)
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
