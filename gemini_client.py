"""
Google Gemini AI Client.
Handles BATCHED SEO content generation with structured JSON output.
"""

import json
import time
import google.generativeai as genai
from typing import Optional, List
from config import Config


# Batch prompt template for SEO content generation (multiple products)
BATCH_PROMPT_TEMPLATE = """You are an expert ecommerce SEO copywriter. Generate SEO-optimized content for ALL of the following products in ONE response.

PRODUCTS TO PROCESS:
{products_data}

REQUIREMENTS FOR EACH PRODUCT:
1. product_id: The exact product ID provided (MUST match exactly)
2. seo_title: Maximum 60 characters. Include product name and key benefit.
3. meta_description: Maximum 155 characters. Compelling call-to-action.
4. focus_keyword: EXACTLY "{brand} {sku}" format. No extra words. If brand or SKU is missing, use empty string "".
5. short_description: 50-70 words. Highlight key features and benefits.
6. description: 120-150 words. Detailed product information, features, use cases.

FOCUS KEYWORD EXAMPLES:
- Siemens 6ES7214
- Allen Bradley 1756-L83E
- Omron CJ2M-CPU33

RULES:
- Professional ecommerce tone
- No emojis
- No markdown formatting
- No exaggerated claims like "best" or "amazing"
- No keyword stuffing
- Do not mention free shipping or warranty unless specified
- Write in English
- Focus on product features and genuine benefits

CRITICAL: Return ONLY a valid JSON array containing ALL products. No extra text:
[
  {{
    "product_id": 12345,
    "seo_title": "...",
    "meta_description": "...",
    "focus_keyword": "Brand SKU",
    "short_description": "...",
    "description": "..."
  }}
]"""


class GeminiClient:
    """Client for Google Gemini AI content generation with batch support."""
    
    def __init__(self):
        genai.configure(api_key=Config.GEMINI_API_KEY)
        self.model = genai.GenerativeModel(Config.GEMINI_MODEL)
        self.generation_config = genai.types.GenerationConfig(
            temperature=0.7,
            max_output_tokens=4096,  # Increased for batch responses
        )
    
    def extract_brand_from_product(self, product: dict) -> str:
        """
        Extract brand name from product.
        Checks: brand attribute, pa_brand attribute, categories, product name prefix.
        """
        # Check meta_data for brand fields
        meta_data = product.get("meta_data", [])
        for meta in meta_data:
            key = meta.get("key", "").lower()
            if key in ["brand", "_brand", "pa_brand", "product_brand"]:
                value = meta.get("value", "")
                if value and isinstance(value, str):
                    return value.strip()
        
        # Check attributes for brand
        attributes = product.get("attributes", [])
        for attr in attributes:
            attr_name = attr.get("name", "").lower()
            if "brand" in attr_name:
                options = attr.get("options", [])
                if options and len(options) > 0:
                    return str(options[0]).strip()
        
        # Check categories for potential brand (first category might be brand)
        categories = product.get("categories", [])
        if categories:
            # Return first category as potential brand
            first_cat = categories[0].get("name", "")
            if first_cat:
                return first_cat.strip()
        
        return ""
    
    def generate_focus_keyword(self, product: dict) -> str:
        """
        Generate focus keyword as "{Brand} {SKU}".
        Returns empty string if brand or SKU is missing.
        """
        brand = self.extract_brand_from_product(product)
        sku = product.get("sku", "").strip()
        
        if not brand or not sku:
            return ""
        
        return f"{brand} {sku}"
    
    def generate_batch_seo_content(self, products: List[dict]) -> List[dict]:
        """
        Generate SEO content for a BATCH of products in ONE API call.
        Returns list of dicts with product_id and SEO content.
        Returns empty list on complete failure.
        """
        if not products:
            return []
        
        # Build products data string for prompt
        products_data_lines = []
        product_map = {}  # Map product_id to product for focus keyword generation
        
        for product in products:
            product_id = product.get("id")
            product_name = product.get("name", "Unknown Product")
            product_sku = product.get("sku", "N/A")
            brand = self.extract_brand_from_product(product)
            categories = ", ".join([cat.get("name", "") for cat in product.get("categories", [])])
            current_description = product.get("description", "")[:300]  # Limit context
            price = product.get("price", "N/A")
            
            product_map[product_id] = product
            
            products_data_lines.append(f"""
---
Product ID: {product_id}
Name: {product_name}
SKU: {product_sku}
Brand: {brand if brand else "Unknown"}
Categories: {categories if categories else "General"}
Current Description: {current_description if current_description else "No description"}
Price: {price}
---""")
        
        products_data = "\n".join(products_data_lines)
        
        # Build prompt
        prompt = BATCH_PROMPT_TEMPLATE.format(products_data=products_data)
        
        try:
            response = self.model.generate_content(
                prompt,
                generation_config=self.generation_config
            )
            
            if not response or not response.text:
                print(f"[WARN] Empty response from Gemini for batch of {len(products)} products")
                return []
            
            # Parse JSON array response
            results = self._parse_json_array_response(response.text)
            
            if results:
                # Validate each result and enforce focus keyword rules
                validated_results = []
                for result in results:
                    product_id = result.get("product_id")
                    if product_id in product_map:
                        # Enforce focus keyword formula: Brand + SKU only
                        correct_focus_keyword = self.generate_focus_keyword(product_map[product_id])
                        result["focus_keyword"] = correct_focus_keyword
                        result = self._validate_content(result)
                        validated_results.append(result)
                return validated_results
            
            return []
            
        except Exception as e:
            print(f"[ERROR] Gemini API error for batch: {e}")
            return []
    
    def _parse_json_array_response(self, response_text: str) -> Optional[List[dict]]:
        """Parse JSON array from Gemini response, handling potential formatting issues."""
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
            parsed = json.loads(text)
            if isinstance(parsed, list):
                return parsed
            elif isinstance(parsed, dict):
                # Single result returned as object, wrap in list
                return [parsed]
            return None
        except json.JSONDecodeError as e:
            print(f"[WARN] Failed to parse JSON array response: {e}")
            print(f"[DEBUG] Raw response: {response_text[:300]}...")
            return None
    
    def _validate_content(self, content: dict) -> dict:
        """Validate and truncate content to meet requirements."""
        required_keys = ["product_id", "seo_title", "meta_description", "focus_keyword", "short_description", "description"]
        
        for key in required_keys:
            if key not in content:
                content[key] = "" if key != "product_id" else 0
        
        # Truncate to max lengths
        if isinstance(content.get("seo_title"), str) and len(content["seo_title"]) > 60:
            content["seo_title"] = content["seo_title"][:57] + "..."
        
        if isinstance(content.get("meta_description"), str) and len(content["meta_description"]) > 155:
            content["meta_description"] = content["meta_description"][:152] + "..."
        
        return content

