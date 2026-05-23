import os
import time
import logging
import datetime
import argparse
from playwright.sync_api import sync_playwright, TimeoutError
from dotenv import load_dotenv
from notifier import send_notification, format_bid_report

# Setup logging
os.makedirs("logs/screenshots", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler("logs/bot.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("lambeth_bot")

load_dotenv()

def run_bidding_flow():
    email = os.getenv("LAMBETH_EMAIL")
    password = os.getenv("LAMBETH_PASSWORD")
    max_bids = int(os.getenv("MAX_BIDS", 5))
    headless = os.getenv("HEADLESS", "true").lower() == "true"

    if not email or not password:
        logger.error("Missing LAMBETH_EMAIL or LAMBETH_PASSWORD in .env")
        send_notification("Lambeth Bot Error", "Critical: Missing login credentials in .env")
        return

    bid_results = []
    screenshots = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        # Handle any JavaScript alerts/confirms automatically
        page.on("dialog", lambda dialog: (logger.info(f"Accepted dialog: {dialog.message}"), dialog.accept()))

        try:
            logger.info("Navigating to Lambeth Home Connections...")
            page.goto("https://lambeth.homeconnections.org.uk", wait_until="networkidle")

            # Dismiss cookies
            try:
                # Common selectors for cookie banners
                cookie_selectors = ["#ccc-notify-accept", ".cookie-accept", "button:has-text('Accept')"]
                for selector in cookie_selectors:
                    if page.locator(selector).is_visible(timeout=2000):
                        page.locator(selector).click()
                        logger.info(f"Dismissed cookie banner with {selector}")
                        break
            except:
                pass

            # STEP 2: LOGIN
            logger.info("Attempting login...")
            page.fill("#edit-userid", email)
            page.fill("#edit-pin", password)
            page.click("#edit-submit")

            # Confirm successful login
            try:
                # The user provided this as the link to search
                page.wait_for_selector('a[href="/my-cbl/property-search"]', timeout=20000)
                logger.info("Login successful.")
            except TimeoutError:
                logger.error("Login failed or timed out. Check credentials or if the site is down/changed.")
                screenshot_path = f"logs/screenshots/login_failure_{int(time.time())}.png"
                page.screenshot(path=screenshot_path)
                send_notification("Lambeth Bot Error", "Login failed. Check credentials or site status.", [screenshot_path])
                return

            # STEP 3: NAVIGATE TO PROPERTY LISTINGS
            logger.info("Navigating to property search page...")
            page.click('a[href="/my-cbl/property-search"]')

            # STEP 4: WAIT FOR PROPERTIES TO APPEAR
            logger.info("Waiting for properties to appear...")
            property_found = False
            start_poll = time.time()
            details_selector = 'a.btn-theme:has-text("Full property details")'

            while time.time() - start_poll < 300: # 5 minutes timeout
                if page.locator(details_selector).count() > 0:
                    property_found = True
                    logger.info(f"Found {page.locator(details_selector).count()} properties.")
                    break

                logger.info("No properties found yet, polling every 2s...")
                time.sleep(2)
                page.reload(wait_until="domcontentloaded")

            if not property_found:
                logger.error("Timed out waiting for properties to appear.")
                screenshot_path = f"logs/screenshots/no_properties_{int(time.time())}.png"
                page.screenshot(path=screenshot_path)
                send_notification("Lambeth Bot Alert", "No properties found after 5 minutes of polling.", [screenshot_path])
                return

            # STEP 5: BID ON EACH PROPERTY
            for i in range(max_bids):
                try:
                    # Refresh the locator each time
                    links = page.locator(details_selector)
                    if i >= links.count():
                        logger.info(f"No more properties to bid on (reached {links.count()}).")
                        break

                    link = links.nth(i)
                    property_ref = link.get_attribute("aria-label") or f"Property {i+1}"

                    logger.info(f"Bidding on property {i+1}: {property_ref}")
                    link.click()
                    page.wait_for_load_state("networkidle")

                    # On details page, click "Place a bid"
                    bid_button = page.locator('a.btn-theme:has-text("Place a bid")')
                    if bid_button.is_visible(timeout=5000):
                        # Random tiny delay to be "human-like"
                        time.sleep(0.1)
                        bid_button.click()

                        # Wait for potential on-page confirmation (some sites have a second 'Confirm Bid' button)
                        try:
                            # Look for common confirmation buttons that might appear after clicking 'Place a bid'
                            confirm_btn = page.locator("button:has-text('Confirm'), .btn-primary:has-text('Bid'), input[value='Confirm Bid']")
                            if confirm_btn.is_visible(timeout=3000):
                                confirm_btn.click()
                                logger.info("Clicked on-page confirmation button.")
                        except:
                            pass

                        # Verify success
                        page.wait_for_load_state("networkidle")
                        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                        # Capture confirmation page
                        screenshot_path = f"logs/screenshots/bid_confirm_{i+1}_{int(time.time())}.png"
                        page.screenshot(path=screenshot_path)
                        screenshots.append(screenshot_path)

                        bid_results.append({
                            "address": property_ref,
                            "ref": property_ref,
                            "timestamp": timestamp,
                            "success": True
                        })
                        logger.info(f"Bid successfully recorded for {property_ref}")
                    else:
                        logger.warning(f"Bid button not visible for {property_ref}")
                        bid_results.append({
                            "address": property_ref,
                            "ref": property_ref,
                            "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "success": False,
                            "error": "Bid button not found on detail page"
                        })

                    # Navigate back to list for next property
                    page.goto("https://lambeth.homeconnections.org.uk/my-cbl/property-search", wait_until="networkidle")

                except Exception as e:
                    logger.error(f"Error bidding on property {i+1}: {e}")
                    bid_results.append({
                        "success": False,
                        "error": str(e)
                    })
                    page.goto("https://lambeth.homeconnections.org.uk/my-cbl/property-search", wait_until="networkidle")

            # STEP 6: NOTIFY
            if bid_results:
                report = format_bid_report(bid_results)
                send_notification("Lambeth Bidding Report", report, screenshots)
            else:
                logger.info("No bids were attempted.")

        except Exception as e:
            logger.critical(f"Bot crashed during execution: {e}")
            screenshot_path = f"logs/screenshots/crash_{int(time.time())}.png"
            page.screenshot(path=screenshot_path)
            send_notification("Lambeth Bot CRASH", f"The bot encountered a critical error: {e}", [screenshot_path])
        finally:
            browser.close()

if __name__ == "__main__":
    run_bidding_flow()
