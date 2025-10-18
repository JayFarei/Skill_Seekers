# Skill Seeker

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.7+](https://img.shields.io/badge/python-3.7+-blue.svg)](https://www.python.org/downloads/)

**Automatically convert any documentation website into a Claude AI skill in minutes.**

## What is Skill Seeker?

Skill Seeker is an automated tool that transforms any documentation website into a production-ready [Claude AI skill](https://claude.ai). Instead of manually reading and summarizing documentation, Skill Seeker:

1. **Scrapes** documentation websites automatically
2. **Organizes** content into categorized reference files
3. **Enhances** with AI to extract best examples and key concepts
4. **Packages** everything into an uploadable `.zip` file for Claude

**Result:** Get comprehensive Claude skills for any framework, API, or tool in 20-40 minutes instead of hours of manual work.

## Why Use This?

- 🎯 **For Developers**: Quickly create Claude skills for your favorite frameworks (React, Vue, Django, etc.)
- 🎮 **For Game Devs**: Generate skills for game engines (Godot, Unity documentation, etc.)
- 🔧 **For Teams**: Create internal documentation skills for your company's APIs
- 📚 **For Learners**: Build comprehensive reference skills for technologies you're learning

## Key Features

✅ **Universal Scraper** - Works with ANY documentation website
✅ **Automatic Anti-Bot Bypass** - Handles Cloudflare, JavaScript rendering, and more
✅ **AI-Powered Enhancement** - Transforms basic templates into comprehensive guides
✅ **8 Ready-to-Use Presets** - Godot, React, Vue, Django, FastAPI, and more
✅ **Smart Categorization** - Automatically organizes content by topic
✅ **Code Language Detection** - Recognizes Python, JavaScript, C++, GDScript, etc.
✅ **No API Costs** - FREE local enhancement using Claude Code Max
✅ **Caching System** - Scrape once, rebuild instantly

## Quick Example

```bash
# NEW: Just provide URL and name - handles anti-bot protection automatically!
python3 doc_scraper.py --url https://platform.openai.com/docs/ --name openai

# Or use existing presets
python3 doc_scraper.py --config configs/react.json

# Upload the generated .zip to Claude - Done!
```

**Time:** ~5-25 minutes | **Quality:** Production-ready | **Cost:** Free | **Protection Bypass:** Automatic

## How It Works

```mermaid
graph LR
    A[Documentation Website] --> B[Skill Seeker]
    B --> C[Scraper]
    B --> D[AI Enhancement]
    B --> E[Packager]
    C --> F[Organized References]
    D --> F
    F --> E
    E --> G[Claude Skill .zip]
    G --> H[Upload to Claude AI]
```

1. **Scrape**: Extracts all pages from documentation
2. **Categorize**: Organizes content into topics (API, guides, tutorials, etc.)
3. **Enhance**: AI analyzes docs and creates comprehensive SKILL.md with examples
4. **Package**: Bundles everything into a Claude-ready `.zip` file

## 📦 Installation

### Basic Installation (Required)
```bash
pip3 install requests beautifulsoup4
```

### Full Installation with Anti-Bot Bypass (Recommended)
```bash
# Install all dependencies including anti-bot bypass tools
pip3 install -r requirements.txt

# Or install individually:
pip3 install undetected-chromedriver  # For Cloudflare bypass
pip3 install seleniumbase             # Alternative browser automation
pip3 install cloudscraper            # Lightweight protection bypass
pip3 install playwright              # Advanced browser automation
```

## 🔒 Automatic Anti-Bot Protection Bypass

**NEW!** The scraper now automatically detects and bypasses protection mechanisms:

### How It Works
1. **Detection**: Tests the target site for Cloudflare, JavaScript requirements, CAPTCHAs
2. **Strategy Selection**: Automatically chooses the best bypass method
3. **Bypass**: Uses undetected-chromedriver, Playwright, or other strategies as needed

### Supported Protections
- ✅ **Cloudflare** - Including challenges and under-attack mode
- ✅ **JavaScript-Rendered Sites** - React, Vue, Angular docs
- ✅ **Bot Detection** - Headers, user-agent checks
- ✅ **Rate Limiting** - Smart delays and retries

### Test Any Site
```bash
# Test protection detection before scraping
python3 doc_scraper.py --url https://platform.openai.com/docs/ --test

# Output:
# Protected: True
# Protections: cloudflare, javascript
# Recommended Strategy: undetected
```

## 🚀 Quick Start

### Simplest: Just URL and Name (NEW!)

```bash
# The scraper handles everything automatically - including anti-bot protection!
python3 doc_scraper.py --url https://platform.openai.com/docs/ --name openai

# Quick test with 5 pages only
python3 doc_scraper.py --url https://docs.example.com --name example --quick

# Test protection detection first
python3 doc_scraper.py --url https://docs.example.com --test
```

### Use a Preset

```bash
# Install basic dependencies
pip3 install requests beautifulsoup4

# Use existing presets (includes OpenAI!)
python3 doc_scraper.py --config configs/openai.json
python3 doc_scraper.py --config configs/react.json
python3 doc_scraper.py --config configs/godot.json

# See all presets
ls configs/
```

### Interactive Mode

```bash
python3 doc_scraper.py --interactive
```

## 📁 Project Structure

```
skill-seekers/
├── doc_scraper.py          # Main unified scraping tool with auto-detection
├── cloudflare_bypasser.py  # Anti-bot bypass strategies
├── enhance_skill.py        # API-based AI enhancement (optional)
├── enhance_skill_local.py  # Local AI enhancement (optional)
├── package_skill.py        # Create .zip packages
├── configs/                # Preset configurations
│   ├── openai.json        # OpenAI (Cloudflare protected)
│   ├── godot.json         # Godot Engine
│   ├── react.json         # React
│   ├── vue.json           # Vue.js
│   ├── django.json        # Django
│   └── fastapi.json       # FastAPI
├── output/                 # Generated output (auto-created)
│   ├── {name}_data/       # Cached scraped data
│   └── {name}/            # Built skill
└── archive/                # Previous implementations (reference)
```

## ✨ Features

### 1. Auto-Detect Existing Data

```bash
python3 doc_scraper.py --config configs/godot.json

# If data exists:
✓ Found existing data: 245 pages
Use existing data? (y/n): y
⏭️  Skipping scrape, using existing data
```

### 2. Knowledge Generation

**Automatic pattern extraction:**
- Extracts common code patterns from docs
- Detects programming language
- Creates quick reference with real examples
- Smarter categorization with scoring

**Enhanced SKILL.md:**
- Real code examples from documentation
- Language-annotated code blocks
- Common patterns section
- Quick reference from actual usage examples

### 3. Smart Categorization

Automatically infers categories from:
- URL structure
- Page titles
- Content keywords
- With scoring for better accuracy

### 4. Code Language Detection

```python
# Automatically detects:
- Python (def, import, from)
- JavaScript (const, let, =>)
- GDScript (func, var, extends)
- C++ (#include, int main)
- And more...
```

### 5. Skip Scraping

```bash
# Scrape once
python3 doc_scraper.py --config configs/react.json

# Later, just rebuild (instant)
python3 doc_scraper.py --config configs/react.json --skip-scrape
```

### 6. AI-Powered SKILL.md Enhancement (NEW!)

```bash
# Option 1: During scraping (API-based, requires API key)
pip3 install anthropic
export ANTHROPIC_API_KEY=sk-ant-...
python3 doc_scraper.py --config configs/react.json --enhance

# Option 2: During scraping (LOCAL, no API key - uses Claude Code Max)
python3 doc_scraper.py --config configs/react.json --enhance-local

# Option 3: After scraping (API-based, standalone)
python3 enhance_skill.py output/react/

# Option 4: After scraping (LOCAL, no API key, standalone)
python3 enhance_skill_local.py output/react/
```

**What it does:**
- Reads your reference documentation
- Uses Claude to generate an excellent SKILL.md
- Extracts best code examples (5-10 practical examples)
- Creates comprehensive quick reference
- Adds domain-specific key concepts
- Provides navigation guidance for different skill levels
- Automatically backs up original
- **Quality:** Transforms 75-line templates into 500+ line comprehensive guides

**LOCAL Enhancement (Recommended):**
- Uses your Claude Code Max plan (no API costs)
- Opens new terminal with Claude Code
- Analyzes reference files automatically
- Takes 30-60 seconds
- Quality: 9/10 (comparable to API version)

## 🎯 Complete Workflows

### Simplest: Automatic Everything (NEW!)

```bash
# Scraper automatically detects and bypasses protection
python3 doc_scraper.py --url https://platform.openai.com/docs/ --name openai

# Package the result
python3 package_skill.py output/openai/

# Done! Upload the .zip to Claude
```

**Time:** 10-30 minutes (depending on site size and protection level)

### With AI Enhancement

```bash
# 1. Scrape with automatic protection bypass
python3 doc_scraper.py --url https://docs.example.com --name example

# 2. Enhance with AI (LOCAL, no API key)
python3 enhance_skill_local.py output/example/

# 3. Package
python3 package_skill.py output/example/

# 4. Done! Enhanced skill ready
```

**Time:** 10-30 minutes (scraping) + 60 seconds (enhancement)

### Quick Testing Mode

```bash
# Test with just 5 pages
python3 doc_scraper.py --url https://docs.example.com --name example --quick

# Verify it worked
cat output/example/SKILL.md
ls output/example/references/

# If good, scrape more pages
python3 doc_scraper.py --url https://docs.example.com --name example --max-pages 100
```

### Using Existing Data (Fast!)

```bash
# Skip scraping, rebuild from cached data
python3 doc_scraper.py --config configs/openai.json --skip-scrape

# Optional: Enhance
python3 enhance_skill_local.py output/openai/

# Package
python3 package_skill.py output/openai/
```

**Time:** <2 minutes total

## 📋 Available Presets

| Config | Framework | Description | Protection |
|--------|-----------|-------------|------------|
| `openai.json` | OpenAI | AI/LLM Documentation | Cloudflare |
| `godot.json` | Godot Engine | Game development | None |
| `react.json` | React | UI framework | None |
| `vue.json` | Vue.js | Progressive framework | None |
| `django.json` | Django | Python web framework | None |
| `fastapi.json` | FastAPI | Modern Python API | None |

### Using Presets

```bash
# OpenAI (automatically handles Cloudflare protection)
python3 doc_scraper.py --config configs/openai.json

# Godot
python3 doc_scraper.py --config configs/godot.json

# React
python3 doc_scraper.py --config configs/react.json

# Vue
python3 doc_scraper.py --config configs/vue.json

# Django
python3 doc_scraper.py --config configs/django.json

# FastAPI
python3 doc_scraper.py --config configs/fastapi.json
```

## 🎨 Creating Your Own Config

### Option 1: Interactive

```bash
python3 doc_scraper.py --interactive
# Follow prompts, it will create the config for you
```

### Option 2: Copy and Edit

```bash
# Copy a preset
cp configs/react.json configs/myframework.json

# Edit it
nano configs/myframework.json

# Use it
python3 doc_scraper.py --config configs/myframework.json
```

### Config Structure

```json
{
  "name": "myframework",
  "description": "When to use this skill",
  "base_url": "https://docs.myframework.com/",
  "selectors": {
    "main_content": "article",
    "title": "h1",
    "code_blocks": "pre code"
  },
  "url_patterns": {
    "include": ["/docs", "/guide"],
    "exclude": ["/blog", "/about"]
  },
  "categories": {
    "getting_started": ["intro", "quickstart"],
    "api": ["api", "reference"]
  },
  "rate_limit": 0.5,
  "max_pages": 500
}
```

## 📊 What Gets Created

```
output/
├── godot_data/              # Scraped raw data
│   ├── pages/              # JSON files (one per page)
│   └── summary.json        # Overview
│
└── godot/                   # The skill
    ├── SKILL.md            # Enhanced with real examples
    ├── references/         # Categorized docs
    │   ├── index.md
    │   ├── getting_started.md
    │   ├── scripting.md
    │   └── ...
    ├── scripts/            # Empty (add your own)
    └── assets/             # Empty (add your own)
```

## 🎯 Command Line Options

```bash
# Interactive mode
python3 doc_scraper.py --interactive

# Use config file
python3 doc_scraper.py --config configs/godot.json

# Quick mode
python3 doc_scraper.py --name react --url https://react.dev/

# Skip scraping (use existing data)
python3 doc_scraper.py --config configs/godot.json --skip-scrape

# With description
python3 doc_scraper.py \
  --name react \
  --url https://react.dev/ \
  --description "React framework for building UIs"
```

## 💡 Tips

### 1. Test Small First

Edit `max_pages` in config to test:
```json
{
  "max_pages": 20  // Test with just 20 pages
}
```

### 2. Reuse Scraped Data

```bash
# Scrape once
python3 doc_scraper.py --config configs/react.json

# Rebuild multiple times (instant)
python3 doc_scraper.py --config configs/react.json --skip-scrape
python3 doc_scraper.py --config configs/react.json --skip-scrape
```

### 3. Finding Selectors

```python
# Test in Python
from bs4 import BeautifulSoup
import requests

url = "https://docs.example.com/page"
soup = BeautifulSoup(requests.get(url).content, 'html.parser')

# Try different selectors
print(soup.select_one('article'))
print(soup.select_one('main'))
print(soup.select_one('div[role="main"]'))
```

### 4. Check Output Quality

```bash
# After building, check:
cat output/godot/SKILL.md  # Should have real examples
cat output/godot/references/index.md  # Categories
```

## 🐛 Troubleshooting

### "403 Forbidden" or "Access Denied"
The site has anti-bot protection. The scraper should auto-detect and handle this:
```bash
# Scraper will automatically try different strategies
python3 doc_scraper.py --url https://docs.example.com --name example

# If auto-detection fails, force a specific strategy
python3 doc_scraper.py --url https://docs.example.com --name example --strategy undetected
```

### No Content Extracted
Check your CSS selectors:
```bash
# Test selectors manually
python3 -c "
from bs4 import BeautifulSoup
import requests
url = 'https://docs.example.com/page'
soup = BeautifulSoup(requests.get(url).content, 'html.parser')
print(soup.select_one('article'))  # Try different selectors
"
```

Common selectors:
- `article`
- `main`
- `div[role="main"]`
- `.documentation-content`
- `#content`

### JavaScript-Rendered Content
Some sites load content dynamically. The scraper will detect this:
```bash
# Auto-detection will use browser automation if needed
python3 doc_scraper.py --url https://react-docs.com --name react

# Force browser-based scraping
python3 doc_scraper.py --url https://site.com --name site --strategy playwright
```

### Rate Limiting Issues
```bash
# Increase delay between requests (default 0.5s)
# Edit your config file and set:
"rate_limit": 2.0  # 2 seconds between requests
```

### Python 3.13+ Issues
If you see "No module named 'distutils'":
```bash
# Install setuptools
pip3 install setuptools>=70.0.0

# Or use full requirements
pip3 install -r requirements.txt
```

### Force Re-scrape
```bash
# Delete cached data
rm -rf output/{name}_data/

# Re-scrape
python3 doc_scraper.py --url https://docs.example.com --name example
```

### Test Protection Detection
Always test first:
```bash
python3 doc_scraper.py --url https://example.com --test

# Output shows:
# - Protection type (Cloudflare, JavaScript, etc.)
# - Recommended strategy
# - Success likelihood
```

### Common Protection Bypass Issues

**Cloudflare Challenge Loop:**
```bash
# Use undetected-chromedriver (most reliable)
python3 doc_scraper.py --url https://site.com --name site --strategy undetected

# If that fails, try FlareSolverr (requires Docker)
docker run -d --name flaresolverr -p 8191:8191 ghcr.io/flaresolverr/flaresolverr:latest
python3 doc_scraper.py --url https://site.com --name site --strategy flaresolverr
```

**CAPTCHA Required:**
Unfortunately, CAPTCHAs require manual solving. Consider:
- Using the site's API if available
- Checking for alternative documentation sources
- Using FlareSolverr which can sometimes bypass simple CAPTCHAs

## 📈 Performance

| Task | Time | Notes |
|------|------|-------|
| Scraping | 15-45 min | First time only |
| Building | 1-3 min | Fast! |
| Re-building | <1 min | With --skip-scrape |
| Packaging | 5-10 sec | Final zip |

## ✅ Summary

**One tool does everything:**
1. ✅ Scrapes documentation
2. ✅ Auto-detects existing data
3. ✅ Generates better knowledge
4. ✅ Creates enhanced skills
5. ✅ Works with presets or custom configs
6. ✅ Supports skip-scraping for fast iteration

**Simple structure:**
- `doc_scraper.py` - The tool
- `configs/` - Presets
- `output/` - Everything else

**Better output:**
- Real code examples with language detection
- Common patterns extracted from docs
- Smart categorization
- Enhanced SKILL.md with actual examples

## 📚 Documentation

- **[QUICKSTART.md](QUICKSTART.md)** - Get started in 3 steps
- **[docs/ENHANCEMENT.md](docs/ENHANCEMENT.md)** - AI enhancement guide
- **[docs/UPLOAD_GUIDE.md](docs/UPLOAD_GUIDE.md)** - How to upload skills to Claude
- **[docs/CLAUDE.md](docs/CLAUDE.md)** - Technical architecture
- **[STRUCTURE.md](STRUCTURE.md)** - Repository structure

## 🎮 Ready?

```bash
# Try Godot
python3 doc_scraper.py --config configs/godot.json

# Try React
python3 doc_scraper.py --config configs/react.json

# Or go interactive
python3 doc_scraper.py --interactive
```

## 📝 License

MIT License - see [LICENSE](LICENSE) file for details

---

Happy skill building! 🚀
