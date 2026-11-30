"""Optional Playwright smoke test for a built full case, in a fresh offline file:// context."""
import argparse
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright


def difference(a,b):
    with Image.open(BytesIO(a)) as first, Image.open(BytesIO(b)) as second:
        return sum(ImageStat.Stat(ImageChops.difference(first.convert('RGB'),second.convert('RGB'))).mean)


def test(browser, pagepath, width, height, capture=None):
    ctx=browser.new_context(viewport={'width':width,'height':height},offline=True,reduced_motion='reduce')
    page=ctx.new_page(); errors=[]; remote=[]; loads=[]
    page.on('pageerror',lambda err: errors.append(str(err)))
    def record(req):
        loads.append(req.url)
        if req.url.startswith(('http://','https://','ws://','wss://')): remote.append(req.url)
    page.on('request', record)
    page.goto(pagepath.resolve().as_uri()); page.locator('#unwrap').click()
    page.locator('[data-style="comic"]').click(); page.locator('#gallery .pic').first.click()
    page.locator('#comparebtn').click()
    page.wait_for_function("document.querySelectorAll('#compare img').length===4 && [...document.querySelectorAll('#compare img')].every(i=>i.complete&&i.naturalWidth)")
    page.locator('#close').click(); page.locator('#candle').click(); assert page.locator('#again').is_visible()
    img=page.locator('#action-image'); page.locator('#action-play').click()
    page.wait_for_function("document.querySelector('#action-play').getAttribute('aria-pressed')==='true' && document.querySelector('#action-image').complete && document.querySelector('#action-image').naturalWidth>0")
    # Screenshots verify that pixels change, not merely that a .webp was requested.
    start=img.screenshot(); assert any(difference(start,img.screenshot())>.04 for _ in range(12)), 'Action appears static'
    page.locator('#action-play').click(); assert 'poster.webp' in img.get_attribute('src')
    assert not any('/model/parts/' in url for url in loads), 'The unopened model should not use bandwidth'
    page.locator('#open-model').click(); frame=page.frame_locator('#companion-model iframe')
    try: frame.locator('#spin:enabled').wait_for(timeout=120000)
    except Exception as e: raise AssertionError(frame.locator('#status').inner_text()) from e
    canvas=frame.locator('canvas'); canvas.scroll_into_view_if_needed(); before=canvas.screenshot();canvas.press('ArrowRight');canvas.press('ArrowRight')
    assert any(difference(before,canvas.screenshot())>.5 for _ in range(5)), 'Rotation did not change the rendered model'
    frame.locator('#spin').click(); assert frame.locator('#spin').get_attribute('aria-pressed')=='true'
    frame.locator('#reset').click(); assert frame.locator('#spin').get_attribute('aria-pressed')=='false'
    if capture and width>600: page.locator('#companion').screenshot(path=str(capture))
    assert not remote and not errors, (remote,errors)
    print(f'PASS file:// {width}x{height}: four styles, candle, moving frames, poster, model rotation/reset; no HTTP requests or page errors')
    ctx.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--page',required=True,type=Path)
    p.add_argument('--chromium',help='Optional Chromium executable');p.add_argument('--capture',type=Path)
    a=p.parse_args()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=a.chromium,headless=True,args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'])
        try:
            for w,h in [(1280,900),(390,844)]: test(browser,a.page,w,h,a.capture)
        finally: browser.close()
