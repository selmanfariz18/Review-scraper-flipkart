# 📱 Flipkart Review Scraper

A Python-based web scraper that collects product reviews from Flipkart using **Playwright** (for JavaScript rendering) and **BeautifulSoup** (for HTML parsing). Built and tested on the Samsung Galaxy S23 5G listing.

---

## ✨ Features

- Renders JavaScript-heavy Flipkart pages via a real Chromium browser
- Dual parsing strategy — inline-style selector with fallback to broad `dir='auto'` spans
- Randomised user-agent rotation to reduce bot-detection risk
- Configurable target review count and page limit
- Random sleep intervals + longer cooldown every 10 pages
- Blocks images/fonts for faster page loads
- Deduplicates reviews before saving
- Outputs a clean, separator-delimited CSV

---

## 🛠️ Requirements

- Python 3.8+
- Google Chrome / Chromium (installed automatically by Playwright)

### Install dependencies

```bash
pip install playwright beautifulsoup4 pandas
playwright install chromium
```

---

## 🚀 Usage

1. Clone the repo and navigate to the project folder:

```bash
git clone https://github.com/your-username/flipkart-review-scraper.git
cd flipkart-review-scraper
```

2. Open `scraper.py` and update the configuration block at the top:

```python
BASE_URL        = "https://www.flipkart.com/..."   # Flipkart product review URL
TARGET_REVIEWS  = 500     # Stop after collecting this many reviews
MAX_PAGES       = 700     # Hard page limit
MIN_SLEEP       = 4       # Minimum seconds between pages
MAX_SLEEP       = 7       # Maximum seconds between pages
OUTPUT_FILE     = "reviews.csv"
```

3. Run the scraper:

```bash
python scraper.py
```

The browser window will open visibly (headless mode is disabled intentionally to avoid bot detection). The CSV file will be saved in the same directory when complete.

---

## 📄 Output Format

The output CSV has two columns:

| Rating | Review |
|--------|--------|
| 4 | Great phone, very smooth performance... |
| ------------------------------------- | ------------------------------------- |
| 5 | Battery life is outstanding... |

Rows are separated by a dashed line for readability. The file is saved with **UTF-8 BOM** encoding for compatibility with Excel.

---

## ⚙️ How It Works

### 1. Page Rendering — Playwright
Flipkart loads review content dynamically via JavaScript. Playwright drives a real Chromium instance to fully render each page before extraction.

### 2. Parsing — BeautifulSoup

**Strategy 1 (primary):** Targets review containers identified by a specific combination of inline padding styles (`padding-left:16px`, `padding-top:16px`, `padding-bottom:16px`). Inside each container it extracts:
- **Rating** — the first `dir='auto'` div containing a float between 1.0 and 5.0
- **Review body** — the longest text found inside a `cursor:pointer` div

**Strategy 2 (fallback):** If fewer than 5 reviews are found with Strategy 1, the scraper falls back to collecting all `<span dir='auto'>` elements with 50+ characters.

### 3. Anti-Detection
- Randomised delay between requests (4–7 seconds, configurable)
- Extended 10–15 second pause every 10 pages
- User-agent rotation from a pool of 5 real browser strings
- Locale and timezone set to India (`en-IN`, `Asia/Kolkata`) to match Flipkart's region
- Images and fonts are blocked to reduce fingerprint surface

---

## ⚠️ Disclaimer

This project is for **educational and research purposes only**. Scraping websites may violate their Terms of Service. Always review a site's `robots.txt` and ToS before scraping. The author is not responsible for any misuse of this tool.

---

## 📁 Project Structure

```
flipkart-review-scraper/
├── flipkart_s23_scraper_bs4.py             # Main scraper script
├── README.md                               # This file
└── samsung_s23_flipkart_reviews_BS4.csv    # Output file (generated after running)
```

---

## 🤝 Contributing

Pull requests are welcome! If you find a broken selector (Flipkart frequently changes its HTML structure), please open an issue or submit a fix.
