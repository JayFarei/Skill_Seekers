#!/usr/bin/env python3
"""
Enhanced Documentation to Claude Skill Converter with JavaScript Support
Handles both static HTML and JavaScript-rendered documentation sites.

Usage:
    python3 doc_scraper_js.py --config configs/openai.json
    python3 doc_scraper_js.py --config configs/openai.json --js-render
"""

import os
import sys
import json
import time
import re
import argparse
import hashlib
import requests
from pathlib import Path
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from collections import deque, defaultdict

# Optional JavaScript rendering support
try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import TimeoutException, WebDriverException
    from webdriver_manager.chrome import ChromeDriverManager
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False


class EnhancedDocToSkillConverter:
    def __init__(self, config, use_js_rendering=False):
        self.config = config
        self.name = config['name']
        self.base_url = config['base_url']
        self.use_js_rendering = use_js_rendering

        # Paths
        self.data_dir = f"output/{self.name}_data"
        self.skill_dir = f"output/{self.name}"

        # State
        self.visited_urls = set()
        start_urls = config.get('start_urls', [self.base_url])
        self.pending_urls = deque(start_urls)
        self.pages = []

        # Create directories
        os.makedirs(f"{self.data_dir}/pages", exist_ok=True)
        os.makedirs(f"{self.skill_dir}/references", exist_ok=True)
        os.makedirs(f"{self.skill_dir}/scripts", exist_ok=True)
        os.makedirs(f"{self.skill_dir}/assets", exist_ok=True)

        # Initialize Selenium driver if needed
        self.driver = None
        if self.use_js_rendering:
            if not SELENIUM_AVAILABLE:
                print("⚠️  Selenium not installed! Installing now...")
                os.system("pip install selenium")
                print("Please restart the script after installation.")
                sys.exit(1)
            self.setup_driver()

    def setup_driver(self):
        """Setup Selenium Chrome driver for JavaScript rendering"""
        try:
            chrome_options = Options()
            chrome_options.add_argument('--headless')  # Run in background
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')

            # Disable automation flags to avoid detection
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)

            # Use webdriver-manager to automatically download and manage chromedriver
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            print("✓ Selenium Chrome driver initialized with webdriver-manager")
        except WebDriverException as e:
            print(f"⚠️  Chrome driver setup failed: {e}")
            print("\nTo fix this:")
            print("1. Make sure Chrome or Chromium browser is installed")
            print("2. The script will automatically download the correct chromedriver")
            sys.exit(1)

    def cleanup(self):
        """Clean up resources"""
        if self.driver:
            self.driver.quit()

    def is_valid_url(self, url):
        """Check if URL should be scraped"""
        parsed = urlparse(url)
        base_parsed = urlparse(self.base_url)

        # Must be same domain
        if parsed.netloc != base_parsed.netloc:
            return False

        # Check include patterns
        includes = self.config.get('url_patterns', {}).get('include', [])
        if includes and not any(pattern in url for pattern in includes):
            return False

        # Check exclude patterns
        excludes = self.config.get('url_patterns', {}).get('exclude', [])
        if excludes and any(pattern in url for pattern in excludes):
            return False

        return True

    def extract_content(self, soup, url):
        """Extract content from BeautifulSoup object"""
        selectors = self.config.get('selectors', {})

        # Extract title
        title_elem = soup.select_one(selectors.get('title', 'h1'))
        title = title_elem.get_text(strip=True) if title_elem else 'Untitled'

        # Extract main content
        main_selector = selectors.get('main_content', 'main, article, div[role="main"]')
        main_content = None

        # Try multiple selectors if the first doesn't work
        for selector in main_selector.split(','):
            main_content = soup.select_one(selector.strip())
            if main_content:
                break

        if not main_content:
            # For JS-rendered sites, try broader selectors
            if self.use_js_rendering:
                main_content = soup.select_one('body')

        content = ""
        code_blocks = []
        links = []

        if main_content:
            # Extract text content
            content = main_content.get_text(separator='\n', strip=True)

            # Extract code blocks
            code_selector = selectors.get('code_blocks', 'pre code, pre')
            for code in main_content.select(code_selector):
                code_text = code.get_text(strip=True)
                if code_text:
                    # Try to detect language
                    lang = self.detect_language(code)
                    code_blocks.append({
                        'code': code_text[:1000],  # Limit size
                        'language': lang
                    })

            # Extract links
            for link in main_content.select('a[href]'):
                href = link.get('href')
                if href:
                    full_url = urljoin(url, href)
                    if self.is_valid_url(full_url):
                        links.append(full_url)

        return {
            'url': url,
            'title': title,
            'content': content[:5000],  # Limit content size
            'code_blocks': code_blocks[:10],  # Limit code blocks
            'links': list(set(links))[:50]  # Unique links, limited
        }

    def detect_language(self, code_elem):
        """Detect programming language from code element"""
        # Check for class attributes
        classes = code_elem.get('class', [])
        for cls in classes:
            if 'language-' in cls:
                return cls.replace('language-', '')
            if 'lang-' in cls:
                return cls.replace('lang-', '')

        # Check parent pre element
        parent = code_elem.parent
        if parent and parent.name == 'pre':
            classes = parent.get('class', [])
            for cls in classes:
                if 'language-' in cls:
                    return cls.replace('language-', '')

        # Heuristic detection
        code_text = code_elem.get_text()
        if 'def ' in code_text or 'import ' in code_text or 'from ' in code_text:
            return 'python'
        elif 'const ' in code_text or 'let ' in code_text or '=>' in code_text:
            return 'javascript'
        elif 'func ' in code_text or 'var ' in code_text or 'extends ' in code_text:
            return 'gdscript'
        elif '#include' in code_text or 'int main' in code_text:
            return 'cpp'
        elif 'public class' in code_text or 'private ' in code_text:
            return 'java'
        elif '<?php' in code_text or 'function ' in code_text:
            return 'php'
        elif 'fn ' in code_text or 'mut ' in code_text or 'impl ' in code_text:
            return 'rust'
        elif 'package ' in code_text or 'func (' in code_text:
            return 'go'

        return 'text'

    def scrape_page_static(self, url):
        """Scrape using traditional requests method"""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        return BeautifulSoup(response.content, 'html.parser')

    def scrape_page_js(self, url):
        """Scrape using Selenium for JavaScript rendering"""
        try:
            self.driver.get(url)

            # Wait for content to load
            wait_selector = self.config.get('js_wait_selector', 'main, article, div[role="main"], body')
            wait_time = self.config.get('js_wait_time', 5)

            try:
                WebDriverWait(self.driver, wait_time).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, wait_selector))
                )
            except TimeoutException:
                print(f"  ⚠️  Timeout waiting for content on {url}")

            # Additional wait for dynamic content
            time.sleep(self.config.get('js_extra_wait', 2))

            # Get the rendered HTML
            html = self.driver.page_source
            return BeautifulSoup(html, 'html.parser')

        except WebDriverException as e:
            print(f"  ✗ Selenium error: {e}")
            raise

    def scrape_page(self, url):
        """Scrape a single page"""
        try:
            print(f"  {url}")

            # Choose scraping method
            if self.use_js_rendering:
                soup = self.scrape_page_js(url)
            else:
                soup = self.scrape_page_static(url)

            page = self.extract_content(soup, url)

            # Check if we got content
            if not page['content'] or len(page['content']) < 100:
                print(f"  ⚠️  No content: {url}")

            self.save_page(page)
            self.pages.append(page)

            # Add new URLs
            for link in page['links']:
                if link not in self.visited_urls and link not in self.pending_urls:
                    self.pending_urls.append(link)

            # Rate limiting
            if not self.use_js_rendering:
                time.sleep(self.config.get('rate_limit', 0.5))

            return True

        except Exception as e:
            print(f"  ✗ Error: {e}")
            return False

    def save_page(self, page):
        """Save page data to JSON"""
        # Create filename from URL
        url_hash = hashlib.md5(page['url'].encode()).hexdigest()[:8]
        filename = f"{self.data_dir}/pages/{url_hash}.json"

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(page, f, indent=2, ensure_ascii=False)

    def scrape_all(self):
        """Main scraping loop"""
        max_pages = self.config.get('max_pages', 500)

        while self.pending_urls and len(self.visited_urls) < max_pages:
            url = self.pending_urls.popleft()

            if url in self.visited_urls:
                continue

            self.visited_urls.add(url)
            self.scrape_page(url)

        # Save summary
        summary = {
            'name': self.name,
            'base_url': self.base_url,
            'total_pages': len(self.visited_urls),
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'js_rendering': self.use_js_rendering
        }

        with open(f"{self.data_dir}/summary.json", 'w') as f:
            json.dump(summary, f, indent=2)

        print(f"\n✅ Scraped {len(self.visited_urls)} pages")

    def load_data(self):
        """Load previously scraped data"""
        self.pages = []
        pages_dir = f"{self.data_dir}/pages"

        if not os.path.exists(pages_dir):
            return False

        for filename in os.listdir(pages_dir):
            if filename.endswith('.json'):
                with open(f"{pages_dir}/{filename}", 'r', encoding='utf-8') as f:
                    self.pages.append(json.load(f))

        return len(self.pages) > 0

    def build_skill(self):
        """Build the skill from scraped data"""
        if not self.pages:
            print("✗ No scraped data found!")
            return

        print(f"  ✓ Loaded {len(self.pages)} pages")

        # Categorize pages
        categories = self.categorize_pages()
        print(f"\n  ✓ Created {len(categories)} categories")

        # Create reference files
        for category, pages in categories.items():
            self.create_reference_file(category, pages)

        # Create index
        self.create_index(categories)

        # Create SKILL.md
        self.create_skill_md(categories)

        print(f"\n✅ Skill built: {self.skill_dir}/")

    def categorize_pages(self):
        """Categorize pages based on URL and content"""
        categories = defaultdict(list)
        category_config = self.config.get('categories', {})

        for page in self.pages:
            assigned = False

            # Check each category
            for category, keywords in category_config.items():
                score = 0

                # Check URL
                for keyword in keywords:
                    if keyword.lower() in page['url'].lower():
                        score += 3
                    if keyword.lower() in page['title'].lower():
                        score += 2
                    if keyword.lower() in page['content'].lower()[:500]:
                        score += 1

                if score >= 2:  # Threshold for categorization
                    categories[category].append(page)
                    assigned = True
                    break

            if not assigned:
                categories['other'].append(page)

        return categories

    def create_reference_file(self, category, pages):
        """Create a reference file for a category"""
        filename = f"{self.skill_dir}/references/{category}.md"

        with open(filename, 'w', encoding='utf-8') as f:
            f.write(f"# {category.replace('_', ' ').title()}\n\n")

            for page in pages[:50]:  # Limit pages per category
                f.write(f"## {page['title']}\n\n")
                f.write(f"Source: {page['url']}\n\n")

                # Add summary of content
                content = page['content'][:500]
                if content:
                    f.write(f"{content}...\n\n")

                # Add code examples
                if page['code_blocks']:
                    f.write("### Code Examples\n\n")
                    for i, block in enumerate(page['code_blocks'][:3]):
                        lang = block.get('language', 'text')
                        f.write(f"```{lang}\n")
                        f.write(block['code'][:500])
                        f.write("\n```\n\n")

                f.write("---\n\n")

        print(f"  ✓ {category}.md ({len(pages)} pages)")

    def create_index(self, categories):
        """Create index file"""
        filename = f"{self.skill_dir}/references/index.md"

        with open(filename, 'w', encoding='utf-8') as f:
            f.write("# Reference Index\n\n")
            f.write("## Categories\n\n")

            for category in sorted(categories.keys()):
                count = len(categories[category])
                f.write(f"- [{category.replace('_', ' ').title()}]({category}.md) ({count} pages)\n")

        print(f"  ✓ index.md")

    def create_skill_md(self, categories):
        """Create the main SKILL.md file"""
        filename = f"{self.skill_dir}/SKILL.md"
        description = self.config.get('description', f"Documentation for {self.name}")

        with open(filename, 'w', encoding='utf-8') as f:
            f.write(f"# {self.name.title()} Documentation Skill\n\n")
            f.write(f"**Description**: {description}\n\n")
            f.write("## When to Use This Skill\n\n")
            f.write(f"Use this skill when working with {self.name} or when you need:\n")

            # List categories as use cases
            for category in categories.keys():
                f.write(f"- {category.replace('_', ' ').title()} guidance\n")

            f.write("\n## Available References\n\n")
            for category in sorted(categories.keys()):
                count = len(categories[category])
                f.write(f"- `references/{category}.md`: {category.replace('_', ' ').title()} ({count} pages)\n")

            # Add quick examples if we found code
            all_code_blocks = []
            for pages in categories.values():
                for page in pages:
                    all_code_blocks.extend(page.get('code_blocks', []))

            if all_code_blocks:
                f.write("\n## Quick Examples\n\n")
                # Get diverse examples
                seen_codes = set()
                examples_added = 0
                for block in all_code_blocks:
                    code_snippet = block['code'][:200]
                    if code_snippet not in seen_codes and examples_added < 5:
                        seen_codes.add(code_snippet)
                        lang = block.get('language', 'text')
                        f.write(f"```{lang}\n")
                        f.write(block['code'][:500])
                        f.write("\n```\n\n")
                        examples_added += 1

        print(f"  ✓ SKILL.md")


def main():
    parser = argparse.ArgumentParser(description='Enhanced Doc to Skill Converter with JS Support')
    parser.add_argument('--config', help='Path to config JSON file')
    parser.add_argument('--name', help='Skill name')
    parser.add_argument('--url', help='Base URL to scrape')
    parser.add_argument('--description', help='Skill description')
    parser.add_argument('--js-render', action='store_true', help='Use JavaScript rendering (requires Selenium)')
    parser.add_argument('--skip-scrape', action='store_true', help='Skip scraping, use existing data')
    parser.add_argument('--interactive', action='store_true', help='Interactive mode')

    args = parser.parse_args()

    # Load or create config
    config = {}

    if args.config:
        with open(args.config, 'r') as f:
            config = json.load(f)
        print(f"Loaded config: {args.config}")
    elif args.interactive:
        # Interactive mode
        config['name'] = input("Skill name: ").strip()
        config['base_url'] = input("Base URL: ").strip()
        config['description'] = input("Description: ").strip()

        use_js = input("Does this site require JavaScript rendering? (y/n): ").strip().lower()
        if use_js == 'y':
            args.js_render = True
            config['js_wait_time'] = 5
            config['js_extra_wait'] = 2

        # Save config
        config_path = f"configs/{config['name']}.json"
        os.makedirs('configs', exist_ok=True)
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        print(f"Saved config to {config_path}")
    elif args.name and args.url:
        config['name'] = args.name
        config['base_url'] = args.url
        config['description'] = args.description or f"Documentation for {args.name}"
    else:
        parser.print_help()
        return

    # Check for JavaScript rendering
    if args.js_render and not SELENIUM_AVAILABLE:
        print("\n⚠️  JavaScript rendering requested but Selenium not installed!")
        print("Installing Selenium...")
        os.system(f"{sys.executable} -m pip install selenium")
        print("\nPlease also ensure you have Chrome/Chromium and chromedriver installed:")
        print("  macOS: brew install chromedriver")
        print("  Linux: apt-get install chromium-driver")
        print("\nThen re-run the script.")
        return

    # Create converter
    converter = EnhancedDocToSkillConverter(config, use_js_rendering=args.js_render)

    try:
        # Check for existing data
        if not args.skip_scrape:
            data_exists = os.path.exists(f"output/{config['name']}_data/summary.json")

            if data_exists:
                with open(f"output/{config['name']}_data/summary.json", 'r') as f:
                    summary = json.load(f)
                print(f"\n✓ Found existing data: {summary['total_pages']} pages")
                response = input("Use existing data? (y/n): ").strip().lower()

                if response != 'y':
                    print("\n" + "="*60)
                    print(f"SCRAPING: {config['name']}")
                    print("="*60)
                    print(f"Base URL: {config['base_url']}")
                    print(f"Output: output/{config['name']}_data")
                    if args.js_render:
                        print("Mode: JavaScript rendering enabled")
                    print()

                    converter.scrape_all()
                else:
                    print("⏭️  Skipping scrape, using existing data")
            else:
                print("\n" + "="*60)
                print(f"SCRAPING: {config['name']}")
                print("="*60)
                print(f"Base URL: {config['base_url']}")
                print(f"Output: output/{config['name']}_data")
                if args.js_render:
                    print("Mode: JavaScript rendering enabled")
                print()

                converter.scrape_all()

        # Build skill
        print("\n" + "="*60)
        print(f"BUILDING SKILL: {config['name']}")
        print("="*60)
        print("\nLoading scraped data...")

        if converter.load_data():
            print("\nCategorizing pages...")
            converter.build_skill()

            print("\n📦 Package your skill:")
            print(f"  python3 package_skill.py output/{config['name']}/")

            print("\n💡 Optional: Enhance SKILL.md with Claude:")
            print(f"  API-based:  python3 enhance_skill.py output/{config['name']}/")
            print(f"              or re-run with: --enhance")
            print(f"  Local (no API key): python3 enhance_skill_local.py output/{config['name']}/")
            print(f"                      or re-run with: --enhance-local")
        else:
            print("✗ No data found to build skill!")

    finally:
        # Clean up
        converter.cleanup()


if __name__ == '__main__':
    main()