import time
from pathlib import Path
from playwright.sync_api import sync_playwright
from config import BASE_DIR
import time
from playwright.sync_api import sync_playwright
from config import BASE_DIR

class Harvester:
    def __init__(self, target_name):
        """
        Initializes the Harvester with a target name and a persistent session path.
        """
        self.target_name = target_name
        # Path to store cookies/session so you stay logged in
        self.user_data_path = BASE_DIR / "browser_session"
        self.user_agent = (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )

    def get_all_friends(self, handle):
        all_friends = set()
        with sync_playwright() as p:
            context = p.chromium.launch_persistent_context(
                user_data_dir=self.user_data_path,
                headless=False,
                user_agent=self.user_agent
            )
            page = context.new_page()

            # --- STEP 1: LOGIN PROTECTION ---
            page.goto("https://www.instagram.com/")
            # Use 'first()' to resolve the strict mode violation
            login_btn = page.get_by_role("button", name="Log in", exact=True).first
            
            if login_btn.is_visible(timeout=5000):
                print("[!] ACTION REQUIRED: Please log in manually in the browser window.")
                # Wait up to 5 minutes for you to finish logging in
                page.wait_for_selector("svg[aria-label='Home']", timeout=300000)
                print("[+] Login detected. Continuing scan...")

            # --- STEP 2: RESILIENT SCROLLING ---
            for mode in ["followers", "following"]:
                page.goto(f"https://www.instagram.com/{handle}/{mode}/")
                # Use a role-based locator instead of the broken 'div._aano'
                modal = page.get_by_role("dialog")
                modal.wait_for(state="visible", timeout=10000)
                
                scroll_area = modal.locator("div").last
                last_h = 0
                while True:
                    scroll_area.evaluate("el => el.scrollTo(0, el.scrollHeight)")
                    time.sleep(random.uniform(2, 4)) # Randomize to look human
                    new_h = scroll_area.evaluate("el => el.scrollHeight")
                    if new_h == last_h: break
                    last_h = new_h

                    # Extract every friend handle
                    for link in modal.locator("a[role='link']").all():
                        href = link.get_attribute("href")
                        if href: all_friends.add(href.strip("/"))

            context.close()
        return list(all_friends)
    
    def get_images(self, insta_handle=None):
        """
        Harvests images from Google Dorking and direct social media pivots.
        """
        image_urls = []
        platforms = ["linkedin.com", "facebook.com", "instagram.com", "twitter.com", "github.com"]

        with sync_playwright() as p:
            # Persistent context allows you to log in manually once and stay logged in
            context = p.chromium.launch_persistent_context(
                user_data_dir=self.user_data_path,
                headless=False,  # Set to False so you can see the browser and log in
                user_agent=self.user_agent,
                viewport={'width': 1280, 'height': 720}
            )
            page = context.new_page()

            # --- PHASE 1: Google Dorking ---
            # Finds public-facing images indexed by Google
            for site in platforms:
                query = f'site:{site} "{self.target_name}"'
                print(f"[*] Dorking: {site}")
                try:
                    page.goto(f"https://www.google.com/search?q={query}&tbm=isch", timeout=60000)
                    time.sleep(2)
                    
                    # Scroll to trigger lazy-loading of thumbnails
                    for _ in range(2):
                        page.evaluate("window.scrollBy(0, document.body.scrollHeight)")
                        time.sleep(1)

                    # Extract image sources (URLs and Base64 blobs)
                    img_elements = page.query_selector_all("img")
                    for img in img_elements:
                        src = img.get_attribute("src") or img.get_attribute("data-src")
                        if src and (src.startswith("http") or src.startswith("data:image")):
                            image_urls.append(src)
                except Exception as e:
                    print(f"[!] Error dorking {site}: {e}")

            # --- PHASE 2: Social Graph Pivot (Instagram) ---
            # Specifically for non-famous targets hidden in friend networks
            if insta_handle:
                print(f"[*] Pivoting to Social Graph: @{insta_handle}")
                try:
                    page.goto(f"https://www.instagram.com/{insta_handle}/", timeout=60000)
                    time.sleep(5) # Allow the page/login to settle

                    # Extract images from target's posts and tagged photos
                    imgs = page.query_selector_all("img")
                    for img in imgs:
                        src = img.get_attribute("src")
                        if src:
                            image_urls.append(src)
                    
                    print("[!] Manual Mode: Navigate to 'Followers' or 'Following' now to scrape more.")
                    time.sleep(15) # Buffer time for you to click through their network
                    
                except Exception as e:
                    print(f"[!] Social pivot failed: {e}")

            context.close()
        
        return list(set(image_urls))