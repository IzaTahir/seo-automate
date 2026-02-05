# WooCommerce SEO Automation with Google Gemini AI

Automated SEO content generation for WooCommerce products using Google Gemini AI (free tier). Updates product descriptions and Rank Math SEO metadata at scale.

## Features

- Reads products via WooCommerce REST API v3
- Generates SEO-optimized content using Gemini 1.5 Flash
- Updates full description, short description, SEO title, and meta description
- Integrates with Rank Math SEO plugin
- Handles 50,000+ products with pagination
- Smart filtering (skips products with existing SEO or missing SKU)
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

### Processing Logic

1. Fetches products in batches of 20 (pagination)
2. For each product, checks:
   - Has SKU? (skip if missing)
   - Has existing `rank_math_title`? (skip if present)
3. Sends product details to Gemini AI
4. Receives structured JSON with SEO content
5. Updates product via WooCommerce API
6. Waits 5-8 seconds before next product

### Generated Content

| Field | Specifications |
|-------|----------------|
| SEO Title | Max 60 characters |
| Meta Description | Max 155 characters |
| Short Description | 50-70 words |
| Full Description | 120-150 words |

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
    }
  ]
}
```

## Rate Limiting

| Setting | Value |
|---------|-------|
| Products per API page | 20 |
| Delay between updates | 5-8 seconds (random) |
| Request timeout | 30 seconds |
| Max retries | 3 |

These settings ensure safe operation within WooCommerce and Gemini API limits.

## Error Handling

- **Network errors**: Automatic retry with exponential backoff
- **Gemini failures**: Logged and skipped, continues to next product
- **Update failures**: Logged and skipped, continues to next product
- **Keyboard interrupt (Ctrl+C)**: Graceful shutdown with summary

## Output Example

```
============================================================
WooCommerce SEO Automation - Starting
============================================================
[INIT] Store URL: https://yourstore.com
[INIT] Gemini Model: gemini-1.5-flash

[INFO] Fetching products page 1...
[INFO] Page 1/250 - Fetched 20 products
[SKIP] Already has SEO title (ID: 1234, SKU: SHIRT-001)
[SKIP] No SKU (ID: 1235, Name: Test Product)
[PROCESS] Generating content for: Classic Cotton T-Shirt (SKU: SHIRT-002)
[SUCCESS] Updated product ID: 1236
  - SEO Title: Classic Cotton T-Shirt - Soft Organic Comfort...
[DELAY] Waiting 6.3 seconds before next product...

============================================================
PROCESSING SUMMARY
============================================================
Total products fetched:     500
Skipped (already has SEO):  150
Skipped (no SKU):           25
Successfully processed:     320
Failed to process:          5
  - Gemini failures:        3
  - Update failures:        2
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
- Run with `--dry-run` to see what would be processed

## Customization

### Modify AI Prompt
Edit `PROMPT_TEMPLATE` in `gemini_client.py` to change content generation rules.

### Change Rate Limits
Edit values in `config.py`:
```python
PRODUCTS_PER_PAGE = 20
UPDATE_DELAY_MIN = 5
UPDATE_DELAY_MAX = 8
```

### Add Custom Meta Fields
Extend `build_update_payload()` in `woo_client.py` to include additional meta fields.

## License

MIT License - Free for commercial and personal use.

