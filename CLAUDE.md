# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Skill Seeker is a Python-based tool that automatically converts documentation websites into Claude AI skills. It scrapes documentation, extracts code patterns, categorizes content, and generates structured skill packages ready for upload to Claude.

## Core Architecture

The project consists of single-file Python scripts with no framework dependencies:
- **doc_scraper.py** (~787 lines): Main tool for static HTML documentation
- **doc_scraper_js.py**: Enhanced scraper with Selenium for JavaScript-rendered sites
- **doc_scraper_undetected.py**: Anti-bot bypass scraper using undetected-chromedriver
- **enhance_skill.py**: API-based SKILL.md enhancement using Anthropic API
- **enhance_skill_local.py**: Local SKILL.md enhancement using Claude Code Max
- **package_skill.py**: Creates .zip files from generated skills

## Development Commands

### Install Dependencies
```bash
# Basic installation
pip3 install requests beautifulsoup4

# Full installation with all features
pip3 install -r requirements.txt

# Or install specific features:
# For JavaScript rendering:
pip3 install selenium webdriver-manager

# For anti-bot bypass (requires Python 3.13+ to also install setuptools):
pip3 install undetected-chromedriver setuptools

# For API enhancement:
pip3 install anthropic
```

### Common Scraping Workflows

```bash
# Standard scraping (for static HTML sites)
python3 doc_scraper.py --config configs/godot.json

# JavaScript-rendered sites (React, Vue, etc.)
python3 doc_scraper_js.py --config configs/vue.json --js-render

# Sites with anti-bot protection (Cloudflare, etc.)
python3 doc_scraper_undetected.py --config configs/openai.json

# Full scrape with local enhancement (recommended)
python3 doc_scraper.py --config configs/godot.json --enhance-local

# Reuse cached data (instant rebuild)
python3 doc_scraper.py --config configs/godot.json --skip-scrape

# Interactive mode for new frameworks
python3 doc_scraper.py --interactive

# Create skill package
python3 package_skill.py output/godot/
```

### Testing and Validation

```bash
# Check scraped data
ls -la output/{name}_data/pages/ | head -10
cat output/{name}_data/summary.json

# Verify skill quality
cat output/{name}/SKILL.md | head -50
ls output/{name}/references/
cat output/{name}/references/index.md

# Test selector extraction
python3 -c "from bs4 import BeautifulSoup; import requests; url='URL_HERE'; soup=BeautifulSoup(requests.get(url).content, 'html.parser'); print(soup.select_one('article'))"
```

## Key Implementation Details

### DocToSkillConverter Class Flow
1. **Initialization**: Sets up paths, URL queues, creates output directories
2. **Scraping Phase**: BFS traversal with `scrape_all()`, respects rate limits and URL patterns
3. **Content Extraction**: Uses CSS selectors to extract title, content, and code blocks
4. **Language Detection**: Two-phase detection - CSS classes first, then keyword heuristics
5. **Pattern Extraction**: Searches for "Example:", "Pattern:", "Usage:" markers
6. **Smart Categorization**: Scoring system (URL=3, title=2, content=1 points)
7. **Skill Generation**: Creates SKILL.md with real examples and categorized references

### Configuration Structure
Configs in `configs/*.json` require:
- `name`: Identifier for output directories
- `base_url`: Starting URL for documentation
- `selectors`: CSS selectors for content extraction
- `url_patterns`: Include/exclude patterns for URL filtering
- `categories`: Keyword mappings for categorization (optional)
- `rate_limit`: Delay between requests in seconds
- `max_pages`: Maximum pages to scrape

### Output Structure
```
output/
├── {name}_data/          # Cached scraping data
│   ├── pages/           # Individual JSON files per page
│   └── summary.json     # Scraping metadata
└── {name}/              # Generated skill
    ├── SKILL.md         # Main skill file (enhanced if requested)
    ├── references/      # Categorized documentation
    └── scripts/assets/  # Empty directories for user content
```

## Important Patterns and Conventions

### Data Caching
- Always checks for existing `output/{name}_data/` before scraping
- Prompts user to reuse cached data when available
- Use `--skip-scrape` to force using existing data

### Language Detection Priority
1. CSS class attributes (`language-python`, `lang-js`, etc.)
2. Keyword heuristics (def/import for Python, const/let for JS, func for GDScript)

### Category Scoring Threshold
- Pages need score ≥ 2 to be categorized
- Falls back to "other" category if no match
- Auto-infers categories from URL structure if not configured

### Enhancement Options
- **API-based**: Requires ANTHROPIC_API_KEY, costs ~$0.15-$0.30 per skill
- **Local**: Uses Claude Code Max, free but requires active subscription
- Both create SKILL.md.backup before enhancement

## Common Issues and Solutions

### No Content Extracted
- Check `main_content` selector: common values are `article`, `main`, `div[role='main']`
- Test selector with BeautifulSoup snippet above

### Poor Categorization
- Add more specific keywords to categories in config
- Check URL patterns for better inclusion/exclusion rules

### Rate Limiting
- Increase `rate_limit` value in config (default 0.5 seconds)
- Some sites may require 1-2 second delays

### Force Re-scrape
```bash
rm -rf output/{name}_data/
python3 doc_scraper.py --config configs/{name}.json
```

## Code Modification Guidelines

When modifying the scraper:
1. Test with `max_pages: 20` first to verify changes
2. Check both scraping phase (`scrape_all`) and build phase (`build_skill`)
3. Validate output structure matches expected format
4. Test language detection with sample code blocks
5. Verify pattern extraction captures relevant examples

## Available Preset Configurations

Located in `configs/`:
- **godot.json**: Godot Engine game development
- **react.json**: React framework documentation
- **vue.json**: Vue.js progressive framework
- **django.json**: Django Python web framework
- **fastapi.json**: FastAPI modern Python API framework
- **steam-*.json**: Steam Web API documentation variants

Each preset is tuned with appropriate selectors and categories for its documentation structure.