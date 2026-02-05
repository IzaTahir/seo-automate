"""
Google Gemini AI Client.
Handles SEO content generation with structured JSON output.
"""

import json
import time
import google.generativeai as genai
from typing import Optional
from config import Config


# Prompt template for SEO content generation
PROMPT_TEMPLATE = """You are an expert ecommerce SEO copywriter. Generate SEO-optimized content for the following product.

PRODUCT DETAILS:
- Name: {product_name}
- SKU: {product_sku}
- Categories: {categories}
- Current Description: {current_description}
- Price: {price}

REQUIREMENTS:
1. SEO Title: Maximum 60 characters. Include product name and key benefit.
2. Meta Description: Maximum 155 characters. Compelling call-to-action, include product name.
3. Short Description: 50-70 words. Highlight key features and benefits.
4. Full Description: 120-150 words. Detailed product information, features, use cases.

RULES:
- Professional ecommerce tone
- No emojis
- No markdown formatting
- No exaggerated claims like "best" or "amazing"
- No keyword stuffing
- Do not mention free shipping or warranty unless specified in product details
- Write in English
- Focus on product features and genuine benefits

CRITICAL: Return ONLY valid JSON in this exact format, nothing else:
{{"seo_title": "your title here", "meta_description": "your meta description here", "short_description": "your short description here", "description": "your full description here"}}"""


class GeminiClient:
    """Client for Google Gemini AI content generation."""
    
    def __init__(self):
        genai.configure(api_key=Config.GEMINI_API_KEY)
        self.model = genai.GenerativeModel(Config.GEMINI_MODEL)
        self.generation_config = genai.types.GenerationConfig(
            temperature=0.7,
            max_output_tokens=1024,
        )
    
    def generate_seo_content(self, product: dict) -> Optional[dict]:
        """
        Generate SEO content for a product.
        Returns dict with seo_title, meta_description, short_description, description.
        Returns None on failure.
        """
        # Extract product details
        product_name = product.get("name", "Unknown Product")
        product_sku = product.get("sku", "N/A")
        categories = ", ".join([cat.get("name", "") for cat in product.get("categories", [])])
        current_description = product.get("description", "")[:500]  # Limit context
        price = product.get("price", "N/A")
        
        # Build prompt
        prompt = PROMPT_TEMPLATE.format(
            product_name=product_name,
            product_sku=product_sku,
            categories=categories if categories else "General",
            current_description=current_description if current_description else "No description available",
            price=price
        )
        
        try:
            response = self.model.generate_content(
                prompt,
                generation_config=self.generation_config
            )
            
            if not response or not response.text:
                print(f"[WARN] Empty response from Gemini for product: {product_name}")
                return None
            
            # Parse JSON response
            content = self._parse_json_response(response.text)
            
            if content:
                # Validate and truncate fields
                content = self._validate_content(content)
            
            return content
            
        except Exception as e:
            print(f"[ERROR] Gemini API error for product {product_name}: {e}")
            return None
    
    def _parse_json_response(self, response_text: str) -> Optional[dict]:
        """Parse JSON from Gemini response, handling potential formatting issues."""
        # Clean response text
        text = response_text.strip()
        
        # Remove markdown code blocks if present
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        
        text = text.strip()
        
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            print(f"[WARN] Failed to parse JSON response: {e}")
            print(f"[DEBUG] Raw response: {response_text[:200]}...")
            return None
    
    def _validate_content(self, content: dict) -> dict:
        """Validate and truncate content to meet requirements."""
        required_keys = ["seo_title", "meta_description", "short_description", "description"]
        
        for key in required_keys:
            if key not in content:
                content[key] = ""
        
        # Truncate to max lengths
        if len(content["seo_title"]) > 60:
            content["seo_title"] = content["seo_title"][:57] + "..."
        
        if len(content["meta_description"]) > 155:
            content["meta_description"] = content["meta_description"][:152] + "..."
        
        return content

