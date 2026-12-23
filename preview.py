from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width":1440,"height":1024})
    page.set_default_timeout(12000)
    errors = []
    page.on("pageerror",lambda error: errors.append(str(error)))
    page.goto(Path("index.html").resolve().as_uri())
    page.wait_for_selector(".host")
    assert page.locator(".host").count()==4
    page.select_option("#policy","Scheduled")
    assert "0 dropped" in page.locator("#reading").inner_text()
    assert "3,160" in page.inner_text("#trade")
    page.select_option("#lag","0")
    assert "39 extra" in page.inner_text("#trade")
    page.select_option("#size","130")
    assert "55 extra" in page.inner_text("#trade")
    page.screenshot(path="scaling.png",full_page=True)
    page.select_option("#scenario","Host failure")
    assert page.locator(".off").count()==2
    page.set_viewport_size({"width":390,"height":844})
    page.screenshot(path="mobile.png",full_page=True)
    page.goto("http://127.0.0.1:8800")
    page.click("#work")
    page.wait_for_function("document.querySelector('#metrics').textContent.startsWith('20 completed')")
    assert not errors, errors
    browser.close()
