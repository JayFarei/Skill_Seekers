# Quick Start Guide - Unified Documentation Scraper

## 🚀 Simple Usage

The scraper now automatically detects and bypasses anti-bot protection!

### Basic Command

```bash
# Just provide a URL and name - we handle the rest!
python3 doc_scraper.py --url https://docs.example.com --name example

# The scraper will:
# 1. Detect if the site has anti-bot protection
# 2. Automatically choose the best bypass strategy
# 3. Scrape the documentation
# 4. Build a Claude AI skill
```

## 📖 Common Examples

### OpenAI Documentation (Cloudflare Protected)
```bash
python3 doc_scraper.py --url https://platform.openai.com/docs/ --name openai
```

### Python Documentation (No Protection)
```bash
python3 doc_scraper.py --url https://docs.python.org/3/ --name python
```

### Quick Test (5 pages only)
```bash
python3 doc_scraper.py --url https://docs.example.com --name example --quick
```

### Test Protection Detection
```bash
python3 doc_scraper.py --url https://docs.example.com --test
```

## 🔧 Advanced Options

### Force Specific Strategy
```bash
# If auto-detection isn't working, force a strategy
python3 doc_scraper.py --url https://docs.example.com --name example --strategy undetected
```

Available strategies:
- `auto` - Automatic detection (default)
- `basic` - Simple HTTP requests
- `undetected` - Undetected ChromeDriver (best for Cloudflare)
- `playwright` - Playwright browser automation
- `cloudscraper` - CloudScraper library
- `seleniumbase` - SeleniumBase with stealth

### Control Scraping Depth
```bash
# Scrape more pages (default is 20)
python3 doc_scraper.py --url https://docs.example.com --name example --max-pages 100

# Quick test with just 5 pages
python3 doc_scraper.py --url https://docs.example.com --name example --quick
```

### Use Existing Configuration
```bash
# Use a pre-made config file
python3 doc_scraper.py --config configs/openai.json
```

### Verbose Output
```bash
# See detailed logging
python3 doc_scraper.py --url https://docs.example.com --name example --verbose
```

## 📦 After Scraping

Once scraping is complete:

### 1. Package the Skill
```bash
python3 package_skill.py output/example/
```

### 2. Optional: Enhance with AI
```bash
# Using Claude Code (free with subscription)
python3 enhance_skill_local.py output/example/

# Using API (costs ~$0.15-$0.30)
python3 enhance_skill.py output/example/
```

### 3. Upload to Claude
Upload the generated `.claudeskill` file to Claude via the skill upload interface.

## 🎯 How It Works

1. **Protection Detection**: The scraper first tests the target URL to detect:
   - Cloudflare protection
   - JavaScript requirements
   - CAPTCHA challenges
   - HTTP error codes (403, 503)

2. **Strategy Selection**: Based on detection, it automatically chooses:
   - `basic` for unprotected sites
   - `undetected` for Cloudflare
   - `playwright` for JavaScript-heavy sites
   - `flaresolverr` for CAPTCHA (requires Docker)

3. **Smart Scraping**:
   - Follows documentation links intelligently
   - Extracts code examples with language detection
   - Categorizes content automatically
   - Respects rate limits

4. **Skill Generation**:
   - Creates organized reference files
   - Generates SKILL.md with examples
   - Builds category index

## ⚠️ Troubleshooting

### "403 Forbidden" Error
The site has anti-bot protection. The scraper should auto-detect this and switch to `undetected` strategy.

### Incomplete Content
Some sites load content dynamically. Try:
```bash
python3 doc_scraper.py --url https://site.com --name site --strategy playwright
```

### Too Slow
If using browser automation is too slow for large sites:
```bash
# Scrape fewer pages
python3 doc_scraper.py --url https://site.com --name site --max-pages 10

# Or use existing data
python3 doc_scraper.py --url https://site.com --name site --skip-scrape
```

## 🔍 Test Any Site First

Always test protection detection before full scraping:
```bash
python3 doc_scraper.py --url https://example.com --test
```

This shows:
- Whether the site is protected
- What protections are detected
- Recommended strategy

## 💡 Pro Tips

1. **Start Small**: Use `--quick` for initial tests
2. **Check Detection**: Use `--test` to see what protection exists
3. **Reuse Data**: If scraping fails partway, use `--skip-scrape` to build from existing data
4. **Save Configs**: For sites you scrape often, create a config file

## 📊 Example Output

```
============================================================
Starting scrape of https://platform.openai.com/docs/
Strategy: undetected (auto-detected)
Max pages: 20
============================================================

✓ https://platform.openai.com/docs/ (3588 chars, 15 code blocks)
✓ https://platform.openai.com/docs/guides (10000 chars, 20 code blocks)
...

============================================================
Scraping Complete
============================================================
Total pages visited: 20
Successful: 18
Failed: 2
No content: 0
============================================================

Building skill from 18 pages...
Created 5 categories
  Created guides.md (8 pages)
  Created api_reference.md (5 pages)
  Created concepts.md (3 pages)
  Created general.md (2 pages)
  Created index.md
  Created SKILL.md

✅ Skill built: output/openai/

📦 To package your skill:
   python3 package_skill.py output/openai/

💡 To enhance with AI:
   python3 enhance_skill_local.py output/openai/
```