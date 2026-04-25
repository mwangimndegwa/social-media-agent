"""
BrowserExecutor - Playwright automation engine with human mimicry.
Uses persistent browser profiles to inherit existing login sessions.
No passwords. No login flows. Zero credential exposure.
"""

import os
import asyncio
import random
import math
import logging
from datetime import datetime
from playwright.async_api import async_playwright, BrowserContext, Page

logger = logging.getLogger("Executor")

# ── Configuration ──────────────────────────────────────────────────────────────
HEADLESS = os.getenv("HEADLESS", "false").lower() == "true"
USER_DATA_DIR = os.getenv("BROWSER_PROFILE_PATH", "")  # Set in .env
BROWSER_TYPE = os.getenv("BROWSER_TYPE", "chrome")  # chrome | msedge

# Viewport sizes — randomize slightly to appear human
VIEWPORTS = [
    {"width": 1440, "height": 900},
    {"width": 1280, "height": 800},
    {"width": 1920, "height": 1080},
    {"width": 1366, "height": 768},
]


# ── Human Mimicry Utilities ─────────────────────────────────────────────────────

async def human_delay(min_ms: int = 800, max_ms: int = 2500):
    """Random human-like delay between actions."""
    delay = random.randint(min_ms, max_ms) / 1000
    await asyncio.sleep(delay)


async def human_type(page: Page, selector: str, text: str):
    """Type text with human-like speed variation and occasional micro-pauses."""
    element = page.locator(selector).first
    await element.click()
    await human_delay(300, 700)

    for char in text:
        await page.keyboard.type(char, delay=random.randint(40, 140))
        # Occasional longer pause (thinking / hesitation)
        if random.random() < 0.05:
            await asyncio.sleep(random.uniform(0.3, 0.8))


async def human_mouse_move(page: Page, target_x: int, target_y: int):
    """
    Non-linear Bezier-curve mouse movement to simulate human trajectory.
    Avoids the perfectly-straight lines that bot detectors flag.
    """
    # Get current position (approximate center if unknown)
    current_x = random.randint(400, 800)
    current_y = random.randint(200, 600)

    # Control points for a quadratic Bezier curve
    cp_x = random.randint(min(current_x, target_x), max(current_x, target_x))
    cp_y = random.randint(min(current_y, target_y) - 100, max(current_y, target_y) + 100)

    steps = random.randint(20, 40)
    for i in range(steps + 1):
        t = i / steps
        # Quadratic Bezier
        x = int((1 - t) ** 2 * current_x + 2 * (1 - t) * t * cp_x + t ** 2 * target_x)
        y = int((1 - t) ** 2 * current_y + 2 * (1 - t) * t * cp_y + t ** 2 * target_y)
        # Add subtle jitter
        x += random.randint(-2, 2)
        y += random.randint(-2, 2)
        await page.mouse.move(x, y)
        await asyncio.sleep(random.uniform(0.008, 0.025))


async def human_scroll(page: Page, direction: str = "down", pixels: int = None):
    """Natural scroll with acceleration/deceleration pattern."""
    if pixels is None:
        pixels = random.randint(200, 600)

    # Break into chunks with variable speed
    chunks = random.randint(4, 8)
    chunk_size = pixels // chunks

    for i in range(chunks):
        # Easing: slow start, fast middle, slow end
        progress = i / chunks
        speed_factor = math.sin(progress * math.pi)  # 0 → 1 → 0
        actual_chunk = int(chunk_size * (0.5 + speed_factor * 0.8))

        delta = actual_chunk if direction == "down" else -actual_chunk
        await page.mouse.wheel(0, delta)
        await asyncio.sleep(random.uniform(0.05, 0.15))


async def random_idle_behavior(page: Page):
    """Occasional micro-behaviors that real users exhibit."""
    behaviors = [
        lambda: page.mouse.move(random.randint(100, 1200), random.randint(100, 700)),
        lambda: human_scroll(page, random.choice(["down", "up"]), random.randint(50, 150)),
        lambda: asyncio.sleep(random.uniform(0.5, 1.5)),
    ]
    # 30% chance of doing a random idle action
    if random.random() < 0.3:
        await random.choice(behaviors)()


# ── Platform Poster Classes ────────────────────────────────────────────────────

class LinkedInPoster:
    async def post(self, page: Page, content: str) -> dict:
        logger.info("LinkedIn: Navigating to feed...")
        await page.goto("https://www.linkedin.com/feed/", wait_until="networkidle")
        await human_delay(2000, 4000)
        await random_idle_behavior(page)

        # Click "Start a post" button
        logger.info("LinkedIn: Looking for Start Post button...")
        start_btn_selectors = [
            '[data-control-name="share.sharebox_text"]',
            'button:has-text("Start a post")',
            '.share-box-feed-entry__trigger',
            '[aria-label="Start a post"]',
        ]
        clicked = False
        for selector in start_btn_selectors:
            try:
                btn = page.locator(selector).first
                if await btn.is_visible(timeout=3000):
                    box = await btn.bounding_box()
                    if box:
                        await human_mouse_move(page, int(box["x"] + box["width"] / 2),
                                               int(box["y"] + box["height"] / 2))
                    await btn.click()
                    clicked = True
                    break
            except Exception:
                continue

        if not clicked:
            raise RuntimeError("Could not find LinkedIn 'Start a post' button. Are you logged in?")

        await human_delay(1500, 3000)

        # Type content into the post editor
        logger.info("LinkedIn: Typing content...")
        editor_selectors = [
            '.ql-editor[contenteditable="true"]',
            '[role="textbox"]',
            '.editor-content',
        ]
        for selector in editor_selectors:
            try:
                editor = page.locator(selector).first
                if await editor.is_visible(timeout=3000):
                    await editor.click()
                    await human_delay(500, 1000)
                    # Use clipboard paste for speed + to avoid keystroke detection
                    await page.evaluate(f"""
                        const el = document.querySelector('{selector}');
                        if (el) {{ el.focus(); }}
                    """)
                    await page.keyboard.type(content[:10])  # Type a few chars to trigger editor
                    await human_delay(300, 600)
                    # Select all and replace with full content via clipboard
                    await page.keyboard.press("Control+a")
                    await page.keyboard.type(content, delay=random.randint(20, 50))
                    break
            except Exception:
                continue

        await human_delay(1500, 3000)
        await random_idle_behavior(page)

        # Click Post button
        logger.info("LinkedIn: Clicking Post...")
        post_btn_selectors = [
            'button.share-actions__primary-action',
            'button:has-text("Post")',
            '[aria-label="Post"]',
        ]
        for selector in post_btn_selectors:
            try:
                btn = page.locator(selector).first
                if await btn.is_visible(timeout=3000):
                    await human_delay(800, 1500)
                    box = await btn.bounding_box()
                    if box:
                        await human_mouse_move(page, int(box["x"] + box["width"] / 2),
                                               int(box["y"] + box["height"] / 2))
                    await btn.click()
                    logger.info("LinkedIn: Post submitted!")
                    await human_delay(2000, 4000)
                    return {"success": True, "timestamp": datetime.now().isoformat(), "platform": "linkedin"}
            except Exception:
                continue

        raise RuntimeError("Could not find LinkedIn 'Post' button.")


class InstagramPoster:
    async def post(self, page: Page, content: str) -> dict:
        logger.info("Instagram: Navigating to home...")
        await page.goto("https://www.instagram.com/", wait_until="networkidle")
        await human_delay(2000, 4000)

        # Find the "Create" / "+" button
        logger.info("Instagram: Looking for Create button...")
        create_selectors = [
            'a[href="/create/style/"]',
            'svg[aria-label="New post"]',
            '[aria-label="New post"]',
            'a:has(svg[aria-label="New post"])',
        ]
        clicked = False
        for selector in create_selectors:
            try:
                btn = page.locator(selector).first
                if await btn.is_visible(timeout=3000):
                    await btn.click()
                    clicked = True
                    break
            except Exception:
                continue

        if not clicked:
            # Try navigating directly
            await page.goto("https://www.instagram.com/create/style/", wait_until="networkidle")

        await human_delay(2000, 3000)

        # Instagram requires image upload for feed posts — use caption-first approach via mobile site
        # Navigate to mobile-optimized create flow
        logger.info("Instagram: Note — Instagram requires media. Attempting caption input...")
        caption_selectors = [
            'textarea[aria-label*="caption"]',
            'textarea[placeholder*="caption"]',
            'div[role="textbox"]',
        ]
        for selector in caption_selectors:
            try:
                editor = page.locator(selector).first
                if await editor.is_visible(timeout=5000):
                    await editor.click()
                    await human_delay(500, 1000)
                    await page.keyboard.type(content, delay=random.randint(30, 80))
                    await human_delay(1000, 2000)

                    # Share button
                    share_selectors = ['button:has-text("Share")', 'button[type="submit"]:has-text("Share")']
                    for s_sel in share_selectors:
                        try:
                            share_btn = page.locator(s_sel).first
                            if await share_btn.is_visible(timeout=3000):
                                await share_btn.click()
                                await human_delay(2000, 4000)
                                return {"success": True, "timestamp": datetime.now().isoformat(), "platform": "instagram"}
                        except Exception:
                            continue
            except Exception:
                continue

        raise RuntimeError("Instagram posting requires manual media selection. Open browser and complete manually.")


class FacebookPoster:
    async def post(self, page: Page, content: str) -> dict:
        logger.info("Facebook: Navigating to home feed...")
        await page.goto("https://www.facebook.com/", wait_until="networkidle")
        await human_delay(2000, 4000)
        await random_idle_behavior(page)

        # Click "What's on your mind?" input
        logger.info("Facebook: Looking for post composer...")
        composer_selectors = [
            '[aria-label*="your mind"]',
            'div[role="button"]:has-text("What")',
            '.x1i10hfl[role="button"]',
        ]
        clicked = False
        for selector in composer_selectors:
            try:
                btn = page.locator(selector).first
                if await btn.is_visible(timeout=3000):
                    box = await btn.bounding_box()
                    if box:
                        await human_mouse_move(page, int(box["x"] + box["width"] / 2),
                                               int(box["y"] + box["height"] / 2))
                    await btn.click()
                    clicked = True
                    break
            except Exception:
                continue

        if not clicked:
            raise RuntimeError("Could not find Facebook post composer. Are you logged in?")

        await human_delay(1500, 3000)

        # Type content
        logger.info("Facebook: Typing content...")
        textbox_selectors = [
            'div[role="textbox"]',
            '[contenteditable="true"]',
            'div.notranslate[contenteditable]',
        ]
        for selector in textbox_selectors:
            try:
                textbox = page.locator(selector).first
                if await textbox.is_visible(timeout=3000):
                    await textbox.click()
                    await human_delay(500, 800)
                    await page.keyboard.type(content, delay=random.randint(35, 100))
                    break
            except Exception:
                continue

        await human_delay(1500, 2500)
        await random_idle_behavior(page)

        # Click Post button
        logger.info("Facebook: Clicking Post...")
        post_btn_selectors = [
            'div[aria-label="Post"]:not([role="menuitem"])',
            'button:has-text("Post")',
        ]
        for selector in post_btn_selectors:
            try:
                btn = page.locator(selector).first
                if await btn.is_visible(timeout=3000):
                    await human_delay(800, 1500)
                    box = await btn.bounding_box()
                    if box:
                        await human_mouse_move(page, int(box["x"] + box["width"] / 2),
                                               int(box["y"] + box["height"] / 2))
                    await btn.click()
                    logger.info("Facebook: Post submitted!")
                    await human_delay(2000, 4000)
                    return {"success": True, "timestamp": datetime.now().isoformat(), "platform": "facebook"}
            except Exception:
                continue

        raise RuntimeError("Could not find Facebook 'Post' button.")


# ── Main Executor ──────────────────────────────────────────────────────────────

class BrowserExecutor:
    POSTERS = {
        "linkedin": LinkedInPoster(),
        "instagram": InstagramPoster(),
        "facebook": FacebookPoster(),
    }

    async def post_to_platform(self, platform: str, content: str) -> dict:
        platform = platform.lower()
        if platform not in self.POSTERS:
            return {"success": False, "error": f"Unknown platform: {platform}"}

        if not USER_DATA_DIR:
            return {
                "success": False,
                "error": "BROWSER_PROFILE_PATH not set in .env — see SETUP.md for instructions"
            }

        logger.info(f"Launching browser for {platform}... (headless={HEADLESS})")

        async with async_playwright() as pw:
            # Choose browser based on config
            if BROWSER_TYPE == "msedge":
                browser_channel = "msedge"
            else:
                browser_channel = "chrome"

            # Launch with persistent context — inherits your login sessions
            context: BrowserContext = await pw.chromium.launch_persistent_context(
                user_data_dir=USER_DATA_DIR,
                channel=browser_channel,
                headless=HEADLESS,
                viewport=random.choice(VIEWPORTS),
                locale="en-US",
                timezone_id="America/New_York",
                # Stealth: override webdriver flag
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--disable-dev-shm-usage",
                    "--no-first-run",
                    "--no-default-browser-check",
                    "--disable-extensions-except=",
                    "--disable-plugins-discovery",
                    f"--window-size={random.choice(VIEWPORTS)['width']},{random.choice(VIEWPORTS)['height']}",
                ],
                ignore_default_args=["--enable-automation"],
            )

            # Anti-detection: remove navigator.webdriver flag
            await context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
                Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
                Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'] });
                window.chrome = { runtime: {} };
                Object.defineProperty(navigator, 'permissions', {
                    get: () => ({ query: () => Promise.resolve({ state: 'granted' }) })
                });
            """)

            page = await context.new_page()

            # Set realistic user agent
            await page.set_extra_http_headers({
                "Accept-Language": "en-US,en;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
            })

            try:
                poster = self.POSTERS[platform]
                result = await poster.post(page, content)
                return result
            except Exception as e:
                logger.error(f"Error posting to {platform}: {e}")
                # Take screenshot for debugging
                try:
                    screenshot_path = f"error_{platform}_{datetime.now().strftime('%H%M%S')}.png"
                    await page.screenshot(path=screenshot_path)
                    logger.info(f"Debug screenshot saved: {screenshot_path}")
                except Exception:
                    pass
                return {"success": False, "error": str(e), "platform": platform}
            finally:
                await context.close()
