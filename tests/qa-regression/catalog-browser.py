"""Interaction smoke, not a full campaign or release qualification. Python 3.10+."""
import argparse
import os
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--base', required=True)
    parser.add_argument('--chrome', default=os.getenv('CHROME_BIN'))
    args = parser.parse_args()
    failures = []
    with sync_playwright() as pw:
        with pw.chromium.launch(executable_path=args.chrome, headless=True) as browser:
            print('Browser:', browser.version, flush=True)
            for mobile, viewport in [(False, {'width': 1280, 'height': 800}), (True, {'width': 390, 'height': 844})]:
                for game, play in [('lattice-armada', lattice), ('astral-menagerie', astral), ('orbit-breaker', orbit)]:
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
                        play(page, mobile)
                        assert not errors, '; '.join(errors)
                        print('PASS', name, flush=True)
                    except Exception as exc:
                        failures.append(name)
                        print('FAIL', name, str(exc), 'page errors:', errors, flush=True)
                    finally:
                        context.close()
    if failures:
        raise SystemExit(f'{len(failures)} browser smoke cases failed: {", ".join(failures)}')
    print('6 browser smoke cases passed; full campaigns, native devices, service worker and production remain separate.')


if __name__ == '__main__':
    main()
