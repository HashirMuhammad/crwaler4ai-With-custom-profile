#!/usr/bin/env python3
"""
Simple Crawl4AI - Reads URLs from urls.txt file
Usage: python simple_crawler.py
"""

import asyncio
import os
from datetime import datetime
from pathlib import Path
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig

async def read_urls_from_file(filename="urls.txt"):
    """Read URLs from urls.txt file"""
    urls = []
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                # Skip empty lines and comments
                if line and not line.startswith('#'):
                    urls.append(line)
        return urls
    except FileNotFoundError:
        print(f"❌ File not found: {filename}")
        print("Please create urls.txt file with URLs (one per line)")
        return []

async def crawl_urls():
    """Crawl all URLs from urls.txt"""
    # Read URLs from file
    urls = await read_urls_from_file("urls.txt")
    
    if not urls:
        return
    
    print(f"🕷️ Found {len(urls)} URLs to crawl")
    print("=" * 50)
    
    # Create output directory
    output_dir = "crawled_data"
    Path(output_dir).mkdir(exist_ok=True)
    
    # Browser configuration
    browser_config = BrowserConfig(
        headless=True,
        verbose=True
    )
    
    # Crawl configuration
    crawl_config = CrawlerRunConfig(
        cache_mode="enabled",
        word_count_threshold=1
    )
    
    async with AsyncWebCrawler(config=browser_config) as crawler:
        for i, url in enumerate(urls, 1):
            print(f"\n[{i}/{len(urls)}] Crawling: {url}")
            
            try:
                result = await crawler.arun(url, config=crawl_config)
                
                if result.success:
                    # Generate filename
                    domain = url.replace("https://", "").replace("http://", "").split("/")[0]
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"{domain}_{timestamp}.md"
                    filepath = os.path.join(output_dir, filename)
                    
                    # Save markdown content
                    with open(filepath, "w", encoding="utf-8") as f:
                        f.write(result.markdown)
                    
                    print(f"✅ Saved: {filepath}")
                    print(f"   Content length: {len(result.markdown)} characters")
                    
                else:
                    print(f"❌ Failed to crawl: {url}")
                    
            except Exception as e:
                print(f"❌ Error crawling {url}: {str(e)}")
    
    print(f"\n✅ Crawling completed! Check {output_dir} directory.")

async def main():
    """Main function"""
    print("🚀 Simple Crawl4AI")
    print("📁 Reading URLs from: urls.txt")
    print("📁 Output directory: crawled_data")
    print("=" * 50)
    
    await crawl_urls()

if __name__ == "__main__":
    asyncio.run(main())
