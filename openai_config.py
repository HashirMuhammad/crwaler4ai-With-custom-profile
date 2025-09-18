# OpenAI Configuration for Crawl4AI
# This file contains your OpenAI API key for LLM extraction features

OPENAI_API_KEY = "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"

# LLM Configuration for extraction
LLM_CONFIG = {
    "provider": "openai/gpt-4o",
    "api_key": OPENAI_API_KEY,
    "model": "gpt-4o",
    "temperature": 0.1,
    "max_tokens": 4000
}

# Extraction schemas for different client profiles
EXTRACTION_SCHEMAS = {
    "All": {
        "title": "string",
        "content": "string", 
        "links": "array",
        "date": "string"
    },
    "Charity": {
        "charity_name": "string",
        "vat_status": "string",
        "assets": "string",
        "employees": "string",
        "location": "string"
    },
    "LTD": {
        "company_name": "string",
        "vat_status": "string",
        "employees": "string",
        "operations": "string"
    },
    "Self_Employed": {
        "business_name": "string",
        "vat_status": "string",
        "employees": "string",
        "location": "string"
    }
}
