# Quick Start Guide

Get up and running with the Partstown Trane Models Scraper in 3 steps!

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

**Requirements:**
- Python 3.7+
- Google Chrome browser (must be installed before running)

## Step 2: Run the Scraper

### Option A: Run directly (recommended for first time)

```bash
python scraper_models.py
```

This will:
- Ask you to choose PDF extraction mode
- Start scraping all Trane models
- Save everything to `trane_models_fixed/` folder

### Option B: Use the example script

```bash
# Scrape all models
python example_usage.py

# Scrape a specific model
python example_usage.py specific
```

## Step 3: Check Results

After scraping, check the output folder:

```
trane_models_fixed/
├── {Model Name}/
│   ├── Models.txt          ← Model name + all parts links
│   └── {Part Name}/
│       ├── product_info.txt
│       └── manual_1.pdf
```

## What's Fixed?

This version fixes the following issues:

1. ✅ **Parts Detection**: Now correctly detects model pages that have both product info at top AND parts list below
2. ✅ **Pagination**: Handles multi-page parts listings correctly
3. ✅ **Models.txt Format**: Simplified to show only model name and parts links

## Troubleshooting

**Problem**: "ChromeDriver not found"  
**Solution**: Make sure Google Chrome is installed. The script will auto-download ChromeDriver.

**Problem**: "No models found"  
**Solution**: Check your internet connection and verify the URL is accessible.

**Problem**: Browser doesn't open  
**Solution**: On macOS, ensure Chrome is in `/Applications/Google Chrome.app/`

## Need More Help?

See `README.md` for detailed documentation and advanced usage examples.

