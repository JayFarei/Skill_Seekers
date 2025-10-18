#!/usr/bin/env python3
"""
Unified Documentation Scraper with Automatic Anti-Bot Bypass
Automatically detects and bypasses protection to scrape documentation sites.

Usage:
    # Simple usage - just provide URL and name
    python3 doc_scraper_unified.py --url https://docs.example.com --name example

    # With existing config
    python3 doc_scraper_unified.py --config configs/openai.json

    # Test protection detection
    python3 doc_scraper_unified.py --url https://platform.openai.com/docs/ --test

    # Force specific strategy
    python3 doc_scraper_unified.py --url https://docs.example.com --name example --strategy undetected
"""

import os
import sys
import json
import time
import random
import hashlib
import re
import argparse
import logging
from pathlib import Path
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from collections import deque, defaultdict
import requests

# Import CloudflareBypasser if available
try:
    from cloudflare_bypasser import CloudflareBypasser
    BYPASSER_AVAILABLE = True
except ImportError:
    BYPASSER_AVAILABLE = False


class UnifiedDocScraper:
    """Unified documentation scraper with automatic protection detection and bypass"""

    def __init__(self, base_url, name=None, config=None, strategy='auto',
                 max_pages=20, verbose=False):
        """
        Initialize the unified scraper

        Args:
            base_url: Base URL of the documentation
            name: Name for the skill (auto-generated if not provided)
            config: Optional config dict with advanced settings
            strategy: Bypass strategy ('auto', 'basic', 'undetected', etc.)
            max_pages: Maximum pages to scrape
            verbose: Enable verbose logging
        """
        self.base_url = base_url
        self.config = config or self._create_default_config(base_url, name)
        self.name = self.sanitize_name(self.config['name'])
        self.strategy = strategy
        self.max_pages = max_pages
        self.verbose = verbose

        # Setup logging
        self._setup_logging()

        # Paths
        self.data_dir = f"output/{self.name}_data"
        self.skill_dir = f"output/{self.name}"

        # State
        self.visited_urls = set()
        start_urls = self.config.get('start_urls', [self.base_url])
        self.pending_urls = deque(start_urls)
        self.pages = []
        self.failed_urls = []

        # Create directories
        os.makedirs(f"{self.data_dir}/pages", exist_ok=True)
        os.makedirs(f"{self.skill_dir}/references", exist_ok=True)
        os.makedirs(f"{self.skill_dir}/scripts", exist_ok=True)
        os.makedirs(f"{self.skill_dir}/assets", exist_ok=True)

        # Initialize fetcher
        self.fetcher = None
        self._initialize_fetcher()

        # Statistics
        self.stats = defaultdict(int)

    def _setup_logging(self):
        """Setup logging configuration"""
        level = logging.DEBUG if self.verbose else logging.INFO
        logging.basicConfig(
            level=level,
            format='%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
        self.logger = logging.getLogger(__name__)

    def _create_default_config(self, base_url, name=None):
        """Create default configuration from URL"""
        parsed = urlparse(base_url)

        # Auto-generate name from domain
        if not name:
            name = parsed.netloc.replace('.', '_').replace('-', '_')
            name = re.sub(r'[^a-zA-Z0-9_]', '', name)[:30]

        # Smart selector detection based on common documentation patterns
        selectors = {
            'main_content': 'main, article, div[class*="content"], div[class*="doc"], div[role="main"], .documentation, .docs-content',
            'title': 'h1, h2, title',
            'code_blocks': 'pre code, pre, code[class*="hljs"], div[class*="code"], .highlight'
        }

        # Common URL patterns for documentation
        url_patterns = {
            'include': [],
            'exclude': ['/login', '/signup', '/auth', '/admin', '/api/v', '/download']
        }

        # Auto-detect common doc patterns
        if '/docs' in base_url or '/documentation' in base_url:
            url_patterns['include'].append('/doc')
        if '/api' in base_url:
            url_patterns['include'].append('/api')
        if '/guide' in base_url:
            url_patterns['include'].append('/guide')

        return {
            'name': name,
            'base_url': base_url,
            'description': f"Documentation for {name}",
            'selectors': selectors,
            'url_patterns': url_patterns,
            'rate_limit': 1.0,
            'max_pages': self.max_pages
        }

    def sanitize_name(self, name):
        """Sanitize the name to prevent path traversal attacks"""
        # Only allow alphanumeric, underscore, and hyphen
        sanitized = re.sub(r'[^a-zA-Z0-9_-]', '_', name)
        sanitized = re.sub(r'__+', '_', sanitized)
        return sanitized[:50]

    def _initialize_fetcher(self):
        """Initialize the appropriate fetcher based on strategy and availability"""
        if self.strategy == 'basic':
            self.logger.info("Using basic requests fetcher")
            self.fetcher = self._fetch_basic
        elif BYPASSER_AVAILABLE:
            self.logger.info(f"Using CloudflareBypasser with strategy: {self.strategy}")
            from cloudflare_bypasser import CloudflareBypasser
            self.bypasser = CloudflareBypasser(strategy=self.strategy)
            self.fetcher = self._fetch_with_bypasser
        else:
            self.logger.warning("CloudflareBypasser not available, falling back to basic fetcher")
            self.fetcher = self._fetch_basic

    def detect_protection(self, url=None):
        """Detect what kind of protection the site has"""
        test_url = url or self.base_url
        self.logger.info(f"Detecting protection on {test_url}")

        # Try basic request first
        try:
            response = requests.get(test_url, timeout=10, headers={
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
            })

            # Check for common protection indicators
            indicators = {
                'cloudflare': [
                    'cf-ray', 'cloudflare', '__cf_bm', 'cf-browser-verification',
                    'Checking your browser', 'Enable JavaScript and cookies'
                ],
                'ddos-guard': ['ddos-guard', 'DDoS-Guard'],
                'captcha': ['captcha', 'recaptcha', 'hcaptcha'],
                'javascript': ['<noscript>', 'enable javascript', 'requires javascript']
            }

            content_lower = response.text.lower()
            headers_lower = str(response.headers).lower()

            protections = []
            for protection, patterns in indicators.items():
                if any(pattern.lower() in content_lower or pattern.lower() in headers_lower
                       for pattern in patterns):
                    protections.append(protection)

            if response.status_code == 403:
                protections.append('403-forbidden')
            elif response.status_code == 503:
                protections.append('503-unavailable')

            return {
                'protected': len(protections) > 0,
                'protections': protections,
                'status_code': response.status_code,
                'recommendation': self._get_strategy_recommendation(protections)
            }

        except Exception as e:
            self.logger.error(f"Error detecting protection: {e}")
            return {
                'protected': True,
                'protections': ['unknown'],
                'status_code': 0,
                'recommendation': 'undetected'
            }

    def _get_strategy_recommendation(self, protections):
        """Get recommended strategy based on detected protections"""
        if 'cloudflare' in protections:
            return 'undetected'
        elif 'captcha' in protections:
            return 'flaresolverr'  # FlareSolverr handles some captchas
        elif 'javascript' in protections:
            return 'playwright'
        elif '403-forbidden' in protections:
            return 'undetected'
        else:
            return 'basic'

    def _fetch_basic(self, url):
        """Basic fetch using requests"""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }

        try:
            response = requests.get(url, headers=headers, timeout=30)
            if response.status_code == 200:
                return {
                    'success': True,
                    'html': response.text,
                    'status_code': response.status_code
                }
            else:
                return {'success': False, 'status_code': response.status_code}
        except Exception as e:
            self.logger.error(f"Basic fetch error: {e}")
            return {'success': False}

    def _fetch_with_bypasser(self, url):
        """Fetch using CloudflareBypasser"""
        result = self.bypasser.fetch(url)
        return result if result else {'success': False}

    def extract_content(self, html, url):
        """Extract content from HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        selectors = self.config.get('selectors', {})

        # Extract title
        title_selector = selectors.get('title', 'h1, h2, title')
        title_elem = soup.select_one(title_selector)
        title = title_elem.get_text(strip=True) if title_elem else 'Untitled'

        # Extract main content
        main_selector = selectors.get('main_content')
        main_content = None

        for selector in main_selector.split(','):
            main_content = soup.select_one(selector.strip())
            if main_content:
                break

        if not main_content:
            main_content = soup.body if soup.body else soup

        content = ""
        code_blocks = []
        links = []

        if main_content:
            # Extract text content
            content = main_content.get_text(separator='\n', strip=True)

            # Extract code blocks
            code_selector = selectors.get('code_blocks')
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

    def is_valid_url(self, url):
        """Check if URL should be scraped"""
        parsed = urlparse(url)
        base_parsed = urlparse(self.base_url)

        # Must be same domain
        if parsed.netloc != base_parsed.netloc:
            return False

        # Check patterns
        url_patterns = self.config.get('url_patterns', {})
        includes = url_patterns.get('include', [])
        excludes = url_patterns.get('exclude', [])

        # Check excludes first
        if excludes and any(pattern in url for pattern in excludes):
            return False

        # If includes specified, must match one
        if includes and not any(pattern in url for pattern in includes):
            return False

        return True

    def scrape_page(self, url):
        """Scrape a single page"""
        try:
            self.logger.debug(f"Scraping: {url}")
            self.stats['total_attempted'] += 1

            # Fetch the page
            result = self.fetcher(url)

            if not result or not result.get('success'):
                self.logger.warning(f"Failed to fetch: {url}")
                self.stats['failed'] += 1
                self.failed_urls.append(url)
                return False

            # Extract content
            page = self.extract_content(result['html'], url)

            if not page['content'] or len(page['content']) < 50:
                self.logger.warning(f"No content found: {url}")
                self.stats['no_content'] += 1
            else:
                self.logger.info(f"✓ {url} ({len(page['content'])} chars, {len(page['code_blocks'])} code blocks)")
                self.stats['successful'] += 1

            # Save page
            self.save_page(page)
            self.pages.append(page)

            # Add new URLs
            for link in page['links']:
                if link not in self.visited_urls and link not in self.pending_urls:
                    self.pending_urls.append(link)

            return True

        except Exception as e:
            self.logger.error(f"Error scraping {url}: {e}")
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
        rate_limit = self.config.get('rate_limit', 1.0)

        print(f"\n{'='*60}")
        print(f"Starting scrape of {self.base_url}")
        print(f"Strategy: {self.strategy}")
        print(f"Max pages: {self.max_pages}")
        print(f"{'='*60}\n")

        while self.pending_urls and len(self.visited_urls) < self.max_pages:
            url = self.pending_urls.popleft()

            if url in self.visited_urls:
                continue

            self.visited_urls.add(url)
            success = self.scrape_page(url)

            # Rate limiting
            time.sleep(rate_limit if success else rate_limit * 2)

        # Cleanup
        if hasattr(self, 'bypasser'):
            self.bypasser.cleanup()

        # Save summary
        self._save_summary()

        # Print statistics
        print(f"\n{'='*60}")
        print("Scraping Complete")
        print(f"{'='*60}")
        print(f"Total pages visited: {len(self.visited_urls)}")
        print(f"Successful: {self.stats['successful']}")
        print(f"Failed: {self.stats['failed']}")
        print(f"No content: {self.stats['no_content']}")
        print(f"{'='*60}\n")

    def _save_summary(self):
        """Save scraping summary"""
        summary = {
            'name': self.name,
            'base_url': self.base_url,
            'total_pages': len(self.visited_urls),
            'successful': self.stats['successful'],
            'failed': self.stats['failed'],
            'strategy': self.strategy,
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
        }

        with open(f"{self.data_dir}/summary.json", 'w') as f:
            json.dump(summary, f, indent=2)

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
            print("No scraped data found!")
            return False

        print(f"\nBuilding skill from {len(self.pages)} pages...")

        # Auto-categorize pages
        categories = self.categorize_pages()
        print(f"Created {len(categories)} categories")

        # Create reference files
        for category, pages in categories.items():
            self.create_reference_file(category, pages)

        # Create index
        self.create_index(categories)

        # Create SKILL.md
        self.create_skill_md(categories)

        print(f"\n✅ Skill built: {self.skill_dir}/")
        return True

    def categorize_pages(self):
        """Auto-categorize pages based on URL structure and content"""
        categories = defaultdict(list)

        # Extract categories from URL paths
        for page in self.pages:
            url_parts = urlparse(page['url']).path.strip('/').split('/')

            # Use first meaningful path segment as category
            category = 'general'
            for part in url_parts:
                if part and part not in ['docs', 'documentation', 'v1', 'v2', 'latest']:
                    category = part.replace('-', '_')
                    break

            categories[category].append(page)

        # Remove empty categories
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

        print(f"  Created {category}.md ({len(pages)} pages)")

    def create_index(self, categories):
        """Create index file"""
        filename = f"{self.skill_dir}/references/index.md"

        with open(filename, 'w', encoding='utf-8') as f:
            f.write("# Reference Index\n\n")
            f.write("## Categories\n\n")

            for category in sorted(categories.keys()):
                count = len(categories[category])
                f.write(f"- [{category.replace('_', ' ').title()}]({category}.md) ({count} pages)\n")

        print(f"  Created index.md")

    def create_skill_md(self, categories):
        """Create the main SKILL.md file"""
        filename = f"{self.skill_dir}/SKILL.md"
        description = self.config.get('description', f"Documentation for {self.name}")

        with open(filename, 'w', encoding='utf-8') as f:
            f.write(f"# {self.name.replace('_', ' ').title()} Documentation Skill\n\n")
            f.write(f"**Description**: {description}\n\n")
            f.write(f"**Source**: {self.base_url}\n\n")
            f.write("## When to Use This Skill\n\n")
            f.write(f"Use this skill when working with {self.name} or when you need:\n")

            for category in categories.keys():
                f.write(f"- {category.replace('_', ' ').title()} guidance\n")

            f.write("\n## Available References\n\n")
            for category in sorted(categories.keys()):
                count = len(categories[category])
                f.write(f"- `references/{category}.md`: {count} pages\n")

            # Add examples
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

        print(f"  Created SKILL.md")


def main():
    parser = argparse.ArgumentParser(
        description='Unified Documentation Scraper with Automatic Protection Bypass',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Simple usage - just URL and name
  %(prog)s --url https://docs.example.com --name example

  # Auto-detect protection and scrape
  %(prog)s --url https://platform.openai.com/docs/ --name openai

  # Use existing config
  %(prog)s --config configs/openai.json

  # Test protection detection
  %(prog)s --url https://docs.example.com --test

  # Force specific strategy
  %(prog)s --url https://docs.example.com --name example --strategy undetected

  # Quick scrape (5 pages)
  %(prog)s --url https://docs.example.com --name example --quick
        """
    )

    # Main arguments
    parser.add_argument('--url', help='Base URL of the documentation')
    parser.add_argument('--name', help='Name for the skill (auto-generated if not provided)')
    parser.add_argument('--config', help='Path to config JSON file')

    # Options
    parser.add_argument('--strategy', default='auto',
                       choices=['auto', 'basic', 'undetected', 'seleniumbase',
                               'playwright', 'cloudscraper', 'flaresolverr'],
                       help='Bypass strategy (default: auto)')
    parser.add_argument('--max-pages', type=int, default=20,
                       help='Maximum pages to scrape (default: 20)')
    parser.add_argument('--quick', action='store_true',
                       help='Quick mode - scrape only 5 pages')
    parser.add_argument('--test', action='store_true',
                       help='Test protection detection only')
    parser.add_argument('--skip-scrape', action='store_true',
                       help='Skip scraping, build skill from existing data')
    parser.add_argument('--verbose', action='store_true',
                       help='Enable verbose logging')

    args = parser.parse_args()

    # Validate arguments
    if not args.config and not args.url:
        parser.error("Either --url or --config is required")

    # Handle config file
    config = None
    if args.config:
        with open(args.config, 'r') as f:
            config = json.load(f)
        base_url = config['base_url']
        name = config['name']
    else:
        base_url = args.url
        name = args.name

    # Quick mode
    if args.quick:
        args.max_pages = 5

    # Test mode
    if args.test:
        scraper = UnifiedDocScraper(base_url, name, config, verbose=args.verbose)
        result = scraper.detect_protection()

        print(f"\n{'='*60}")
        print("Protection Detection Results")
        print(f"{'='*60}")
        print(f"URL: {base_url}")
        print(f"Protected: {result['protected']}")
        print(f"Protections: {', '.join(result['protections']) if result['protections'] else 'None'}")
        print(f"Status Code: {result['status_code']}")
        print(f"Recommended Strategy: {result['recommendation']}")
        print(f"{'='*60}\n")
        return

    # Create scraper
    scraper = UnifiedDocScraper(
        base_url=base_url,
        name=name,
        config=config,
        strategy=args.strategy,
        max_pages=args.max_pages,
        verbose=args.verbose
    )

    # Check for existing data
    if not args.skip_scrape:
        data_exists = os.path.exists(f"output/{scraper.name}_data/summary.json")

        if data_exists:
            with open(f"output/{scraper.name}_data/summary.json", 'r') as f:
                summary = json.load(f)
            print(f"\n✓ Found existing data: {summary.get('successful', 0)} pages")
            response = input("Use existing data? (y/n): ").strip().lower()

            if response == 'y':
                args.skip_scrape = True

    # Scrape if needed
    if not args.skip_scrape:
        # Auto-detect protection if using auto strategy
        if args.strategy == 'auto':
            detection = scraper.detect_protection()
            if detection['protected']:
                print(f"\n⚠️  Protection detected: {', '.join(detection['protections'])}")
                print(f"Using strategy: {detection['recommendation']}")
                scraper.strategy = detection['recommendation']
                scraper._initialize_fetcher()

        scraper.scrape_all()

    # Build skill
    if scraper.build_skill():
        print(f"\n📦 To package your skill:")
        print(f"   python3 package_skill.py output/{scraper.name}/\n")

        print(f"💡 To enhance with AI:")
        print(f"   python3 enhance_skill_local.py output/{scraper.name}/\n")


if __name__ == '__main__':
    main()