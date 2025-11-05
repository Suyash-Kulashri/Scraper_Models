# Partstown Trane Models Scraper - Fixed Version

This is a fixed version of the Partstown Trane Models Scraper that correctly handles model pages with parts lists and generates simplified Models.txt files.

## Features

- ✅ Correctly detects model pages with parts lists (even when product info exists at the top)
- ✅ Handles pagination to extract all parts from multi-page listings
- ✅ Generates Models.txt files with MODEL NAME and all parts links
- ✅ Scrapes individual part details and PDFs
- ✅ Parallel processing support for faster scraping

## Requirements

- Python 3.7 or higher
- Google Chrome browser installed
- Internet connection

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Make sure Google Chrome is installed on your system:
   - macOS: Download from https://www.google.com/chrome/
   - Linux: `sudo apt-get install google-chrome-stable` (Ubuntu/Debian)
   - Windows: Download from https://www.google.com/chrome/

## Usage

### Basic Usage

```python
from scraper_models import PartstownModelsScraper

# Initialize scraper
scraper = PartstownModelsScraper(unique_pdfs=True)

# Run scraper on models page
url = "https://www.partstown.com/trane/parts#id=mdptabmodels"
scraper.run(url, max_workers=1)
```

### Run from Command Line

```python
python scraper_models.py
```

This will:
1. Ask you to choose PDF extraction mode (unique PDFs only or all PDFs)
2. Start scraping all Trane models
3. Create output in `trane_models_fixed/` directory

### Output Structure

```
trane_models_fixed/
├── {Model Name 1}/
│   ├── Models.txt          ← Model name and all parts links
│   ├── {Part Name 1}/
│   │   ├── product_info.txt
│   │   └── manual_1.pdf
│   ├── {Part Name 2}/
│   │   ├── product_info.txt
│   │   └── manual_1.pdf
│   └── ...
├── {Model Name 2}/
│   └── ...
```

### Models.txt Format

```
============================================================
MODEL NAME
============================================================
DHC092H3RHA01H7E1000600C10000D0000000000

============================================================
PARTS
============================================================
Part 1: Drain Pan, Evaporator, Condensate
  Link: https://www.partstown.com/trane/trnpan02916

Part 2: Ignitor Electrode with 57" Wire
  Link: https://www.partstown.com/trane/trnign00114

...
```

## Configuration Options

### PartstownModelsScraper Parameters

- `base_url` (default: "https://www.partstown.com"): Base URL for the website
- `unique_pdfs` (default: True): If True, removes duplicate PDFs. If False, keeps all PDFs.

### run() Parameters

- `url`: URL to the models listing page (default: "https://www.partstown.com/trane/parts#id=mdptabmodels")
- `max_workers` (default: 1): Number of parallel workers for processing models

## How It Works

### Two Scenarios Handled

1. **Single Product Page**: Model page with only one part (the page itself)
   - Extracts the single product from the page

2. **Parts Listing Page**: Model page with product info at top AND parts list below
   - Detects parts list first (even if product-info exists)
   - Extracts all parts with pagination support
   - Creates folder for each part with details and PDFs

### Key Fixes

- **Detection Logic**: Now checks for parts list FIRST before assuming single product
- **Pagination**: Correctly handles "Load More" buttons and multi-page listings
- **Models.txt**: Simplified format showing only model name and parts links

## Example: Scrape Specific Model

```python
from scraper_models import PartstownModelsScraper

scraper = PartstownModelsScraper(unique_pdfs=True)
scraper.init_driver()

model_name = "DHC092H3RHA01H7E1000600C10000D0000000000"
model_url = "https://www.partstown.com/trane/dhc092h3rha01h7e1000600c10000d0000000000/parts"

parts, model_details = scraper.extract_parts_from_model_page(model_name, model_url)

print(f"Found {len(parts)} parts")
for part in parts:
    print(f"- {part['name']}: {part['url']}")

scraper.driver.quit()
```

## Troubleshooting

### ChromeDriver Issues

If you see ChromeDriver errors:
- Make sure Google Chrome is installed
- The script uses `webdriver-manager` to automatically download ChromeDriver
- Try updating: `pip install --upgrade webdriver-manager`

### No Parts Found

- Check if the page structure has changed
- Verify the URL is correct
- Make sure popups are being handled (the script handles them automatically)

### Browser Not Opening

- Check Chrome installation path
- On macOS, ensure Chrome is in `/Applications/Google Chrome.app/`
- On Linux, ensure Chrome is in PATH

## Notes

- The scraper handles popups automatically (country selection, cookies, etc.)
- PDFs are downloaded with deduplication (unique PDFs only by default)
- Part details include: List Price, Quantity Available, Manufacturer, Manufacturer #, Units
- All scraped data is saved to text files and PDFs in organized folder structure

## License

This code is provided as-is for educational and personal use.

## Support

For issues or questions, please check:
1. Make sure all dependencies are installed
2. Verify Chrome browser is installed
3. Check your internet connection
4. Review the output for any error messages

