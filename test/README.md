# Test Folder

This folder contains test scripts for testing the scraper functionality.

## Files

- `test_model_scraper.py` - Test script for testing a single model scraping

## Usage

### Run the test script:

```bash
python test/test_model_scraper.py
```

Then enter:
1. The model URL when prompted
2. Number of parts to scrape (optional - press Enter to scrape all)

### Or provide both as command line arguments:

```bash
python test/test_model_scraper.py "https://www.partstown.com/trane/MODEL_NAME/parts" 5
```

This will scrape only the first 5 parts of the model.

### Examples:

```bash
# Scrape all parts
python test/test_model_scraper.py "https://www.partstown.com/trane/MODEL_NAME/parts"

# Scrape first 10 parts
python test/test_model_scraper.py "https://www.partstown.com/trane/MODEL_NAME/parts" 10

# Interactive mode (will prompt for URL and number of parts)
python test/test_model_scraper.py
```

## What it does

The test script:
1. Uses the exact same logic as the main scraper (`PartstownModelsScraper`)
2. Extracts parts from the provided model URL
3. Optionally limits to first 'n' parts (if specified)
4. Scrapes each part's details (List Price, Quantity Available, Manufacturer, etc.)
5. Collects all PDF links for each part
6. Writes everything to `test_model.csv` in the test folder

## Output

- `test_model.csv` - CSV file with all scraped data (same format as main scraper)
- `test_output/` - Folder containing scraped parts (folders, PDFs, product_info.txt files)

## Notes

- This script uses the EXACT SAME logic as the main scraper code
- No modifications to the main codebase are made
- Useful for testing if the scraper correctly collects all parts and PDFs for a model

