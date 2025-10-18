#!/usr/bin/env python3
"""
Advanced Cloudflare Bypasser with Multiple Strategies
Implements various methods to bypass anti-bot protection for legitimate documentation scraping.
"""

import os
import sys
import json
import time
import random
import logging
import subprocess
from typing import Dict, Optional, List, Union
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup
from pathlib import Path

# Strategy imports (installed as needed)
try:
    import cloudscraper
    CLOUDSCRAPER_AVAILABLE = True
except ImportError:
    CLOUDSCRAPER_AVAILABLE = False

try:
    import undetected_chromedriver as uc
    UC_AVAILABLE = True
except ImportError:
    UC_AVAILABLE = False

try:
    from seleniumbase import Driver
    SELENIUMBASE_AVAILABLE = True
except ImportError:
    SELENIUMBASE_AVAILABLE = False

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False


class CloudflareBypasser:
    """Multi-strategy Cloudflare bypass implementation"""

    def __init__(self, strategy: str = 'auto', proxy: Optional[str] = None,
                 flaresolverr_host: str = 'localhost', flaresolverr_port: int = 8191):
        """
        Initialize CloudflareBypasser with specified strategy

        Args:
            strategy: One of 'auto', 'flaresolverr', 'undetected', 'seleniumbase',
                     'playwright', 'cloudscraper', 'requests'
            proxy: Optional proxy URL
            flaresolverr_host: Host for FlareSolverr service
            flaresolverr_port: Port for FlareSolverr service
        """
        self.strategy = strategy
        self.proxy = proxy
        self.flaresolverr_url = f'http://{flaresolverr_host}:{flaresolverr_port}/v1'
        self.logger = self._setup_logging()

        # Initialize storage for cookies and session data
        self.cookies = {}
        self.user_agent = None
        self.driver = None

    def _setup_logging(self):
        """Setup logging configuration"""
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
        return logging.getLogger(__name__)

    def fetch(self, url: str, method: str = 'GET', data: Optional[Dict] = None,
              headers: Optional[Dict] = None, max_retries: int = 3) -> Optional[Dict]:
        """
        Fetch content from URL using selected strategy

        Returns:
            Dict with keys: 'success', 'html', 'cookies', 'status_code', 'headers'
        """
        if self.strategy == 'auto':
            return self._auto_fetch(url, method, data, headers, max_retries)

        strategies = {
            'flaresolverr': self._fetch_flaresolverr,
            'undetected': self._fetch_undetected,
            'seleniumbase': self._fetch_seleniumbase,
            'playwright': self._fetch_playwright,
            'cloudscraper': self._fetch_cloudscraper,
            'requests': self._fetch_requests
        }

        if self.strategy in strategies:
            return strategies[self.strategy](url, method, data, headers, max_retries)
        else:
            self.logger.error(f"Unknown strategy: {self.strategy}")
            return None

    def _auto_fetch(self, url: str, method: str, data: Optional[Dict],
                    headers: Optional[Dict], max_retries: int) -> Optional[Dict]:
        """Auto-detect best strategy based on available libraries and try in order"""
        strategies = []

        # Priority order based on effectiveness
        if self._is_flaresolverr_available():
            strategies.append(('flaresolverr', self._fetch_flaresolverr))
        if UC_AVAILABLE:
            strategies.append(('undetected', self._fetch_undetected))
        if SELENIUMBASE_AVAILABLE:
            strategies.append(('seleniumbase', self._fetch_seleniumbase))
        if PLAYWRIGHT_AVAILABLE:
            strategies.append(('playwright', self._fetch_playwright))
        if CLOUDSCRAPER_AVAILABLE:
            strategies.append(('cloudscraper', self._fetch_cloudscraper))
        strategies.append(('requests', self._fetch_requests))

        for strategy_name, strategy_func in strategies:
            self.logger.info(f"Trying strategy: {strategy_name}")
            try:
                result = strategy_func(url, method, data, headers, max_retries)
                if result and result['success']:
                    self.logger.info(f"Success with strategy: {strategy_name}")
                    return result
            except Exception as e:
                self.logger.warning(f"Strategy {strategy_name} failed: {e}")
                continue

        self.logger.error("All strategies failed")
        return None

    def _is_flaresolverr_available(self) -> bool:
        """Check if FlareSolverr service is running"""
        try:
            response = requests.get(self.flaresolverr_url.replace('/v1', '/health'), timeout=2)
            return response.status_code == 200
        except:
            return False

    def _fetch_flaresolverr(self, url: str, method: str, data: Optional[Dict],
                           headers: Optional[Dict], max_retries: int) -> Optional[Dict]:
        """Fetch using FlareSolverr proxy service"""
        self.logger.info(f"Using FlareSolverr for {url}")

        payload = {
            "cmd": f"request.{method.lower()}",
            "url": url,
            "maxTimeout": 60000
        }

        if data and method == 'POST':
            if isinstance(data, dict):
                payload["postData"] = "&".join([f"{k}={v}" for k, v in data.items()])
            else:
                payload["postData"] = data

        if self.proxy:
            payload["proxy"] = {"url": self.proxy}

        for attempt in range(max_retries):
            try:
                response = requests.post(
                    self.flaresolverr_url,
                    headers={'Content-Type': 'application/json'},
                    json=payload,
                    timeout=70
                )

                if response.status_code == 200:
                    result = response.json()
                    if result['status'] == 'ok':
                        solution = result['solution']
                        return {
                            'success': True,
                            'html': solution['response'],
                            'cookies': solution.get('cookies', []),
                            'status_code': solution.get('status', 200),
                            'headers': solution.get('headers', {}),
                            'user_agent': solution.get('userAgent')
                        }
                    else:
                        self.logger.warning(f"FlareSolverr error: {result.get('message')}")
            except Exception as e:
                self.logger.error(f"FlareSolverr attempt {attempt + 1} failed: {e}")
                time.sleep(2 ** attempt)

        return {'success': False}

    def _fetch_undetected(self, url: str, method: str, data: Optional[Dict],
                         headers: Optional[Dict], max_retries: int) -> Optional[Dict]:
        """Fetch using undetected-chromedriver"""
        if not UC_AVAILABLE:
            self.logger.error("undetected-chromedriver not installed")
            return {'success': False}

        self.logger.info(f"Using undetected-chromedriver for {url}")

        try:
            if not self.driver:
                options = uc.ChromeOptions()
                options.add_argument('--disable-blink-features=AutomationControlled')
                options.add_argument('--disable-dev-shm-usage')
                options.add_argument('--no-sandbox')
                options.add_argument('--disable-gpu')
                options.add_argument('--window-size=1920,1080')

                if self.proxy:
                    options.add_argument(f'--proxy-server={self.proxy}')

                self.driver = uc.Chrome(options=options, version_main=None)
                self.driver.set_page_load_timeout(30)
                self.driver.implicitly_wait(10)

            self.driver.get(url)
            time.sleep(random.uniform(3, 5))  # Wait for any challenges

            # Scroll to simulate human behavior
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
            time.sleep(random.uniform(1, 2))

            # Get cookies
            cookies = self.driver.get_cookies()

            # Get page source
            html = self.driver.page_source

            return {
                'success': True,
                'html': html,
                'cookies': cookies,
                'status_code': 200,
                'headers': {},
                'user_agent': self.driver.execute_script("return navigator.userAgent;")
            }

        except Exception as e:
            self.logger.error(f"Undetected ChromeDriver error: {e}")
            return {'success': False}

    def _fetch_seleniumbase(self, url: str, method: str, data: Optional[Dict],
                           headers: Optional[Dict], max_retries: int) -> Optional[Dict]:
        """Fetch using SeleniumBase with undetected mode"""
        if not SELENIUMBASE_AVAILABLE:
            self.logger.error("seleniumbase not installed")
            return {'success': False}

        self.logger.info(f"Using SeleniumBase for {url}")

        try:
            driver = Driver(uc=True, headless=True)

            if self.proxy:
                driver = Driver(uc=True, headless=True, proxy=self.proxy)

            driver.get(url)
            time.sleep(random.uniform(3, 5))

            # Get page content
            html = driver.page_source
            cookies = driver.get_cookies()

            driver.quit()

            return {
                'success': True,
                'html': html,
                'cookies': cookies,
                'status_code': 200,
                'headers': {},
                'user_agent': driver.execute_script("return navigator.userAgent;")
            }

        except Exception as e:
            self.logger.error(f"SeleniumBase error: {e}")
            return {'success': False}

    def _fetch_playwright(self, url: str, method: str, data: Optional[Dict],
                         headers: Optional[Dict], max_retries: int) -> Optional[Dict]:
        """Fetch using Playwright with stealth plugin"""
        if not PLAYWRIGHT_AVAILABLE:
            self.logger.error("playwright not installed")
            return {'success': False}

        self.logger.info(f"Using Playwright for {url}")

        try:
            with sync_playwright() as p:
                browser_args = ['--disable-blink-features=AutomationControlled']

                if self.proxy:
                    browser = p.chromium.launch(
                        headless=True,
                        args=browser_args,
                        proxy={"server": self.proxy}
                    )
                else:
                    browser = p.chromium.launch(headless=True, args=browser_args)

                context = browser.new_context(
                    viewport={'width': 1920, 'height': 1080},
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                )

                page = context.new_page()

                # Add stealth scripts
                page.add_init_script("""
                    Object.defineProperty(navigator, 'webdriver', {
                        get: () => undefined
                    });
                    window.chrome = { runtime: {} };
                    Object.defineProperty(navigator, 'plugins', {
                        get: () => [1, 2, 3, 4, 5]
                    });
                    Object.defineProperty(navigator, 'languages', {
                        get: () => ['en-US', 'en']
                    });
                """)

                page.goto(url, wait_until='networkidle')
                time.sleep(random.uniform(2, 4))

                # Scroll to simulate human behavior
                page.evaluate("window.scrollTo(0, document.body.scrollHeight/2)")

                html = page.content()
                cookies = context.cookies()

                browser.close()

                return {
                    'success': True,
                    'html': html,
                    'cookies': cookies,
                    'status_code': 200,
                    'headers': {},
                    'user_agent': page.evaluate("navigator.userAgent")
                }

        except Exception as e:
            self.logger.error(f"Playwright error: {e}")
            return {'success': False}

    def _fetch_cloudscraper(self, url: str, method: str, data: Optional[Dict],
                           headers: Optional[Dict], max_retries: int) -> Optional[Dict]:
        """Fetch using cloudscraper library"""
        if not CLOUDSCRAPER_AVAILABLE:
            self.logger.error("cloudscraper not installed")
            return {'success': False}

        self.logger.info(f"Using cloudscraper for {url}")

        try:
            scraper = cloudscraper.create_scraper()

            if self.proxy:
                proxies = {'http': self.proxy, 'https': self.proxy}
                scraper.proxies.update(proxies)

            if method == 'GET':
                response = scraper.get(url, headers=headers)
            else:
                response = scraper.post(url, data=data, headers=headers)

            if response.status_code == 200:
                return {
                    'success': True,
                    'html': response.text,
                    'cookies': response.cookies.get_dict(),
                    'status_code': response.status_code,
                    'headers': dict(response.headers),
                    'user_agent': response.request.headers.get('User-Agent')
                }
            else:
                self.logger.warning(f"Cloudscraper returned status {response.status_code}")
                return {'success': False}

        except Exception as e:
            self.logger.error(f"Cloudscraper error: {e}")
            return {'success': False}

    def _fetch_requests(self, url: str, method: str, data: Optional[Dict],
                       headers: Optional[Dict], max_retries: int) -> Optional[Dict]:
        """Basic fetch using requests library with enhanced headers"""
        self.logger.info(f"Using basic requests for {url}")

        if not headers:
            headers = {}

        # Enhanced headers to avoid detection
        headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0'
        })

        session = requests.Session()
        if self.proxy:
            session.proxies = {'http': self.proxy, 'https': self.proxy}

        for attempt in range(max_retries):
            try:
                if method == 'GET':
                    response = session.get(url, headers=headers, timeout=30)
                else:
                    response = session.post(url, data=data, headers=headers, timeout=30)

                if response.status_code == 200:
                    return {
                        'success': True,
                        'html': response.text,
                        'cookies': response.cookies.get_dict(),
                        'status_code': response.status_code,
                        'headers': dict(response.headers),
                        'user_agent': headers['User-Agent']
                    }
                elif response.status_code == 403:
                    self.logger.warning(f"403 Forbidden - likely Cloudflare block")
                    return {'success': False}
                else:
                    self.logger.warning(f"Status code: {response.status_code}")

            except Exception as e:
                self.logger.error(f"Request attempt {attempt + 1} failed: {e}")
                time.sleep(2 ** attempt)

        return {'success': False}

    def cleanup(self):
        """Clean up any resources"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass


def install_dependencies():
    """Install all optional dependencies"""
    dependencies = [
        'cloudscraper',
        'undetected-chromedriver',
        'seleniumbase',
        'playwright'
    ]

    for dep in dependencies:
        print(f"Installing {dep}...")
        subprocess.run([sys.executable, '-m', 'pip', 'install', dep], check=False)

    # Install playwright browsers
    print("Installing Playwright browsers...")
    subprocess.run([sys.executable, '-m', 'playwright', 'install'], check=False)


def test_bypasser(url: str = "https://platform.openai.com/docs/"):
    """Test the CloudflareBypasser with different strategies"""
    print("\n" + "="*60)
    print("CLOUDFLARE BYPASSER TEST")
    print("="*60)
    print(f"Target URL: {url}\n")

    strategies = ['flaresolverr', 'undetected', 'seleniumbase', 'playwright', 'cloudscraper', 'requests']

    for strategy in strategies:
        print(f"\nTesting strategy: {strategy}")
        print("-" * 40)

        bypasser = CloudflareBypasser(strategy=strategy)
        result = bypasser.fetch(url)

        if result and result['success']:
            print(f"✓ SUCCESS")
            print(f"  - HTML length: {len(result['html'])} chars")
            print(f"  - Cookies: {len(result.get('cookies', []))} cookies")

            # Check if we actually got past Cloudflare
            if "Checking your browser" in result['html']:
                print("  ⚠️  Still showing Cloudflare challenge page")
            elif "Enable JavaScript and cookies" in result['html']:
                print("  ⚠️  JavaScript challenge detected")
            else:
                # Parse and check for actual content
                soup = BeautifulSoup(result['html'], 'html.parser')
                title = soup.find('title')
                if title:
                    print(f"  - Page title: {title.text[:50]}...")
                else:
                    print("  - No title found")
        else:
            print(f"✗ FAILED")

        bypasser.cleanup()

    print("\n" + "="*60)
    print("Using AUTO strategy (will try all available methods)")
    print("="*60)

    auto_bypasser = CloudflareBypasser(strategy='auto')
    result = auto_bypasser.fetch(url)

    if result and result['success']:
        print(f"✓ AUTO SUCCESS")
        soup = BeautifulSoup(result['html'], 'html.parser')
        title = soup.find('title')
        if title:
            print(f"Page title: {title.text}")
    else:
        print(f"✗ AUTO FAILED - All strategies unsuccessful")

    auto_bypasser.cleanup()


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Cloudflare Bypasser with multiple strategies')
    parser.add_argument('--install', action='store_true', help='Install all dependencies')
    parser.add_argument('--test', action='store_true', help='Test all strategies')
    parser.add_argument('--url', help='URL to fetch')
    parser.add_argument('--strategy', default='auto',
                       choices=['auto', 'flaresolverr', 'undetected', 'seleniumbase',
                               'playwright', 'cloudscraper', 'requests'],
                       help='Strategy to use')

    args = parser.parse_args()

    if args.install:
        install_dependencies()
    elif args.test:
        test_bypasser(args.url if args.url else "https://platform.openai.com/docs/")
    elif args.url:
        bypasser = CloudflareBypasser(strategy=args.strategy)
        result = bypasser.fetch(args.url)

        if result and result['success']:
            print(f"Success! Retrieved {len(result['html'])} chars")
            # Save to file
            with open('output.html', 'w', encoding='utf-8') as f:
                f.write(result['html'])
            print("Saved to output.html")
        else:
            print("Failed to retrieve content")

        bypasser.cleanup()
    else:
        parser.print_help()