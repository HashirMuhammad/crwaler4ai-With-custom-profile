#!/usr/bin/env python3
"""
LLM-Enhanced Crawl4AI - Uses OpenAI for intelligent content extraction
Usage: python llm_crawler.py
"""

import asyncio
import os
from datetime import datetime
from pathlib import Path
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, LLMExtractionStrategy, LLMConfig
from openai_config import OPENAI_API_KEY, LLM_CONFIG, EXTRACTION_SCHEMAS

async def read_urls_from_file(filename="urls.txt"):
    """Read URLs from urls.txt file"""
    urls = []
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    urls.append(line)
        return urls
    except FileNotFoundError:
        print(f"❌ File not found: {filename}")
        return []

async def read_profiles_from_file(filename="profiles.txt"):
    """Read client profiles from profiles.txt file"""
    profiles = []
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    profiles.append(line)
        return profiles
    except FileNotFoundError:
        print(f"❌ File not found: {filename}")
        return []

async def crawl_with_llm_extraction():
    """Crawl URLs with LLM extraction based on client profiles"""
    
    # Read URLs and profiles
    urls = await read_urls_from_file("urls.txt")
    profiles = await read_profiles_from_file("profiles.txt")
    
    if not urls:
        print("❌ No URLs found in urls.txt")
        return
    
    print(f"🕷️ Found {len(urls)} URLs to crawl")
    print(f"👥 Found {len(profiles)} client profiles")
    print("=" * 60)
    
    # Create output directory
    output_dir = "llm_crawled_data"
    Path(output_dir).mkdir(exist_ok=True)
    
    # Browser configuration
    browser_config = BrowserConfig(
        headless=True,
        verbose=True
    )
    
    async with AsyncWebCrawler(config=browser_config) as crawler:
        for i, url in enumerate(urls, 1):
            print(f"\n[{i}/{len(urls)}] Crawling: {url}")
            
            try:
                # Create LLM extraction strategy with profile selection
                extraction_strategy = LLMExtractionStrategy(
                    llm_config=LLMConfig(
                        provider="openai/gpt-4o",
                        api_token=OPENAI_API_KEY
                    ),
                    schema={
                        "selected_profile": "string",
                        "reasoning": "string",
                        "confidence_score": "number",
                        "business_type": "string",
                        "vat_status": "string",
                        "employee_count": "string",
                        "location": "string",
                        "key_indicators": "array"
                    },
                    instruction=f"""
                    Analyze this webpage content and select the MOST APPROPRIATE client profile from this list:
                    
                    {chr(10).join(profiles)}
                    
                    Your task:
                    1. Select the ONE profile that best fits this business/organization
                    2. Provide detailed reasoning for your selection
                    3. Give a confidence score (0-100)
                    4. Extract key business information
                    5. Identify specific indicators that led to your choice
                    
                    IMPORTANT: Return the EXACT profile name as it appears in the list above (without numbering).
                    
                    Focus on:
                    - Business structure (charity, company, partnership, etc.)
                    - VAT registration status
                    - Employment details
                    - Geographic scope (UK, international)
                    - Regulatory status
                    - Tax implications
                    
                    Return structured data with your analysis and profile selection.
                    """
                )
                
                # Crawl configuration with LLM extraction
                crawl_config = CrawlerRunConfig(
                    extraction_strategy=extraction_strategy,
                    cache_mode="enabled",
                    word_count_threshold=1
                )
                
                result = await crawler.arun(url, config=crawl_config)
                
                if result.success:
                    # Generate filename
                    domain = url.replace("https://", "").replace("http://", "").split("/")[0]
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    
                    # Save markdown content
                    md_filename = f"{domain}_{timestamp}.md"
                    md_path = os.path.join(output_dir, md_filename)
                    with open(md_path, "w", encoding="utf-8") as f:
                        f.write(result.markdown)
                    
                    # Save LLM extracted content
                    if result.extracted_content:
                        json_filename = f"{domain}_{timestamp}_extracted.json"
                        json_path = os.path.join(output_dir, json_filename)
                        with open(json_path, "w", encoding="utf-8") as f:
                            f.write(result.extracted_content)
                        print(f"✅ LLM extraction saved: {json_path}")
                        
                        # Display profile selection results
                        try:
                            import json
                            extracted_data = json.loads(result.extracted_content)
                            if isinstance(extracted_data, list) and len(extracted_data) > 0:
                                profile_data = extracted_data[0]
                                print(f"\n🎯 PROFILE ANALYSIS:")
                                print(f"   Selected Profile: {profile_data.get('selected_profile', 'N/A')}")
                                print(f"   Confidence Score: {profile_data.get('confidence_score', 'N/A')}/100")
                                print(f"   Business Type: {profile_data.get('business_type', 'N/A')}")
                                print(f"   VAT Status: {profile_data.get('vat_status', 'N/A')}")
                                print(f"   Location: {profile_data.get('location', 'N/A')}")
                                print(f"   Reasoning: {profile_data.get('reasoning', 'N/A')[:100]}...")
                        except Exception as e:
                            print(f"   Could not parse profile selection: {e}")
                    
                    print(f"✅ Markdown saved: {md_path}")
                    print(f"   Content length: {len(result.markdown)} characters")
                    
                else:
                    print(f"❌ Failed to crawl: {url}")
                    
            except Exception as e:
                print(f"❌ Error crawling {url}: {str(e)}")
    
    print(f"\n✅ LLM-enhanced crawling completed! Check {output_dir} directory.")

async def main():
    """Main function"""
    print("🤖 LLM-Enhanced Crawl4AI")
    print("🔑 Using OpenAI API for intelligent extraction")
    print("👥 Processing client profiles for targeted extraction")
    print("=" * 60)
    
    await crawl_with_llm_extraction()

if __name__ == "__main__":
    asyncio.run(main())
