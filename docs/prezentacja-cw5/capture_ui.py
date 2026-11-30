"""Capture full Streamlit dashboard pages for the presentation."""
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parent / "img"
PAGES = [
    ("http://localhost:8501/", "ui_przeglad.png"),
    ("http://localhost:8501/odpornosc", "ui_odpornosc.png"),
    ("http://localhost:8501/wartosc", "ui_wartosc.png"),
]


def capture(page, url, path):
    page.goto(url, wait_until="networkidle", timeout=120_000)
    page.wait_for_timeout(2500)
    # Streamlit often scrolls inside the app shell — expand viewport to content height.
    height = page.evaluate(
        """() => {
          const app = document.querySelector('[data-testid="stApp"]') || document.body;
          const main = document.querySelector('section.main') || app;
          return Math.ceil(Math.max(
            app.scrollHeight || 0,
            main.scrollHeight || 0,
            document.body.scrollHeight || 0,
            1600
          ));
        }"""
    )
    height = min(max(height + 80, 1600), 4500)
    page.set_viewport_size({"width": 1440, "height": height})
    page.wait_for_timeout(800)
    # Prefer the whole app element so we don't clip Streamlit's internal scroller.
    app = page.query_selector('[data-testid="stApp"]')
    if app:
        app.screenshot(path=str(path), type="png")
    else:
        page.screenshot(path=str(path), full_page=True, type="png")
    print(f"{path.name}: {path.stat().st_size // 1024} KB (viewport h={height})")


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1440, "height": 1200}, device_scale_factor=1.25)
    page = context.new_page()
    for url, name in PAGES:
        capture(page, url, OUT / name)
    browser.close()
