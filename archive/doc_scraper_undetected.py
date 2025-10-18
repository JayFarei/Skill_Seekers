#!/usr/bin/env python3
"""
Documentation Scraper with Undetected ChromeDriver
Bypasses anti-bot protection for legitimate documentation scraping.

Usage:
    python3 doc_scraper_undetected.py --config configs/openai.json
    python3 doc_scraper_undetected.py --url https://platform.openai.com/docs/ --name openai
"""

import os
import sys
import json
import time
import random
import argparse
import hashlib
from pathlib import Path
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from collections import deque, defaultdict

try:
    import undetected_chromedriver as uc
    UC_AVAILABLE = True
except ImportError:
    UC_AVAILABLE = False
    print("⚠️  undetected-chromedriver not installed!")
    print("Install with: pip install undetected-chromedriver")


class UndetectedDocScraper:
    def __init__(self, config):
        self.config = config
        self.name = self.sanitize_name(config['name'])
        self.base_url = config['base_url']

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

        # Initialize driver
        self.driver = None
        self.setup_driver()

    def sanitize_name(self, name):
        """Sanitize the name to prevent path traversal attacks"""
        # Remove any path separators and dangerous characters
        import re
        # Only allow alphanumeric, underscore, and hyphen
        sanitized = re.sub(r'[^a-zA-Z0-9_-]', '_', name)
        # Remove any double underscores that might result
        sanitized = re.sub(r'__+', '_', sanitized)
        return sanitized[:50]  # Limit length

    def setup_driver(self):
        """Setup undetected Chrome driver"""
        if not UC_AVAILABLE:
            print("❌ undetected-chromedriver is required!")
            sys.exit(1)

        try:
            options = uc.ChromeOptions()

            # Add stealth options
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-gpu')

            # Set window size
            options.add_argument('--window-size=1920,1080')

            # Optional: Use headless mode (may reduce effectiveness)
            if self.config.get('headless', False):
                options.add_argument('--headless')
                print("⚠️  Running in headless mode (may be detected)")

            # Add proxy if configured
            proxy = self.config.get('proxy')
            if proxy:
                options.add_argument(f'--proxy-server={proxy}')
                print(f"✓ Using proxy: {proxy}")

            # Create driver with version_main to auto-detect Chrome version
            self.driver = uc.Chrome(
                options=options,
                version_main=None  # Auto-detect Chrome version
            )

            print("✓ Undetected Chrome driver initialized")

            # Set realistic timeouts
            self.driver.set_page_load_timeout(30)
            self.driver.implicitly_wait(10)

        except Exception as e:
            print(f"❌ Failed to setup driver: {e}")
            print("\nTroubleshooting:")
            print("1. Make sure Chrome is installed")
            print("2. Try updating Chrome to the latest version")
            print("3. If on Linux/Mac, you may need to run with sudo")
            sys.exit(1)

    def human_delay(self, min_sec=1, max_sec=3):
        """Add random human-like delay"""
        delay = random.uniform(min_sec, max_sec)
        time.sleep(delay)

    def scroll_page(self):
        """Simulate human scrolling behavior"""
        # Random scroll patterns
        scroll_pause = random.uniform(0.5, 1.5)

        # Scroll down in chunks
        total_height = self.driver.execute_script("return document.body.scrollHeight")
        current_position = 0

        while current_position < total_height:
            # Scroll by a random amount
            scroll_amount = random.randint(300, 700)
            self.driver.execute_script(f"window.scrollBy(0, {scroll_amount})")
            current_position += scroll_amount
            time.sleep(scroll_pause)

            # Update total height (in case of lazy loading)
            total_height = self.driver.execute_script("return document.body.scrollHeight")

    def extract_content(self, url):
        """Extract content from the current page"""
        try:
            # Get page source after JavaScript execution
            html = self.driver.page_source
            soup = BeautifulSoup(html, 'html.parser')

            selectors = self.config.get('selectors', {})

            # Extract title
            title_selector = selectors.get('title', 'h1, h2, title')
            title_elem = soup.select_one(title_selector)
            title = title_elem.get_text(strip=True) if title_elem else 'Untitled'

            # Extract main content
            main_selector = selectors.get('main_content', 'main, article, div[class*="content"], div[class*="doc"], body')
            main_content = None

            for selector in main_selector.split(','):
                main_content = soup.select_one(selector.strip())
                if main_content:
                    break

            if not main_content:
                main_content = soup.body

            content = ""
            code_blocks = []
            links = []

            if main_content:
                # Extract text content
                content = main_content.get_text(separator='\n', strip=True)

                # Extract code blocks
                code_selector = selectors.get('code_blocks', 'pre code, pre, code[class*="hljs"], div[class*="code"]')
                for code in main_content.select(code_selector):
                    code_text = code.get_text(strip=True)
                    if code_text and len(code_text) > 10:  # Skip tiny snippets
                        lang = self.detect_language(code)
                        code_blocks.append({
                            'code': code_text[:2000],  # Increase limit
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
                'content': content[:10000],  # Increase content limit
                'code_blocks': code_blocks[:20],  # More code blocks
                'links': list(set(links))[:100]
            }

        except Exception as e:
            print(f"  ⚠️  Error extracting content: {e}")
            return None

    def detect_language(self, code_elem):
        """Detect programming language from code element"""
        # Check for class attributes
        if hasattr(code_elem, 'get'):
            classes = code_elem.get('class', [])
            if isinstance(classes, str):
                classes = [classes]

            for cls in classes:
                if 'language-' in cls:
                    return cls.split('language-')[1].split()[0]
                if 'lang-' in cls:
                    return cls.split('lang-')[1].split()[0]

        # Heuristic detection based on content
        code_text = code_elem.get_text() if hasattr(code_elem, 'get_text') else str(code_elem)

        # Language patterns
        patterns = {
            'python': ['def ', 'import ', 'from ', 'print(', 'self.'],
            'javascript': ['const ', 'let ', 'var ', '=>', 'function(', 'console.log'],
            'typescript': ['interface ', 'type ', ': string', ': number'],
            'java': ['public class', 'private ', 'void ', 'System.out'],
            'cpp': ['#include', 'int main', 'std::', 'cout <<'],
            'go': ['package ', 'func ', 'import ('],
            'rust': ['fn ', 'mut ', 'impl ', 'pub '],
            'php': ['<?php', 'function ', '$', '->'],
        }

        for lang, keywords in patterns.items():
            if any(keyword in code_text for keyword in keywords):
                return lang

        return 'text'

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

    def scrape_page(self, url):
        """Scrape a single page with anti-detection measures"""
        try:
            print(f"  {url}")

            # Navigate to page
            self.driver.get(url)

            # Human-like delay
            self.human_delay(2, 4)

            # Check for Cloudflare challenge
            if "Checking your browser" in self.driver.page_source or "Enable JavaScript" in self.driver.page_source:
                print("  ⏳ Cloudflare challenge detected, waiting...")
                time.sleep(8)  # Wait for challenge to complete

            # Scroll to load lazy content
            self.scroll_page()

            # Extract content
            page = self.extract_content(url)

            if page:
                if not page['content'] or len(page['content']) < 100:
                    print(f"  ⚠️  Limited content extracted")
                else:
                    print(f"  ✓ Extracted {len(page['content'])} chars, {len(page['code_blocks'])} code blocks")

                self.save_page(page)
                self.pages.append(page)

                # Add new URLs
                for link in page['links']:
                    if link not in self.visited_urls and link not in self.pending_urls:
                        self.pending_urls.append(link)

            return True

        except Exception as e:
            print(f"  ✗ Error: {e}")
            return False

    def save_page(self, page):
        """Save page data to JSON"""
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

            # Random delay between pages
            self.human_delay(
                self.config.get('min_delay', 2),
                self.config.get('max_delay', 5)
            )

        # Save summary
        summary = {
            'name': self.name,
            'base_url': self.base_url,
            'total_pages': len(self.visited_urls),
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'method': 'undetected-chromedriver'
        }

        with open(f"{self.data_dir}/summary.json", 'w') as f:
            json.dump(summary, f, indent=2)

        print(f"\n✅ Scraped {len(self.visited_urls)} pages")

    def cleanup(self):
        """Clean up resources"""
        if self.driver:
            self.driver.quit()

    def build_skill(self):
        """Build the skill from scraped data (same as original)"""
        if not self.load_data():
            print("✗ No scraped data found!")
            return

        print(f"  ✓ Loaded {len(self.pages)} pages")

        # Categorize pages
        categories = self.categorize_pages()
        print(f"\n  ✓ Created {len(categories)} categories")

        # Create reference files
        print("\nCreating reference files...")
        for category, pages in categories.items():
            self.create_reference_file(category, pages)

        # Create index
        self.create_index(categories)

        # Create SKILL.md
        self.create_skill_md(categories)

        print(f"\n✅ Skill built: {self.skill_dir}/")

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
                    if page['content'] and keyword.lower() in page['content'].lower()[:500]:
                        score += 1

                if score >= 2:
                    categories[category].append(page)
                    assigned = True
                    break

            if not assigned:
                categories['other'].append(page)

        # Remove empty categories
        categories = {k: v for k, v in categories.items() if v}

        return categories

    def create_reference_file(self, category, pages):
        """Create a reference file for a category"""
        filename = f"{self.skill_dir}/references/{category}.md"

        with open(filename, 'w', encoding='utf-8') as f:
            f.write(f"# {category.replace('_', ' ').title()}\n\n")

            for page in pages[:50]:
                f.write(f"## {page['title']}\n\n")
                f.write(f"Source: {page['url']}\n\n")

                # Add content
                if page['content']:
                    content = page['content'][:1000]
                    f.write(f"{content}...\n\n")

                # Add code examples
                if page['code_blocks']:
                    f.write("### Code Examples\n\n")
                    for block in page['code_blocks'][:3]:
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

            for category in categories.keys():
                f.write(f"- {category.replace('_', ' ').title()} guidance\n")

            f.write("\n## Available References\n\n")
            for category in sorted(categories.keys()):
                count = len(categories[category])
                f.write(f"- `references/{category}.md`: {category.replace('_', ' ').title()} ({count} pages)\n")

            # Add quick examples
            all_code_blocks = []
            for pages in categories.values():
                for page in pages:
                    all_code_blocks.extend(page.get('code_blocks', []))

            if all_code_blocks:
                f.write("\n## Quick Examples\n\n")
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
    parser = argparse.ArgumentParser(description='Documentation scraper with anti-detection')
    parser.add_argument('--config', help='Path to config JSON file')
    parser.add_argument('--name', help='Skill name')
    parser.add_argument('--url', help='Base URL to scrape')
    parser.add_argument('--description', help='Skill description')
    parser.add_argument('--headless', action='store_true', help='Run in headless mode')
    parser.add_argument('--proxy', help='Proxy server URL')
    parser.add_argument('--skip-scrape', action='store_true', help='Skip scraping, use existing data')

    args = parser.parse_args()

    # Check if undetected-chromedriver is available
    if not UC_AVAILABLE:
        print("❌ undetected-chromedriver is required!")
        print("\nInstall with:")
        print("  pip install undetected-chromedriver")
        sys.exit(1)

    # Load or create config
    config = {}

    if args.config:
        with open(args.config, 'r') as f:
            config = json.load(f)
        print(f"Loaded config: {args.config}")
    elif args.name and args.url:
        config['name'] = args.name
        config['base_url'] = args.url
        config['description'] = args.description or f"Documentation for {args.name}"
    else:
        parser.print_help()
        return

    # Apply command line options
    if args.headless:
        config['headless'] = True
    if args.proxy:
        config['proxy'] = args.proxy

    # Create scraper
    scraper = UndetectedDocScraper(config)

    try:
        if not args.skip_scrape:
            # Check for existing data
            data_exists = os.path.exists(f"output/{scraper.name}_data/summary.json")

            if data_exists:
                with open(f"output/{scraper.name}_data/summary.json", 'r') as f:
                    summary = json.load(f)
                print(f"\n✓ Found existing data: {summary['total_pages']} pages")
                response = input("Use existing data? (y/n): ").strip().lower()

                if response != 'y':
                    print("\n" + "="*60)
                    print(f"SCRAPING: {config['name']}")
                    print("="*60)
                    print(f"Base URL: {config['base_url']}")
                    print(f"Method: Undetected ChromeDriver")
                    print()

                    scraper.scrape_all()
                else:
                    print("⏭️  Skipping scrape, using existing data")
            else:
                print("\n" + "="*60)
                print(f"SCRAPING: {config['name']}")
                print("="*60)
                print(f"Base URL: {config['base_url']}")
                print(f"Method: Undetected ChromeDriver")
                print()

                scraper.scrape_all()

        # Build skill
        print("\n" + "="*60)
        print(f"BUILDING SKILL: {config['name']}")
        print("="*60)
        print("\nLoading scraped data...")

        scraper.build_skill()

        print("\n📦 Package your skill:")
        print(f"  python3 package_skill.py output/{scraper.name}/")

        print("\n💡 Optional: Enhance SKILL.md with Claude:")
        print(f"  python3 enhance_skill_local.py output/{scraper.name}/")

    finally:
        # Clean up
        scraper.cleanup()


if __name__ == '__main__':
    main()