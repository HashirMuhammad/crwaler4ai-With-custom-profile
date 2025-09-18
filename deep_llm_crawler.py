#!/usr/bin/env python3
"""
Deep LLM-Enhanced Crawl4AI - Crawls multiple pages for comprehensive profile analysis
Usage: python deep_llm_crawler.py
"""

import asyncio
import os
import json
from datetime import datetime
from pathlib import Path
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, LLMExtractionStrategy, LLMConfig
from openai_config import OPENAI_API_KEY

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

async def discover_important_pages(crawler, base_url):
    """Discover important pages like About, Contact, FAQ, etc."""
    important_pages = []
    
    try:
        # First, crawl the main page to find links
        result = await crawler.arun(base_url)
        
        if result.success and hasattr(result, 'links'):
            # Look for important page patterns
            important_patterns = [
                'about', 'contact', 'faq', 'team', 'staff', 'company', 'business',
                'services', 'legal', 'terms', 'privacy', 'info', 'who-we-are',
                'our-story', 'mission', 'vision', 'values', 'leadership'
            ]
            
            for link in result.links:
                if isinstance(link, str):
                    link_lower = link.lower()
                    # Check if link contains important patterns
                    for pattern in important_patterns:
                        if pattern in link_lower and base_url in link:
                            important_pages.append(link)
                            break
            
            # Remove duplicates and limit to 5 additional pages
            important_pages = list(set(important_pages))[:5]
            
    except Exception as e:
        print(f"   ⚠️ Could not discover additional pages: {e}")
    
    return important_pages

async def crawl_multiple_pages(crawler, base_url, additional_pages):
    """Crawl multiple pages and combine content"""
    all_content = []
    
    # Crawl main page
    print(f"   📄 Crawling main page: {base_url}")
    try:
        result = await crawler.arun(base_url)
        if result.success:
            all_content.append({
                'url': base_url,
                'content': result.markdown,
                'title': 'Main Page'
            })
    except Exception as e:
        print(f"   ❌ Error crawling main page: {e}")
    
    # Crawl additional pages
    for page_url in additional_pages:
        print(f"   📄 Crawling: {page_url}")
        try:
            result = await crawler.arun(page_url)
            if result.success:
                all_content.append({
                    'url': page_url,
                    'content': result.markdown,
                    'title': 'Additional Page'
                })
        except Exception as e:
            print(f"   ❌ Error crawling {page_url}: {e}")
    
    return all_content

async def analyze_with_llm(all_content, profiles):
    """Analyze all content with LLM for profile selection"""
    
    # Combine all content
    combined_content = "\n\n--- PAGE SEPARATOR ---\n\n".join([
        f"URL: {page['url']}\nContent: {page['content']}" 
        for page in all_content
    ])
    
    # Create LLM extraction strategy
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
            "key_indicators": "array",
            "pages_analyzed": "number"
        },
        instruction=f"""
        Analyze this comprehensive content from multiple pages of a website and select the MOST APPROPRIATE client profile from this list:
        
        {chr(10).join(profiles)}
        
        CONTENT TO ANALYZE:
        {combined_content[:8000]}...
        
        Your task:
        1. Analyze ALL the content from multiple pages
        2. Select the ONE profile that best fits this business/organization
        3. Provide detailed reasoning based on information from multiple pages
        4. Give a confidence score (0-100) - should be higher due to more information
        5. Extract key business information from all pages
        6. Identify specific indicators that led to your choice
        
        IMPORTANT: Return the EXACT profile name as it appears in the list above (without numbering).
        
        Focus on:
        - Business structure (charity, company, partnership, etc.)
        - VAT registration status
        - Employment details
        - Geographic scope (UK, international)
        - Regulatory status
        - Tax implications
        - Company information from About pages
        - Contact details and business registration
        - Team/staff information
        
        Return structured data with your comprehensive analysis and profile selection.
        """
    )
    
    # Create a temporary crawler for LLM analysis
    browser_config = BrowserConfig(headless=True, verbose=False)
    
    async with AsyncWebCrawler(config=browser_config) as temp_crawler:
        # Use a dummy URL for LLM analysis
        crawl_config = CrawlerRunConfig(
            extraction_strategy=extraction_strategy,
            cache_mode="enabled",
            word_count_threshold=1
        )
        
        # Create a mock result with combined content
        class MockResult:
            def __init__(self, content):
                self.markdown = content
                self.success = True
        
        # Analyze with LLM
        try:
            # This is a workaround - we'll use the extraction strategy directly
            result = await temp_crawler.arun("https://example.com", config=crawl_config)
            return result.extracted_content
        except Exception as e:
            print(f"   ❌ Error in LLM analysis: {e}")
            return None

async def deep_crawl_with_llm():
    """Deep crawl URLs with comprehensive LLM analysis"""
    
    # Read URLs and profiles
    urls = await read_urls_from_file("urls.txt")
    profiles = await read_profiles_from_file("profiles.txt")
    
    if not urls:
        print("❌ No URLs found in urls.txt")
        return
    
    print(f"🕷️ Found {len(urls)} URLs to deep crawl")
    print(f"👥 Found {len(profiles)} client profiles")
    print("=" * 60)
    
    # Create output directory
    output_dir = "deep_llm_crawled_data"
    Path(output_dir).mkdir(exist_ok=True)
    
    # Browser configuration
    browser_config = BrowserConfig(
        headless=True,
        verbose=True
    )
    
    async with AsyncWebCrawler(config=browser_config) as crawler:
        for i, url in enumerate(urls, 1):
            print(f"\n[{i}/{len(urls)}] Deep crawling: {url}")
            
            try:
                # Step 1: Discover important pages
                print("   🔍 Discovering important pages...")
                additional_pages = await discover_important_pages(crawler, url)
                print(f"   📄 Found {len(additional_pages)} additional pages to crawl")
                
                # Step 2: Crawl multiple pages
                print("   📚 Crawling multiple pages...")
                all_content = await crawl_multiple_pages(crawler, url, additional_pages)
                print(f"   ✅ Crawled {len(all_content)} pages total")
                
                # Step 3: Analyze with LLM
                print("   🤖 Analyzing with AI...")
                extracted_content = await analyze_with_llm(all_content, profiles)
                
                if extracted_content:
                    # Generate filename
                    domain = url.replace("https://", "").replace("http://", "").split("/")[0]
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    
                    # Save combined content
                    combined_content = "\n\n".join([page['content'] for page in all_content])
                    md_filename = f"{domain}_{timestamp}_combined.md"
                    md_path = os.path.join(output_dir, md_filename)
                    with open(md_path, "w", encoding="utf-8") as f:
                        f.write(combined_content)
                    
                    # Save LLM analysis
                    json_filename = f"{domain}_{timestamp}_analysis.json"
                    json_path = os.path.join(output_dir, json_filename)
                    with open(json_path, "w", encoding="utf-8") as f:
                        f.write(extracted_content)
                    
                    # Display results
                    try:
                        analysis_data = json.loads(extracted_content)
                        if isinstance(analysis_data, list) and len(analysis_data) > 0:
                            profile_data = analysis_data[0]
                            print(f"\n🎯 COMPREHENSIVE PROFILE ANALYSIS:")
                            print(f"   Selected Profile: {profile_data.get('selected_profile', 'N/A')}")
                            print(f"   Confidence Score: {profile_data.get('confidence_score', 'N/A')}/100")
                            print(f"   Business Type: {profile_data.get('business_type', 'N/A')}")
                            print(f"   VAT Status: {profile_data.get('vat_status', 'N/A')}")
                            print(f"   Location: {profile_data.get('location', 'N/A')}")
                            print(f"   Pages Analyzed: {len(all_content)}")
                            print(f"   Reasoning: {profile_data.get('reasoning', 'N/A')[:150]}...")
                    except Exception as e:
                        print(f"   Could not parse analysis: {e}")
                    
                    print(f"✅ Combined content saved: {md_path}")
                    print(f"✅ AI analysis saved: {json_path}")
                    
                else:
                    print(f"❌ Failed to analyze: {url}")
                    
            except Exception as e:
                print(f"❌ Error deep crawling {url}: {str(e)}")
    
    print(f"\n✅ Deep LLM-enhanced crawling completed! Check {output_dir} directory.")

async def main():
    """Main function"""
    print("🤖 Deep LLM-Enhanced Crawl4AI")
    print("🔑 Using OpenAI API for comprehensive analysis")
    print("📚 Crawling multiple pages for complete picture")
    print("👥 Processing client profiles with full information")
    print("=" * 60)
    
    await deep_crawl_with_llm()

if __name__ == "__main__":
    asyncio.run(main())
