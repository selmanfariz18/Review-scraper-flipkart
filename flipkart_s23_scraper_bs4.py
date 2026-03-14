from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import pandas as pd
import time
import random

# ── Configuration ──────────────────────────────────────────────────────────────
BASE_URL = (
    "https://www.flipkart.com/samsung-galaxy-s23-5g-phantom-black-256-gb/"
    "product-reviews/itm347e695feffe7"
    "?pid=MOBGMFFXPNSHBGRC&lid=LSTMOBGMFFXPNSHBGRCRHUPXG&marketplace=FLIPKART"
)
TARGET_REVIEWS = 500          # stop once we hit this many
MAX_PAGES      = 700          # hard upper limit
MIN_SLEEP      = 4            # min seconds between pages
MAX_SLEEP      = 7            # max seconds between pages (randomised)
OUTPUT_FILE    = "samsung_s23_flipkart_reviews_BS4.csv"

# ── Rotate user-agents to avoid bot detection ──────────────────────────────────
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) Gecko/20100101 Firefox/123.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_3) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
]

# ── Helper: fetch fully rendered HTML via Playwright ──────────────────────────
def get_html(page, url, retries=3):
    for attempt in range(1, retries + 1):
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_selector("div[style*='cursor:pointer']", timeout=15000)
            time.sleep(random.uniform(MIN_SLEEP, MAX_SLEEP))  # randomised delay
            return page.content()
        except Exception:
            print(f"    Retry {attempt}/{retries}...")
            time.sleep(5)
    return None

# ── Helper: parse reviews from HTML using BeautifulSoup ───────────────────────
def parse_reviews(html):
    soup = BeautifulSoup(html, 'html.parser')
    rating_list, review_list = [], []

    # Strategy 1: inline-style blocks (original approach)
    all_divs = soup.find_all('div', style=True)
    rev_box = [
        d for d in all_divs
        if 'padding-left:16px' in d.get('style', '')
        and 'padding-top:16px' in d.get('style', '')
        and 'padding-bottom:16px' in d.get('style', '')
    ]

    for box in rev_box:
        # Rating: div[dir='auto'] with float 1-5
        rating = None
        for d in box.find_all('div', attrs={'dir': 'auto'}):
            t = d.get_text(strip=True)
            try:
                v = float(t)
                if 1.0 <= v <= 5.0 and len(t) <= 3:
                    rating = t
                    break
            except ValueError:
                continue

        # Review body: longest text in cursor:pointer div
        clickable = box.find('div', style=lambda s: s and 'cursor:pointer' in s)
        if not clickable:
            continue

        body = ""
        for s in clickable.find_all(['span', 'div'], attrs={'dir': 'auto'}):
            txt = s.get_text(strip=True)
            if len(txt) > len(body):
                body = txt

        if rating and len(body) >= 20:
            rating_list.append(rating)
            review_list.append(body)

    # Strategy 2: fallback — scrape ALL dir='auto' text blocks if Strategy 1 got < 5
    if len(rating_list) < 5:
        print("    ⚠ Falling back to broad selector...")
        for span in soup.find_all('span', attrs={'dir': 'auto'}):
            txt = span.get_text(strip=True)
            if len(txt) >= 50:          # long enough to be a review
                review_list.append(txt)
                rating_list.append("N/A")

    return rating_list, review_list

# ── Extract from all pages ─────────────────────────────────────────────────────
all_ratings, all_reviews = [], []
consecutive_failures = 0

with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=False,               # ← visible browser helps avoid detection
        args=["--no-sandbox", "--disable-dev-shm-usage"]
    )
    context = browser.new_context(
        user_agent=random.choice(USER_AGENTS),
        viewport={"width": 1280, "height": 900},
        locale="en-IN",               # Indian locale matches Flipkart's region
        timezone_id="Asia/Kolkata",
    )
    pw_page = context.new_page()

    # Block images/fonts to speed up loading
    pw_page.route("**/*.{png,jpg,jpeg,gif,svg,woff,woff2,ttf}", lambda route: route.abort())

    for page_num in range(1, MAX_PAGES + 1):
        url = f"{BASE_URL}&page={page_num}"
        print(f"Scraping page {page_num}...")

        html = get_html(pw_page, url)

        if html is None:
            consecutive_failures += 1
            print(f"  ⚠ Page {page_num}: failed. Consecutive failures: {consecutive_failures}")
            if consecutive_failures >= 3:
                print("  3 consecutive failures – stopping.")
                break
            # Rotate user-agent on failure
            context = browser.new_context(
                user_agent=random.choice(USER_AGENTS),
                viewport={"width": 1280, "height": 900},
                locale="en-IN",
                timezone_id="Asia/Kolkata",
            )
            pw_page = context.new_page()
            pw_page.route("**/*.{png,jpg,jpeg,gif,svg,woff,woff2,ttf}", lambda route: route.abort())
            continue

        consecutive_failures = 0  # reset on success

        ratings, reviews = parse_reviews(html)

        if not ratings:
            print(f"  No reviews parsed on page {page_num} – skipping.")
            continue

        # Preview first page
        if page_num == 1:
            print(f"  Sample rating : {ratings[0]}")
            print(f"  Sample review : {reviews[0][:80]}...")

        all_ratings.extend(ratings)
        all_reviews.extend(reviews)

        print(f"  → {len(ratings)} reviews (total so far: {len(all_ratings)})")

        # Stop once target reached
        if len(all_ratings) >= TARGET_REVIEWS:
            print(f"\n  ✅ Target of {TARGET_REVIEWS} reviews reached!")
            break

        # Extra long pause every 10 pages to avoid rate limiting
        if page_num % 10 == 0:
            pause = random.uniform(10, 15)
            print(f"  💤 Taking a {pause:.1f}s break after page {page_num}...")
            time.sleep(pause)

    browser.close()

# ── Save results ───────────────────────────────────────────────────────────────
df = pd.DataFrame({'Rating': all_ratings, 'Review': all_reviews})
df.drop_duplicates(subset='Review', inplace=True)
df.reset_index(drop=True, inplace=True)

separator = {'Rating': '-------------------------------------',
             'Review': '-------------------------------------'}
rows = []
for i, row in df.iterrows():
    if i > 0:
        rows.append(separator)
    rows.append({'Rating': row['Rating'], 'Review': row['Review']})

df_final = pd.DataFrame(rows, columns=['Rating', 'Review'])
df_final.to_csv(OUTPUT_FILE, index=False, encoding='utf-8-sig')

print(f"\nScraping completed!")
print(f"Total reviews scraped : {len(df)}")
print(f"Saved to              : {OUTPUT_FILE}")