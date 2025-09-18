# Simple Crawl4AI Usage

## 🚀 Quick Start

### 1. Edit URLs
Edit the `urls.txt` file to add your URLs (one per line):

```
# URLs to crawl - one per line
# Lines starting with # are comments and will be ignored

https://www.example.com
https://www.nbcnews.com/business
https://docs.crawl4ai.com
```

### 2. Run Crawler
```bash
python simple_crawler.py
```

### 3. Check Results
All crawled content will be saved in the `crawled_data/` directory:
- `www.example.com_20250918_154700.md`
- `www.nbcnews.com_20250918_154706.md`
- `docs.crawl4ai.com_20250918_154712.md`

## 📁 File Structure

```
crawl4ai/
├── urls.txt              # ← Add your URLs here
├── simple_crawler.py     # ← Main crawler script
├── crawled_data/         # ← Output directory
│   ├── domain_timestamp.md
│   └── ...
└── README_SIMPLE.md      # ← This file
```

## 🔧 How to Add URLs

1. Open `urls.txt`
2. Add one URL per line
3. Lines starting with `#` are comments
4. Save the file
5. Run `python simple_crawler.py`

## 📄 Output

Each URL creates a markdown file with:
- Clean, readable content
- Timestamp in filename
- Domain name for easy identification

## ⚡ That's it!

No complex configuration needed. Just edit `urls.txt` and run the script!
