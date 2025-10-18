#!/usr/bin/env python3
"""
Enhanced Documentation Scraper with Multi-Strategy Cloudflare Bypass
Integrates CloudflareBypasser for robust anti-bot evasion.

Usage:
    python3 doc_scraper_enhanced.py --config configs/openai.json
    python3 doc_scraper_enhanced.py --config configs/openai.json --strategy undetected
    python3 doc_scraper_enhanced.py --config configs/openai.json --test-bypass
"""

import os
import sys
import json
import time
import hashlib
import re
import argparse
from pathlib import Path
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from collections import deque, defaultdict

# Import our CloudflareBypasser
from cloudflare_bypasser import CloudflareBypasser


class EnhancedDocScraper:
    """Enhanced documentation scraper with anti-bot bypass capabilities"""

    def __init__(self, config, bypass_strategy='auto', proxy=None):
        """
        Initialize the enhanced scraper

        Args:
            config: Configuration dictionary
            bypass_strategy: Strategy to use for bypassing protection
            proxy: Optional proxy URL
        """
        self.config = config
        self.name = self.sanitize_name(config['name'])
        self.base_url = config['base_url']
        self.bypass_strategy = bypass_strategy
        self.proxy = proxy

        # Paths
        self.data_dir = f"output/{self.name}_data"
        self.skill_dir = f"output/{self.name}"

        # State
        self.visited_urls = set()
        start_urls = config.get('start_urls', [self.base_url])
        self.pending_urls = deque(start_urls)
        self.pages = []
        self.failed_urls = []

        # Create directories
        os.makedirs(f"{self.data_dir}/pages", exist_ok=True)
        os.makedirs(f"{self.skill_dir}/references", exist_ok=True)
        os.makedirs(f"{self.skill_dir}/scripts", exist_ok=True)
        os.makedirs(f"{self.skill_dir}/assets", exist_ok=True)

        # Initialize bypasser
        self.bypasser = CloudflareBypasser(
            strategy=bypass_strategy,
            proxy=proxy
        )

        # Statistics
        self.stats = {
            'total_attempted': 0,
            'successful': 0,
            'failed': 0,
            'cloudflare_blocked': 0,
            'strategy_successes': defaultdict(int),
            'strategy_failures': defaultdict(int)
        }

    def sanitize_name(self, name):
        """Sanitize the name to prevent path traversal attacks"""
        # Only allow alphanumeric, underscore, and hyphen
        sanitized = re.sub(r'[^a-zA-Z0-9_-]', '_', name)
        sanitized = re.sub(r'__+', '_', sanitized)
        return sanitized[:50]  # Limit length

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

    def detect_cloudflare_block(self, html):
        """Detect if the page is a Cloudflare challenge"""
        cloudflare_indicators = [
            "Checking your browser",
            "Enable JavaScript and cookies",
            "cf-browser-verification",
            "Cloudflare Ray ID",
            "__cf_chl_jschl_tk__",
            "cf-challenge-running"
        ]
        return any(indicator in html for indicator in cloudflare_indicators)

    def extract_content(self, html, url):
        """Extract content from HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        selectors = self.config.get('selectors', {})

        # Extract title
        title_selector = selectors.get('title', 'h1, h2, title')
        title_elem = soup.select_one(title_selector)
        title = title_elem.get_text(strip=True) if title_elem else 'Untitled'

        # Extract main content
        main_selector = selectors.get('main_content',
            'main, article, div[class*="content"], div[class*="doc"], body')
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
            code_selector = selectors.get('code_blocks',
                'pre code, pre, code[class*="hljs"], div[class*="code"]')
            for code in main_content.select(code_selector):
                code_text = code.get_text(strip=True)
                if code_text and len(code_text) > 10:
                    lang = self.detect_language(code)
                    code_blocks.append({
                        'code': code_text[:2000],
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
            'content': content[:10000],
            'code_blocks': code_blocks[:20],
            'links': list(set(links))[:100]
        }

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

        # Heuristic detection
        code_text = code_elem.get_text() if hasattr(code_elem, 'get_text') else str(code_elem)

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

    def scrape_page(self, url):
        """Scrape a single page using CloudflareBypasser"""
        try:
            print(f"  {url}")
            self.stats['total_attempted'] += 1

            # Use bypasser to fetch the page
            result = self.bypasser.fetch(url)

            if not result or not result['success']:
                print(f"  ✗ Failed to fetch")
                self.stats['failed'] += 1
                self.failed_urls.append(url)
                return False

            html = result['html']

            # Check for Cloudflare block
            if self.detect_cloudflare_block(html):
                print(f"  ⚠️  Cloudflare challenge detected")
                self.stats['cloudflare_blocked'] += 1
                self.failed_urls.append(url)
                return False

            # Extract content
            page = self.extract_content(html, url)

            if not page['content'] or len(page['content']) < 100:
                print(f"  ⚠️  Limited content extracted")
            else:
                print(f"  ✓ Extracted {len(page['content'])} chars, {len(page['code_blocks'])} code blocks")

            self.save_page(page)
            self.pages.append(page)
            self.stats['successful'] += 1

            # Add new URLs
            for link in page['links']:
                if link not in self.visited_urls and link not in self.pending_urls:
                    self.pending_urls.append(link)

            return True

        except Exception as e:
            print(f"  ✗ Error: {e}")
            self.stats['failed'] += 1
            self.failed_urls.append(url)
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
        rate_limit = self.config.get('rate_limit', 1.0)
        min_delay = self.config.get('min_delay', 2)
        max_delay = self.config.get('max_delay', 5)

        print(f"\n{'='*60}")
        print(f"Starting scrape with {self.bypass_strategy} strategy")
        print(f"{'='*60}\n")

        while self.pending_urls and len(self.visited_urls) < max_pages:
            url = self.pending_urls.popleft()

            if url in self.visited_urls:
                continue

            self.visited_urls.add(url)
            success = self.scrape_page(url)

            # Adaptive delay based on success
            if success:
                time.sleep(rate_limit)
            else:
                # Longer delay if failed
                import random
                time.sleep(random.uniform(min_delay, max_delay))

        # Clean up bypasser resources
        self.bypasser.cleanup()

        # Save summary
        summary = {
            'name': self.name,
            'base_url': self.base_url,
            'total_pages': len(self.visited_urls),
            'successful': self.stats['successful'],
            'failed': self.stats['failed'],
            'cloudflare_blocked': self.stats['cloudflare_blocked'],
            'bypass_strategy': self.bypass_strategy,
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'failed_urls': self.failed_urls[:20]  # Save first 20 failed URLs
        }

        with open(f"{self.data_dir}/summary.json", 'w') as f:
            json.dump(summary, f, indent=2)

        # Print statistics
        print(f"\n{'='*60}")
        print(f"Scraping Complete")
        print(f"{'='*60}")
        print(f"✓ Total pages visited: {len(self.visited_urls)}")
        print(f"✓ Successful: {self.stats['successful']}")
        print(f"✗ Failed: {self.stats['failed']}")
        if self.stats['cloudflare_blocked'] > 0:
            print(f"⚠️  Cloudflare blocks: {self.stats['cloudflare_blocked']}")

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

    def categorize_pages(self):
        """Categorize pages based on URL and content"""
        categories = defaultdict(list)
        category_config = self.config.get('categories', {})

        for page in self.pages:
            assigned = False

            for category, keywords in category_config.items():
                score = 0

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

        return {k: v for k, v in categories.items() if v}

    def create_reference_file(self, category, pages):
        """Create a reference file for a category"""
        filename = f"{self.skill_dir}/references/{category}.md"

        with open(filename, 'w', encoding='utf-8') as f:
            f.write(f"# {category.replace('_', ' ').title()}\n\n")

            for page in pages[:50]:
                f.write(f"## {page['title']}\n\n")
                f.write(f"Source: {page['url']}\n\n")

                if page['content']:
                    content = page['content'][:1000]
                    f.write(f"{content}...\n\n")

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


def test_bypass(config):
    """Test CloudflareBypasser with the target URL"""
    print("\n" + "="*60)
    print("TESTING CLOUDFLARE BYPASS")
    print("="*60)
    print(f"Target: {config['base_url']}\n")

    strategies = ['auto', 'undetected', 'seleniumbase', 'cloudscraper', 'requests']

    for strategy in strategies:
        print(f"\nTesting {strategy} strategy...")
        bypasser = CloudflareBypasser(strategy=strategy)
        result = bypasser.fetch(config['base_url'])

        if result and result['success']:
            print(f"  ✓ SUCCESS - Retrieved {len(result['html'])} chars")

            # Check for Cloudflare
            if "Checking your browser" in result['html']:
                print("  ⚠️  Still showing Cloudflare challenge")
            else:
                soup = BeautifulSoup(result['html'], 'html.parser')
                title = soup.find('title')
                if title:
                    print(f"  Title: {title.text[:50]}")
        else:
            print(f"  ✗ FAILED")

        bypasser.cleanup()

    print("\n" + "="*60)


def main():
    parser = argparse.ArgumentParser(description='Enhanced Documentation Scraper')
    parser.add_argument('--config', required=True, help='Path to config JSON file')
    parser.add_argument('--strategy', default='auto',
                       choices=['auto', 'flaresolverr', 'undetected', 'seleniumbase',
                               'playwright', 'cloudscraper', 'requests'],
                       help='Bypass strategy to use (default: auto)')
    parser.add_argument('--proxy', help='Proxy server URL')
    parser.add_argument('--skip-scrape', action='store_true',
                       help='Skip scraping, use existing data')
    parser.add_argument('--test-bypass', action='store_true',
                       help='Test bypass strategies before scraping')

    args = parser.parse_args()

    # Load config
    with open(args.config, 'r') as f:
        config = json.load(f)

    print(f"Loaded config: {args.config}")

    # Test bypass if requested
    if args.test_bypass:
        test_bypass(config)
        return

    # Create scraper
    scraper = EnhancedDocScraper(config, bypass_strategy=args.strategy, proxy=args.proxy)

    try:
        if not args.skip_scrape:
            # Check for existing data
            data_exists = os.path.exists(f"output/{scraper.name}_data/summary.json")

            if data_exists:
                with open(f"output/{scraper.name}_data/summary.json", 'r') as f:
                    summary = json.load(f)
                print(f"\n✓ Found existing data: {summary.get('successful', 0)} successful pages")
                response = input("Use existing data? (y/n): ").strip().lower()

                if response != 'y':
                    scraper.scrape_all()
                else:
                    print("⏭️  Skipping scrape, using existing data")
            else:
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
        # Ensure cleanup
        if hasattr(scraper, 'bypasser'):
            scraper.bypasser.cleanup()


if __name__ == '__main__':
    main()