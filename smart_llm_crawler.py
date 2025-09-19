#!/usr/bin/env python3
"""
Smart LLM-Enhanced Crawl4AI - AI decides which pages to crawl for profile analysis
Usage: python smart_llm_crawler.py
"""

import asyncio
import os
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, LLMExtractionStrategy, LLMConfig
from openai_config import OPENAI_API_KEY

# Fix Windows console encoding issue
if sys.platform == 'win32':
    # Set environment variable for UTF-8 support
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    
    import codecs
    try:
        # Try to set UTF-8 encoding for stdout/stderr
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.detach())
        sys.stderr = codecs.getwriter('utf-8')(sys.stderr.detach())
    except Exception:
        # Fallback: wrap with error handling
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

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
        print(f"File not found: {filename}")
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
        print(f"File not found: {filename}")
        return []

async def get_all_links_from_site(crawler, base_url):
    """Get all links from the main page"""
    try:
        result = await crawler.arun(base_url)
        if result.success:
            # Filter links to same domain
            domain = base_url.replace("https://", "").replace("http://", "").split("/")[0]
            same_domain_links = []
            
            # Check if result has links attribute
            if hasattr(result, 'links') and result.links:
                for link in result.links:
                    if isinstance(link, str) and domain in link and link != base_url:
                        same_domain_links.append(link)
            
            # Also try to extract links from the HTML content
            if hasattr(result, 'html') and result.html:
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(result.html, 'html.parser')
                for link in soup.find_all('a', href=True):
                    href = link['href']
                    if href.startswith('/'):
                        href = base_url.rstrip('/') + href
                    if href.startswith('http') and domain in href and href != base_url:
                        same_domain_links.append(href)
            
            # Remove duplicates
            same_domain_links = list(set(same_domain_links))
            
            return same_domain_links
    except Exception as e:
        print(f"    Could not get links: {e}")
    
    return []

async def ask_ai_which_pages_to_crawl(crawler, base_url, all_links, profiles):
    """Ask AI which pages are most important for profile analysis"""
    
    if not all_links:
        print("    No additional pages found, will analyze main page only")
        return None
    
    # First, get the main page content to understand the website
    print("   Getting main page content for AI analysis...")
    try:
        main_result = await crawler.arun(base_url)
        if not main_result.success:
            print("    Could not get main page content")
            return None
        
        # Create a list of all available links
        links_text = "\n".join([f"{i+1}. {link}" for i, link in enumerate(all_links[:20])])  # Limit to 20 links
        
        # Use the main page content to help AI decide
        main_content = main_result.markdown[:2000]  # First 2000 chars of main page
        
        extraction_strategy = LLMExtractionStrategy(
            llm_config=LLMConfig(
                provider="openai/gpt-4o",
                api_token=OPENAI_API_KEY
            ),
            schema={
                "recommended_pages": "array",
                "reasoning": "string",
                "priority_order": "array"
            },
            instruction=f"""
            You are a business analysis expert. I need to determine the client profile for a business from this list:
            
            {chr(10).join(profiles)}
            
            MAIN PAGE CONTENT (to understand the business):
            {main_content}
            
            Available pages to crawl from this website:
            {links_text}
            
            Your task:
            1. Look for standard business navigation pages that typically appear in website app bars/navigation
            2. Select 3-5 pages that would give the best information for profile selection
            3. PRIORITIZE these standard business pages in this exact order:
               - Pages containing "our-story", "about", "about-us" (business structure, company info)
               - Pages containing "our-team", "team", "staff" (employee information)
               - Pages containing "clients", "client" (business relationships)
               - Pages containing "contact", "contact-us" (company details, location)
               - Pages containing "legal", "privacy", "terms" (regulatory info)
            4. AVOID portfolio/work pages unless no standard business pages are available
            5. Explain why each page is important for business profile analysis
            
            Focus on pages that would reveal:
            - Business structure (company, charity, partnership, etc.)
            - VAT registration status
            - Employee information
            - Geographic scope
            - Regulatory compliance
            - Company registration details
            
            Return the URLs of the most important pages in priority order.
            """
        )
        
        # Use the main page result to run LLM analysis
        crawl_config = CrawlerRunConfig(
            extraction_strategy=extraction_strategy,
            cache_mode="enabled",
            word_count_threshold=1
        )
        
        # Run the extraction on the main page result
        result = await crawler.arun(base_url, config=crawl_config)
        return result.extracted_content
        
    except Exception as e:
        print(f"    Error asking AI for page recommendations: {e}")
        return None

async def crawl_recommended_pages(crawler, base_url, recommended_pages):
    """Crawl the pages recommended by AI using multi-threading"""
    all_content = []
    
    # Always crawl main page first
    print(f"   Crawling main page: {base_url}")
    try:
        result = await crawler.arun(base_url)
        if result.success:
            all_content.append({
                'url': base_url,
                'content': result.markdown,
                'title': 'Main Page'
            })
    except Exception as e:
        print(f"    Error crawling main page: {e}")
    
    # Multi-threaded crawling of AI-recommended pages
    if recommended_pages:
        print(f"   Multi-threading {len(recommended_pages)} AI-recommended pages...")
        try:
            from crawl4ai import MemoryAdaptiveDispatcher
            
            # Use Crawl4AI's built-in parallel processing
            crawl_config = CrawlerRunConfig(cache_mode="enabled")
            
            # Create dispatcher for intelligent resource management
            dispatcher = MemoryAdaptiveDispatcher(
                memory_threshold_percent=85.0,
                max_session_permit=min(len(recommended_pages), 5),  # Max 5 concurrent pages
                check_interval=1.0
            )
            
            print(f"   Starting parallel crawl of {len(recommended_pages)} pages...")
            start_parallel = time.time()
            
            # Crawl all recommended pages in parallel
            results = await crawler.arun_many(
                urls=recommended_pages,
                config=crawl_config,
                dispatcher=dispatcher
            )
            
            parallel_time = time.time() - start_parallel
            successful_crawls = 0
            
            for result in results:
                if result.success:
                    all_content.append({
                        'url': result.url,
                        'content': result.markdown,
                        'title': 'AI-Recommended Page'
                    })
                    successful_crawls += 1
                else:
                    print(f"    Failed to crawl {result.url}: {result.error_message}")
            
            # Calculate speedup
            estimated_sequential_time = len(recommended_pages) * 3  # Estimate 3 seconds per page
            speedup = estimated_sequential_time / parallel_time if parallel_time > 0 else 1
            
            print(f"   Parallel crawling completed: {successful_crawls}/{len(recommended_pages)} pages in {parallel_time:.1f}s")
            print(f"   Estimated speedup: {speedup:.1f}x faster than sequential")
                        
        except Exception as e:
            print(f"    Parallel crawling failed ({e}), falling back to sequential...")
            # Fallback to sequential crawling
            for page_url in recommended_pages:
                print(f"   Crawling AI-recommended page: {page_url}")
                try:
                    result = await crawler.arun(page_url)
                    if result.success:
                        all_content.append({
                            'url': page_url,
                            'content': result.markdown,
                            'title': 'AI-Recommended Page'
                        })
                except Exception as page_error:
                    print(f"    Error crawling {page_url}: {page_error}")
    
    return all_content

async def analyze_with_llm(all_content, profiles):
    """Analyze all content with LLM for profile selection"""
    
    # Combine all content
    combined_content = "\n\n--- PAGE SEPARATOR ---\n\n".join([
        f"URL: {page['url']}\nContent: {page['content']}" 
        for page in all_content
    ])
    
    # Add "None" option to profiles list
    profiles_with_none = profiles + ["None"]
    
    # Create LLM extraction strategy
    extraction_strategy = LLMExtractionStrategy(
        llm_config=LLMConfig(
            provider="openai/gpt-4o",
            api_token=OPENAI_API_KEY
        ),
        schema={
            "SelectedProfile": "string",
            "Reasoning": "string",
            "ConfidenceScore": "number",
            "BusinessType": "string",
            "VatStatus": "string",
            "EmployeeCount": "string",
            "Location": "string",
            "KeyIndicators": "array",
            "PagesAnalyzed": "number",
            "EvidenceFromPages": "array"
        },
        instruction=f"""
        Analyze this comprehensive content from AI-selected pages and select the MOST APPROPRIATE client profile from this list:
        
        {chr(10).join(profiles)}
        
        CONTENT TO ANALYZE:
        {combined_content[:10000]}...
        
        Your task:
        1. Analyze ALL the content from the AI-selected pages
        2. Select the ONE profile that best fits this business/organization
        3. Provide detailed reasoning based on specific evidence from multiple pages
        4. Give a confidence score (0-100) - should be higher due to targeted information
        5. Extract key business information from all pages
        6. Identify specific indicators that led to your choice
        7. List which pages provided the most valuable evidence
        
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
    
    # We need to use the actual combined content, not a dummy URL
    # Let's create a proper approach using the existing crawler
    try:
        # Create a temporary result object with our combined content
        from crawl4ai.models import CrawlResult
        
        # Create a dummy CrawlResult with our combined content
        dummy_result = CrawlResult(
            url="combined_content",
            markdown=combined_content,
            html="",
            success=True
        )
        
        # Use the extraction strategy directly on our content
        # We'll need to modify the approach since we can't easily pass custom content to LLMExtractionStrategy
        # Let's use a different approach - create a simple HTTP request to OpenAI directly
        
        import openai
        client = openai.OpenAI(api_key=OPENAI_API_KEY)
        
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system",
                    "content": f"""
                    You are a business analysis expert. Analyze this comprehensive content and select the MOST APPROPRIATE client profile from this EXACT list:
                    
                    {chr(10).join(profiles_with_none)}
                    
                    IMPORTANT NOTES:
                    - "All - picks up on every news item" should be selected for general news/media companies or businesses that aggregate content
                    - You MUST select the EXACT profile name as it appears in the list above
                    - Consider the business structure, VAT status, employees, and operations carefully
                    - If the business doesn't fit specific categories, consider "All" or general profiles
                    - If NO profile matches or fits the business, select "None" as the profile
                    
                    Return a JSON response with the following structure:
                    {{
                        "SelectedProfile": "string",
                        "Reasoning": "string", 
                        "ConfidenceScore": "number",
                        "BusinessType": "string",
                        "VatStatus": "string",
                        "EmployeeCount": "string",
                        "Location": "string",
                        "KeyIndicators": ["array"],
                        "PagesAnalyzed": "number",
                        "PagesCrawled": ["array of URLs"],
                        "EvidenceFromPages": ["array"]
                    }}
                    """
                },
                {
                    "role": "user", 
                    "content": f"""Analyze this content: {combined_content[:8000]}
                    
                    The following pages were crawled and analyzed:
                    {chr(10).join([f"- {page['url']}" for page in all_content])}
                    
                    Include these URLs in the "pages_crawled" field of your JSON response."""
                }
            ],
            temperature=0.7,
            max_tokens=1000
        )
        
        return response.choices[0].message.content
        
    except Exception as e:
        print(f"    Error in LLM analysis: {e}")
        return None

async def smart_crawl_with_llm(url=None):
    """Smart crawl a single URL with AI-guided page selection"""
    
    # Get URL from command line argument or use default
    if url is None:
        import sys
        if len(sys.argv) > 1:
            url = sys.argv[1]
        else:
            print(" Please provide a URL as command line argument")
            print("Usage: python smart_llm_crawler.py <URL>")
            return None
    
    # Read profiles
    profiles = await read_profiles_from_file("profiles.txt")
    
    print(f"Smart crawling URL: {url}")
    print(f"Found {len(profiles)} client profiles")
    print("=" * 60)
    
    # Browser configuration
    browser_config = BrowserConfig(
        headless=True,
        verbose=True
    )
    
    async with AsyncWebCrawler(config=browser_config) as crawler:
        print(f"\nSmart crawling: {url}")
        
        try:
                # Step 1: Get all links from the site
                print("    Discovering all pages on the site...")
                all_links = await get_all_links_from_site(crawler, url)
                print(f"    Found {len(all_links)} total pages on the site")
                
                # Step 2: Ask AI which pages to crawl
                print("    Asking AI which pages are most important...")
                ai_recommendations = await ask_ai_which_pages_to_crawl(crawler, url, all_links, profiles)
                
                if ai_recommendations:
                    try:
                        recommendations_data = json.loads(ai_recommendations)
                        if isinstance(recommendations_data, list) and len(recommendations_data) > 0:
                            recommended_pages = recommendations_data[0].get('recommended_pages', [])
                            reasoning = recommendations_data[0].get('reasoning', 'No reasoning provided')
                            
                            print(f"    AI recommended {len(recommended_pages)} pages:")
                            for j, page in enumerate(recommended_pages, 1):
                                print(f"      {j}. {page}")
                            print(f"    AI reasoning: {reasoning[:100]}...")
                        else:
                            print("    Could not parse AI recommendations, using first 3 pages")
                            recommended_pages = all_links[:3]
                    except Exception as e:
                        print(f"    Could not parse AI recommendations: {e}")
                        recommended_pages = all_links[:3]
                else:
                    print("    No AI recommendations, using first 3 pages")
                    recommended_pages = all_links[:3]
                
                # Step 3: Crawl AI-recommended pages
                print("    Crawling AI-recommended pages...")
                all_content = await crawl_recommended_pages(crawler, url, recommended_pages)
                print(f"    Crawled {len(all_content)} pages total")
                
                # Step 4: Analyze with LLM
                print("    Analyzing with AI...")
                extracted_content = await analyze_with_llm(all_content, profiles)
                
                if extracted_content:
                    # Display results
                    try:
                        # Clean the content - remove markdown code blocks if present
                        clean_content = extracted_content.strip()
                        
                        # Remove markdown code blocks more robustly
                        if '```json' in clean_content:
                            # Find the start and end of JSON content
                            start = clean_content.find('```json') + 7
                            end = clean_content.rfind('```')
                            if end > start:
                                clean_content = clean_content[start:end].strip()
                        elif clean_content.startswith('```'):
                            # Handle case where it starts with just ```
                            clean_content = clean_content[3:]
                            if clean_content.endswith('```'):
                                clean_content = clean_content[:-3]
                            clean_content = clean_content.strip()
                        
                        # Additional cleanup - remove any remaining ``` markers
                        clean_content = clean_content.replace('```json', '').replace('```', '').strip()
                        
                        # Try to parse as JSON object first
                        analysis_data = json.loads(clean_content)
                        
                        # Handle both list and object formats
                        if isinstance(analysis_data, list) and len(analysis_data) > 0:
                            profile_data = analysis_data[0]
                        elif isinstance(analysis_data, dict):
                            profile_data = analysis_data
                        else:
                            print(f"   Unexpected analysis format")
                            return None
                            
                        print(f"\nSMART PROFILE ANALYSIS:")
                        print(f"   Selected Profile: {profile_data.get('selected_profile', 'N/A')}")
                        print(f"   Confidence Score: {profile_data.get('confidence_score', 'N/A')}/100")
                        print(f"   Business Type: {profile_data.get('business_type', 'N/A')}")
                        print(f"   VAT Status: {profile_data.get('vat_status', 'N/A')}")
                        print(f"   Location: {profile_data.get('location', 'N/A')}")
                        print(f"   Pages Analyzed: {len(all_content)}")
                        print(f"   Pages Crawled:")
                        for i, page in enumerate(all_content, 1):
                            print(f"      {i}. {page['url']}")
                        print(f"   Reasoning: {profile_data.get('reasoning', 'N/A')[:150]}...")
                        
                        # Return the JSON data instead of saving to file
                        return clean_content
                    except Exception as e:
                        print(f"   Could not parse analysis: {e}")
                        print(f"   Raw content: {extracted_content[:200]}...")
                        # Try to extract JSON manually if parsing fails
                        try:
                            import re
                            json_match = re.search(r'\{.*\}', extracted_content, re.DOTALL)
                            if json_match:
                                json_str = json_match.group(0)
                                analysis_data = json.loads(json_str)
                                if isinstance(analysis_data, dict):
                                    profile_data = analysis_data
                                    print(f"\nSMART PROFILE ANALYSIS (Fallback):")
                                    print(f"   Selected Profile: {profile_data.get('selected_profile', 'N/A')}")
                                    print(f"   Confidence Score: {profile_data.get('confidence_score', 'N/A')}/100")
                                    print(f"   Business Type: {profile_data.get('business_type', 'N/A')}")
                                    print(f"   VAT Status: {profile_data.get('vat_status', 'N/A')}")
                                    print(f"   Location: {profile_data.get('location', 'N/A')}")
                                    print(f"   Pages Analyzed: {len(all_content)}")
                                    print(f"   Reasoning: {profile_data.get('reasoning', 'N/A')[:150]}...")
                                    
                                    # Return the JSON data
                                    return json_str
                        except Exception as e2:
                            print(f"   Fallback parsing also failed: {e2}")
                            return None
                    
                else:
                    print(f"Failed to analyze: {url}")
                    return None
                    
        except Exception as e:
            print(f"Error smart crawling {url}: {str(e)}")
            return None
    
    print(f"\nSmart LLM-enhanced crawling completed!")

async def main():
    """Main function"""
    print("Smart LLM-Enhanced Crawl4AI")
    print("Using OpenAI API for intelligent page selection")
    print("AI decides which pages to crawl for best profile analysis")
    print("Processing client profiles with targeted information")
    print("=" * 60)
    
    result = await smart_crawl_with_llm()
    
    if result:
        print(f"\nJSON RESPONSE:")
        print("=" * 60)
        print(result)
        print("=" * 60)
    else:
        print("\nNo JSON result returned")

if __name__ == "__main__":
    asyncio.run(main())
