# WooCommerce SEO Automation with Google Gemini AI

Automated SEO content generation for WooCommerce products using Google Gemini AI (free tier). Updates product descriptions and Rank Math SEO metadata at scale with **batch processing** for efficient API usage.

## Features

- Reads products via WooCommerce REST API v3
- Generates SEO-optimized content using **Gemini 2.0 Flash** (latest free model)
- **Batch processing**: 5-10 products per API call (critical for 40,000+ products)
- Updates full description, short description, SEO title, meta description, and **focus keyword**
- Integrates with Rank Math SEO plugin (including Focus Keyword field)
- Handles 50,000+ products with pagination
- Smart filtering (skips products with existing SEO title, focus keyword, or missing SKU)
- Rate limiting to respect API limits
- Comprehensive error handling and retry logic
- Progress logging and summary reports

## Requirements

- Python 3.10+
- WooCommerce store with REST API enabled
- Rank Math SEO plugin installed
- Google Gemini API key (free tier)

## Installation

1. **Clone or copy the project folder**

2. **Create virtual environment (recommended)**
   ```powershell
   cd woo_seo_automation
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

3. **Install dependencies**
   ```powershell
   pip install -r requirements.txt
   ```

## Configuration

1. Rename `env_example.txt` to `.env`

2. Fill in your credentials:
   ```
   WOO_STORE_URL=https://yourstore.com
   WOO_CONSUMER_KEY=ck_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   WOO_CONSUMER_SECRET=cs_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   GEMINI_API_KEY=AIzaSyxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   ```

### Getting API Keys

**WooCommerce REST API:**
1. Go to WooCommerce → Settings → Advanced → REST API
2. Click "Add Key"
3. Set permissions to "Read/Write"
4. Copy Consumer Key and Consumer Secret

**Google Gemini API:**
1. Visit https://aistudio.google.com/app/apikey
2. Create a new API key
3. Copy the key

## Usage

### Dry Run (Recommended First)
Test without making any changes:
```powershell
python main.py --dry-run
```

### Process Limited Products
Test with a small batch:
```powershell
python main.py --limit 10
```

### Process All Products
Run full automation:
```powershell
python main.py
```

### Combined Options
```powershell
python main.py --dry-run --limit 5
```

## How It Works

### Processing Logic (Batch Mode)

1. Fetches products in batches of 20 (WooCommerce pagination)
2. For each product, checks:
   - Has SKU? (skip if missing)
   - Has existing `rank_math_title`? (skip if present)
   - Has existing `rank_math_focus_keyword`? (skip if present)
3. Collects products into batches of 5 (configurable)
4. Sends **entire batch** to Gemini AI in ONE API call
5. Receives structured JSON array with SEO content for all products
6. Updates each product via WooCommerce API
7. Waits 2 seconds before next batch

### Generated Content

| Field | Specifications |
|-------|----------------|
| SEO Title | Max 60 characters |
| Meta Description | Max 155 characters |
| **Focus Keyword** | `{Brand} {SKU}` format (e.g., "Siemens 6ES7214") |
| Short Description | 50-70 words |
| Full Description | 120-150 words |

### Focus Keyword Rules

The focus keyword follows a **strict formula**:
```
Focus Keyword = "{Brand Name} {SKU}"
```

**Examples:**
- Siemens 6ES7214
- Allen Bradley 1756-L83E
- Omron CJ2M-CPU33

**Rules:**
- No extra words allowed
- If brand or SKU is missing, focus keyword is skipped for that product
- Brand is extracted from: meta_data, attributes, or first category

### Content Guidelines

The AI follows these rules:
- Professional ecommerce tone
- No emojis or markdown
- No exaggerated claims
- No keyword stuffing
- No false promises (shipping, warranty)
- English language only

## File Structure

```
woo_seo_automation/
├── main.py             # Entry point with CLI arguments
├── config.py           # Configuration and environment variables
├── woo_client.py       # WooCommerce REST API client
├── gemini_client.py    # Google Gemini AI client
├── processor.py        # Main processing orchestration
├── requirements.txt    # Python dependencies
├── env_example.txt     # Environment template
└── README.md           # This file
```

## API Payload Example

Update request sent to WooCommerce:

```json
{
  "description": "Discover the premium quality of our Classic Cotton T-Shirt, designed for everyday comfort and style. Crafted from 100% organic cotton, this versatile piece features a relaxed fit that flatters all body types. The breathable fabric keeps you cool throughout the day, while reinforced stitching ensures long-lasting durability. Perfect for casual outings, work-from-home days, or layering under jackets. Available in multiple sizes to suit your preference.",
  "short_description": "Experience ultimate comfort with our Classic Cotton T-Shirt. Made from soft, breathable organic cotton with a modern relaxed fit. Durable construction meets everyday style for a wardrobe essential you will reach for again and again.",
  "meta_data": [
    {
      "key": "rank_math_title",
      "value": "Classic Cotton T-Shirt - Soft Organic Comfort"
    },
    {
      "key": "rank_math_description",
      "value": "Shop our Classic Cotton T-Shirt made from organic cotton. Soft, breathable, and built to last. Find your perfect fit today."
    },
    {
      "key": "rank_math_focus_keyword",
      "value": "BrandName SHIRT-002"
    }
  ]
}
```

## Gemini Batch Response Format

Each batch request returns a JSON array:

```json
[
  {
    "product_id": 12345,
    "seo_title": "Siemens 6ES7214 PLC Module for Industrial Automation",
    "meta_description": "Shop Siemens 6ES7214 PLC module. Reliable controller for manufacturing.",
    "focus_keyword": "Siemens 6ES7214",
    "short_description": "...",
    "description": "..."
  },
  {
    "product_id": 12346,
    "seo_title": "...",
    "...": "..."
  }
]
```

## Rate Limiting & Batch Settings

| Setting | Value | Description |
|---------|-------|-------------|
| Products per WooCommerce page | 20 | Pagination for fetching |
| **Batch size** | 5 | Products per Gemini API call |
| Delay between batches | 2 seconds | Respects Gemini rate limits |
| Delay between WooCommerce updates | 0.5-1 second | Per product update |
| Request timeout | 60 seconds | Increased for batch responses |
| Max retries | 3 | Per failed request |

### API Call Efficiency

| Products | Without Batching | With Batching (5/batch) |
|----------|------------------|-------------------------|
| 1,000 | 1,000 API calls | 200 API calls |
| 10,000 | 10,000 API calls | 2,000 API calls |
| 40,000 | 40,000 API calls | 8,000 API calls |

These settings ensure safe operation within WooCommerce and Gemini API limits while maximizing efficiency.

## Error Handling

- **Network errors**: Automatic retry with exponential backoff
- **Gemini failures**: Logged and skipped, continues to next product
- **Update failures**: Logged and skipped, continues to next product
- **Keyboard interrupt (Ctrl+C)**: Graceful shutdown with summary

## Output Example

```
============================================================
WooCommerce SEO Automation - BATCH MODE
============================================================
[CONFIG] Gemini Model: gemini-2.0-flash
[CONFIG] Batch Size: 5 products per API call

[INFO] Fetching products page 1...
[INFO] Page 1/250 - Fetched 20 products
[SKIP] Already has SEO title - ID: 1234, SKU: SHIRT-001
[SKIP] Has focus keyword - ID: 1235, SKU: SHIRT-003
[SKIP] No SKU - ID: 1236, Name: Test Product

[BATCH] Processing batch of 5 products: [1237, 1238, 1239, 1240, 1241]
[BATCH] Gemini returned 5 results
  [SUCCESS] ID: 1237 | SEO: Classic Cotton T-Shirt - Soft Organic... | Focus: BrandName SHIRT-002
  [SUCCESS] ID: 1238 | SEO: Premium Polo Shirt - Business Casual... | Focus: BrandName POLO-001
  [SUCCESS] ID: 1239 | SEO: Siemens 6ES7214 PLC Module - Industri... | Focus: Siemens 6ES7214
  [SUCCESS] ID: 1240 | SEO: Allen Bradley 1756-L83E Controller... | Focus: Allen Bradley 1756-L83E
  [SUCCESS] ID: 1241 | SEO: Omron CJ2M-CPU33 Programmable Logic... | Focus: Omron CJ2M-CPU33
[DELAY] Waiting 2s before next batch...

============================================================
PROCESSING SUMMARY (BATCH MODE)
============================================================
Total products fetched:        500
Batches processed:             64

SKIPPED:
  - Already has SEO title:     100
  - Already has focus keyword: 50
  - No SKU:                    25

PROCESSED:
  - Successfully processed:    320
  - Failed to process:         5
    - Gemini failures:         3
    - WooCommerce failures:    2
============================================================
```

## Troubleshooting

### "Missing configuration" error
Ensure `.env` file exists and all values are filled in.

### "401 Unauthorized" from WooCommerce
- Verify Consumer Key and Secret are correct
- Ensure API key has Read/Write permissions
- Check if your site uses HTTPS (required for API)

### "429 Too Many Requests" from Gemini
Increase delay in `config.py`:
```python
UPDATE_DELAY_MIN = 10
UPDATE_DELAY_MAX = 15
```

### Products not updating
- Check product has a SKU
- Verify product doesn't already have `rank_math_title` set
- Verify product doesn't already have `rank_math_focus_keyword` set
- Run with `--dry-run` to see what would be processed

## Customization

### Modify AI Prompt
Edit `BATCH_PROMPT_TEMPLATE` in `gemini_client.py` to change content generation rules.

### Change Batch Size
Edit values in `config.py`:
```python
BATCH_SIZE = 5  # Products per Gemini API call (5-10 recommended)
GEMINI_BATCH_DELAY = 2  # Seconds between batch calls
```

### Change Rate Limits
Edit values in `config.py`:
```python
PRODUCTS_PER_PAGE = 20
UPDATE_DELAY_MIN = 2
UPDATE_DELAY_MAX = 4
```

### Change Gemini Model
Edit in `config.py`:
```python
GEMINI_MODEL = "gemini-2.0-flash"  # Latest free model
```

### Add Custom Meta Fields
Extend `build_update_payload()` in `woo_client.py` to include additional meta fields.

### Customize Brand Extraction
Modify `extract_brand_from_product()` in `gemini_client.py` to match your store's brand field structure.

## Rank Math Meta Keys

| Purpose | Meta Key |
|---------|----------|
| SEO Title | `rank_math_title` |
| Meta Description | `rank_math_description` |
| Focus Keyword | `rank_math_focus_keyword` |

## License

MIT License - Free for commercial and personal use.

