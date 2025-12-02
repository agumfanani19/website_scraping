import os 
import random
from playwright.sync_api import sync_playwright
import csv
import time
import requests
import base64
from typing import Optional
from dotenv import load_dotenv

# ===== CAPTCHA SOLVER CONFIGURATION =====
# Pilih salah satu service (uncomment yang ingin digunakan):

# 2Captcha API Key
load_dotenv() # loads variables from .env

api_key = os.getenv("TWOCAPCHA_API_KEY")
TWOCAPTCHA_API_KEY = api_key if api_key else None


class CaptchaSolver:
    """Class untuk menangani berbagai jenis CAPTCHA dengan multiple providers."""
    
    def __init__(self, service="2captcha", api_key=None):
        self.service = service
        self.api_key = api_key or TWOCAPTCHA_API_KEY
        
    def solve_image_captcha(self, image_base64: str) -> Optional[str]:
        """Solve image-based CAPTCHA."""
        if self.service == "2captcha":
            return self._solve_2captcha_image(image_base64)
        elif self.service == "anticaptcha":
            return self._solve_anticaptcha_image(image_base64)
        return None
    
    def solve_recaptcha_v2(self, site_key: str, page_url: str) -> Optional[str]:
        """Solve reCAPTCHA v2."""
        if self.service == "2captcha":
            return self._solve_2captcha_recaptcha(site_key, page_url)
        return None
    
    def solve_funcaptcha(self, public_key: str, page_url: str) -> Optional[str]:
        """Solve FunCaptcha (used by TikTok)."""
        if self.service == "2captcha":
            return self._solve_2captcha_funcaptcha(public_key, page_url)
        return None
    
    def _solve_2captcha_image(self, image_base64: str) -> Optional[str]:
        """Solve dengan 2Captcha - Image CAPTCHA."""
        try:
            # Submit CAPTCHA
            submit_url = "http://2captcha.com/in.php"
            params = {
                "key": self.api_key,
                "method": "base64",
                "body": image_base64,
                "json": 1
            }
            
            response = requests.post(submit_url, data=params)
            result = response.json()
            
            if result['status'] != 1:
                print(f"Error submitting CAPTCHA: {result}")
                return None
            
            captcha_id = result['request']
            print(f"CAPTCHA submitted, ID: {captcha_id}")
            
            # Poll for result
            result_url = "http://2captcha.com/res.php"
            for _ in range(60):  # Try for 2 minutes
                time.sleep(5)
                
                params = {
                    "key": self.api_key,
                    "action": "get",
                    "id": captcha_id,
                    "json": 1
                }
                
                response = requests.get(result_url, params=params)
                result = response.json()
                
                if result['status'] == 1:
                    print(f"CAPTCHA solved: {result['request']}")
                    return result['request']
                elif result['request'] != 'CAPCHA_NOT_READY':
                    print(f"Error solving CAPTCHA: {result}")
                    return None
            
            print("CAPTCHA solving timeout")
            return None
            
        except Exception as e:
            print(f"Error in 2captcha image solver: {e}")
            return None
    
    def _solve_2captcha_recaptcha(self, site_key: str, page_url: str) -> Optional[str]:
        """Solve dengan 2Captcha - reCAPTCHA v2."""
        try:
            # Submit CAPTCHA
            submit_url = "http://2captcha.com/in.php"
            params = {
                "key": self.api_key,
                "method": "userrecaptcha",
                "googlekey": site_key,
                "pageurl": page_url,
                "json": 1
            }
            
            response = requests.post(submit_url, data=params)
            result = response.json()
            
            if result['status'] != 1:
                print(f"Error submitting reCAPTCHA: {result}")
                return None
            
            captcha_id = result['request']
            print(f"reCAPTCHA submitted, ID: {captcha_id}")
            
            # Poll for result
            result_url = "http://2captcha.com/res.php"
            for _ in range(60):
                time.sleep(5)
                
                params = {
                    "key": self.api_key,
                    "action": "get",
                    "id": captcha_id,
                    "json": 1
                }
                
                response = requests.get(result_url, params=params)
                result = response.json()
                
                if result['status'] == 1:
                    print(f"reCAPTCHA solved!")
                    return result['request']
                elif result['request'] != 'CAPCHA_NOT_READY':
                    print(f"Error solving reCAPTCHA: {result}")
                    return None
            
            print("reCAPTCHA solving timeout")
            return None
            
        except Exception as e:
            print(f"Error in 2captcha recaptcha solver: {e}")
            return None
    
    def _solve_2captcha_funcaptcha(self, public_key: str, page_url: str) -> Optional[str]:
        """Solve dengan 2Captcha - FunCaptcha (TikTok uses this)."""
        try:
            # Submit CAPTCHA
            submit_url = "http://2captcha.com/in.php"
            params = {
                "key": self.api_key,
                "method": "funcaptcha",
                "publickey": public_key,
                "pageurl": page_url,
                "json": 1
            }
            
            response = requests.post(submit_url, data=params)
            result = response.json()
            
            if result['status'] != 1:
                print(f"Error submitting FunCaptcha: {result}")
                return None
            
            captcha_id = result['request']
            print(f"FunCaptcha submitted, ID: {captcha_id}")
            
            # Poll for result
            result_url = "http://2captcha.com/res.php"
            for _ in range(120):  # FunCaptcha might take longer
                time.sleep(5)
                
                params = {
                    "key": self.api_key,
                    "action": "get",
                    "id": captcha_id,
                    "json": 1
                }
                
                response = requests.get(result_url, params=params)
                result = response.json()
                
                if result['status'] == 1:
                    print(f"FunCaptcha solved!")
                    return result['request']
                elif result['request'] != 'CAPCHA_NOT_READY':
                    print(f"Error solving FunCaptcha: {result}")
                    return None
            
            print("FunCaptcha solving timeout")
            return None
            
        except Exception as e:
            print(f"Error in 2captcha funcaptcha solver: {e}")
            return None


def detect_captcha(page) -> dict:
    """Detect jenis CAPTCHA yang muncul di halaman."""
    captcha_info = {
        'detected': False,
        'type': None,
        'data': {}
    }
    
    try:
        # Check untuk berbagai selector CAPTCHA TikTok
        captcha_selectors = [
            "iframe[src*='captcha']",
            "[id*='captcha']",
            "[class*='captcha']",
            "iframe[title*='verification']",
            ".verify-container",
            "#verify-bar-box",
            "text=Verify",
            "text=verification",
            "text=captcha"
        ]
        
        for selector in captcha_selectors:
            try:
                if page.locator(selector).is_visible(timeout=2000):
                    captcha_info['detected'] = True
                    print(f"⚠️ CAPTCHA detected with selector: {selector}")
                    
                    # Try to identify CAPTCHA type
                    page_content = page.content()
                    
                    if 'funcaptcha' in page_content.lower() or 'arkoselabs' in page_content.lower():
                        captcha_info['type'] = 'funcaptcha'
                        # Try to extract public key
                        try:
                            public_key = page.evaluate("""
                                () => {
                                    const scripts = Array.from(document.querySelectorAll('script'));
                                    for (let script of scripts) {
                                        const match = script.innerHTML.match(/public_key["']?\s*:\s*["']([^"']+)/);
                                        if (match) return match[1];
                                    }
                                    return null;
                                }
                            """)
                            if public_key:
                                captcha_info['data']['public_key'] = public_key
                        except:
                            pass
                    
                    elif 'recaptcha' in page_content.lower():
                        captcha_info['type'] = 'recaptcha'
                        # Try to extract site key
                        try:
                            site_key = page.evaluate("""
                                () => {
                                    const element = document.querySelector('[data-sitekey]');
                                    return element ? element.getAttribute('data-sitekey') : null;
                                }
                            """)
                            if site_key:
                                captcha_info['data']['site_key'] = site_key
                        except:
                            pass
                    
                    else:
                        captcha_info['type'] = 'image'
                    
                    break
            except:
                continue
        
    except Exception as e:
        print(f"Error detecting CAPTCHA: {e}")
    
    return captcha_info


def handle_captcha(page, solver: CaptchaSolver, max_retries=3) -> bool:
    """Handle CAPTCHA dengan automatic solving atau manual fallback."""
    
    for attempt in range(max_retries):
        print(f"\n🔍 Checking for CAPTCHA (attempt {attempt + 1}/{max_retries})...")
        
        captcha_info = detect_captcha(page)
        
        if not captcha_info['detected']:
            print("✓ No CAPTCHA detected")
            return True
        
        print(f"⚠️ CAPTCHA detected: {captcha_info['type']}")
        
        # Try automatic solving
        if captcha_info['type'] == 'funcaptcha' and 'public_key' in captcha_info['data']:
            print("🤖 Attempting automatic FunCaptcha solving...")
            public_key = captcha_info['data']['public_key']
            page_url = page.url
            
            token = solver.solve_funcaptcha(public_key, page_url)
            
            if token:
                # Inject token into page
                try:
                    page.evaluate(f"""
                        (token) => {{
                            window.parent.postMessage(JSON.stringify({{
                                eventId: 'challenge-complete',
                                payload: {{
                                    sessionToken: token
                                }}
                            }}), '*');
                        }}
                    """, token)
                    
                    time.sleep(3)
                    
                    # Check if CAPTCHA is solved
                    if not detect_captcha(page)['detected']:
                        print("✓ CAPTCHA solved automatically!")
                        return True
                except Exception as e:
                    print(f"Error injecting token: {e}")
        
        elif captcha_info['type'] == 'recaptcha' and 'site_key' in captcha_info['data']:
            print("🤖 Attempting automatic reCAPTCHA solving...")
            site_key = captcha_info['data']['site_key']
            page_url = page.url
            
            token = solver.solve_recaptcha_v2(site_key, page_url)
            
            if token:
                try:
                    page.evaluate(f"""
                        document.getElementById('g-recaptcha-response').innerHTML = '{token}';
                    """)
                    
                    time.sleep(2)
                    
                    if not detect_captcha(page)['detected']:
                        print("✓ CAPTCHA solved automatically!")
                        return True
                except Exception as e:
                    print(f"Error injecting reCAPTCHA token: {e}")
        
        # Fallback to manual solving
        print("\n" + "="*60)
        print("❌ Automatic solving failed or not available")
        print("👤 Please solve the CAPTCHA manually in the browser")
        print("="*60)
        
        input("Press Enter after solving the CAPTCHA...")
        
        time.sleep(2)
        
        # Check if solved
        if not detect_captcha(page)['detected']:
            print("✓ CAPTCHA solved manually!")
            return True
    
    print(f"✗ Failed to solve CAPTCHA after {max_retries} attempts")
    return False


def setup_stealth_browser(playwright):
    """Setup browser dengan anti-deteksi."""
    user_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    ]
    
    browser = playwright.chromium.launch(
        headless=False,
        args=[
            '--disable-blink-features=AutomationControlled',
            '--disable-dev-shm-usage',
            '--no-sandbox',
        ]
    )
    
    context = browser.new_context(
        user_agent=random.choice(user_agents),
        viewport={"width": 1920, "height": 1080},
        locale="en-US",
        timezone_id="America/New_York",
    )
    
    return browser, context


def inject_stealth_scripts(page):
    """Inject anti-detection scripts."""
    stealth_js = """
    Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
    Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
    Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
    window.chrome = {runtime: {}};
    """
    page.add_init_script(stealth_js)


def scrape_tiktok_account(page, account, captcha_solver):
    """Scrape TikTok account dengan CAPTCHA handling."""
    try:
        url = f"https://tiktok.com/{account}?is_from_webapp=1&sender_device=pc"
        
        print(f"\n{'='*60}")
        print(f"Navigating to: {url}")
        print(f"{'='*60}")
        
        page.goto(url, wait_until='domcontentloaded', timeout=30000)
        time.sleep(random.uniform(3, 5))
        
        # Check for CAPTCHA
        if not handle_captcha(page, captcha_solver):
            print(f"✗ Could not bypass CAPTCHA for {account}")
            return None
        
        # Random human-like behavior
        page.mouse.move(random.randint(100, 1000), random.randint(100, 800))
        time.sleep(random.uniform(1, 2))
        
        # Wait for content
        page.wait_for_selector("xpath=//*[@id='main-content-others_homepage']", timeout=15000)
        
        # Extract data
        main_content = page.locator("xpath=//*[@id='main-content-others_homepage']")
        creator = main_content.locator("xpath=/div/div[1]/div[1]")
        
        data = {}
        try:
            data['creator_photo'] = creator.locator("xpath=/div[1]/div/span/img").get_attribute("src") or ""
        except: data['creator_photo'] = ""
        
        try:
            data['creator_username'] = creator.locator("xpath=/div[2]/div[1]/div/div/h1").text_content() or ""
        except: data['creator_username'] = account
        
        try:
            data['creator_name'] = creator.locator("xpath=/div[2]/div[1]/div/h2").text_content() or ""
        except: data['creator_name'] = ""
        
        try:
            data['creator_following'] = creator.locator("xpath=/div[2]/div[3]/h3/div[1]").text_content() or ""
        except: data['creator_following'] = ""
        
        try:
            data['creator_followers'] = creator.locator("xpath=/div[2]/div[3]/h3/div[2]").text_content() or ""
        except: data['creator_followers'] = ""
        
        try:
            data['creator_likes'] = creator.locator("xpath=/div[2]/div[3]/h3/div[3]").text_content() or ""
        except: data['creator_likes'] = ""
        
        try:
            bio = creator.locator("xpath=/div[2]/div[3]/h2").text_content() or ""
            data['creator_bio'] = bio.replace("\n", " /n ").replace("\r", " /n ")
        except: data['creator_bio'] = ""
        
        try:
            data['creator_links'] = creator.locator("xpath=/div[2]/div[3]/div/a/span").text_content() or ""
        except: data['creator_links'] = ""
        
        return data
        
    except Exception as e:
        print(f"Error scraping {account}: {e}")
        return None


def save_to_csv(data, filename="tiktok.csv"):
    """Save data to CSV."""
    file_exists = os.path.exists(filename)
    
    with open(filename, "a", newline="", encoding="utf-8") as file:
        fieldnames = ["creator_photo", "creator_username", "creator_name", 
                     "creator_following", "creator_followers", "creator_likes", 
                     "creator_bio", "creator_links"]
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        
        if not file_exists:
            writer.writeheader()
        
        writer.writerow(data)


def main():
    # Initialize CAPTCHA solver
    # Change service to "2captcha", "anticaptcha", or "capsolver"
    captcha_solver = CaptchaSolver(service="2captcha", api_key=TWOCAPTCHA_API_KEY)
    
    acc_list = ['@juventus', '@fcbayern', '@fcbarcelona', '@realmadrid', '@manutd']
    
    with sync_playwright() as p:
        browser, context = setup_stealth_browser(p)
        page = context.new_page()
        inject_stealth_scripts(page)
        
        for i, account in enumerate(acc_list):
            print(f"\n{'='*60}")
            print(f"[{i+1}/{len(acc_list)}] Scraping {account}")
            print(f"{'='*60}")
            
            data = scrape_tiktok_account(page, account, captcha_solver)
            
            if data:
                save_to_csv(data)
                print(f"✓ Successfully scraped and saved {account}")
            else:
                print(f"✗ Failed to scrape {account}")
            
            # Random delay between accounts
            if i < len(acc_list) - 1:
                delay = random.uniform(5, 15)
                print(f"\n⏳ Waiting {delay:.1f} seconds before next account...")
                time.sleep(delay)
        
        print(f"\n{'='*60}")
        print("✓ Scraping completed!")
        print(f"{'='*60}")
        
        browser.close()


if __name__ == "__main__":
    main()