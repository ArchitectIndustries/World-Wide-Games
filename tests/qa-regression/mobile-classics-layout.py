"""Run against a staged build: python mobile-classics-layout.py https://host"""
import os
import sys

from playwright.sync_api import sync_playwright


def measure(frame, game, stage):
    result = frame.evaluate(
        """() => ({
            frame: document.documentElement.clientWidth,
            content: document.documentElement.scrollWidth
        })"""
    )
    assert result["content"] <= result["frame"] + 1, (game, stage, result)
    return result


def click(page, locator, touch):
    if not touch:
        locator.click()
        return
    locator.scroll_into_view_if_needed()
    box = locator.bounding_box()
    if box and box["y"] + box["height"] / 2 > page.viewport_size["height"] - 40:
        page.mouse.wheel(0, box["y"] - page.viewport_size["height"] / 2)
        page.wait_for_timeout(400)
    locator.tap(timeout=5000)


def main(root):
    with sync_playwright() as playwright:
        args = {"headless": True}
        if os.environ.get("CHROMIUM_BIN") or os.environ.get("CHROME_BIN"):
            args.update(executable_path=os.environ.get("CHROMIUM_BIN") or os.environ["CHROME_BIN"],
                        args=["--no-sandbox", "--disable-dev-shm-usage"])
        browser = playwright.chromium.launch(**args)
        for width, height, touch in [
            (390, 844, True), (320, 720, True), (844, 390, True), (1280, 800, False)
        ]:
            ctx = browser.new_context(
                viewport={"width": width, "height": height}, is_mobile=touch,
                has_touch=touch, service_workers="block"
            )
            for game in ["nexus-fighters", "number-sanctuary", "crossway-rush"]:
                page = ctx.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"{root}/game.html?id={game}", wait_until="domcontentloaded")
                page.wait_for_function(
                    "slug => document.querySelector('#gameFrame')?.src.includes('/games/' + slug + '/')",
                    arg=game
                )
                frame = page.locator("#gameFrame").element_handle().content_frame()
                frame.locator("h1").wait_for()
                if game == "nexus-fighters":
                    # Convergence is now the catalog default. Exercise the legacy edition
                    # through its public link, not an obsolete default-path assumption.
                    click(page, frame.get_by_role("link", name="Legacy Classic (16 fighters) →"), touch)
                    frame.locator("#graphicsMode").wait_for()
                before = measure(frame, game, "opening")
                if game == "nexus-fighters":
                    frame.locator("#graphicsMode").select_option("2d")
                click(page, frame.locator("#start"), touch)
                if game == "nexus-fighters":
                    frame.locator("#screen").wait_for()
                    control = frame.get_by_role("button", name="Player 1 special")
                    click(page, control, touch)
                    assert control.evaluate("b => b.scrollWidth <= b.clientWidth + 1")
                elif game == "number-sanctuary":
                    click(page, frame.locator("#board .cell:not(.given)").first, touch)
                    for value in (1, 9):
                        key = frame.get_by_role("button", name=f"Enter {value}", exact=True)
                        click(page, key, touch)
                        assert frame.locator("#board .cell.selected").inner_text() == str(value)
                else:
                    click(page, frame.get_by_role("button", name="Up", exact=True), touch)
                after = measure(frame, game, "active")
                assert not errors, (game, errors)
                print(f"{width}x{height} {game}: {before} -> {after}", flush=True)
                page.close()
            ctx.close()
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1].rstrip("/"))
