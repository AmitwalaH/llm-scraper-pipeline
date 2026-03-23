import requests
from bs4 import BeautifulSoup
import pandas as pd
import json
import time
import os
from dotenv import load_dotenv

load_dotenv()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

BASE_URL = "https://books.toscrape.com/catalogue/"
START_URL = "https://books.toscrape.com/catalogue/page-1.html"

# ─────────────────────────────────────────
# STEP 1: SCRAPE
# ─────────────────────────────────────────

def get_books_from_page(url):
    response = requests.get(url)
    response.encoding = "utf-8"
    soup = BeautifulSoup(response.text, "html.parser")
    books = []

    for book in soup.select("article.product_pod"):
        title = book.h3.a["title"]
        raw_price = book.select_one("p.price_color").text.strip()
        price = float(raw_price.encode("ascii", "ignore").decode().replace("£", "").strip())
        rating_map = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
        rating = rating_map.get(book.p["class"][1], 0)
        availability = book.select_one("p.availability").text.strip().lower()

        books.append({
            "title": title,
            "price": price,
            "rating": rating,
            "availability": availability
        })

    return books

def get_next_page(url):
    response = requests.get(url)
    response.encoding = "utf-8"
    soup = BeautifulSoup(response.text, "html.parser")
    next_btn = soup.select_one("li.next a")
    return BASE_URL + next_btn["href"] if next_btn else None

def scrape_books(max_pages=3):
    all_books = []
    url = START_URL
    page = 1

    while url and page <= max_pages:
        print(f"Scraping page {page}...")
        all_books.extend(get_books_from_page(url))
        url = get_next_page(url)
        page += 1
        time.sleep(1)

    print(f"Scraped {len(all_books)} books total")
    return all_books

# ─────────────────────────────────────────
# STEP 2: ENRICH WITH LLM
# ─────────────────────────────────────────

def enrich_with_llm(title, price, rating):
    prompt = f"""You are a book categorization assistant. Given a book title, price, and star rating, return ONLY a JSON object with these fields:
- "genre": one of [Fiction, Non-Fiction, Science, History, Self-Help, Children, Mystery, Fantasy, Romance, Biography]
- "audience": one of [Kids, Teens, Adults, All Ages]
- "recommendation": one sentence max on why someone should read this book

Book details:
Title: {title}
Price: £{price}
Rating: {rating}/5

Return ONLY valid JSON. No explanation, no markdown, no extra text."""

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }

    body = {
        "model": "openrouter/free",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 150,
        "temperature": 0.3
    }

    for attempt in range(3):  # retry up to 3 times
        try:
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=body,
                timeout=15
            )

            data = response.json()

            if response.status_code == 429:
                wait = 25 * (attempt + 1)  # 25s, 50s, 75s
                print(f"  Rate limited. Waiting {wait}s before retry...")
                time.sleep(wait)
                continue

            if "choices" not in data:
                print(f"  API Error: {data}")
                return {"genre": "Unknown", "audience": "Unknown", "recommendation": ""}

            content = data["choices"][0]["message"]["content"].strip()
            content = content.replace("```json", "").replace("```", "").strip()
            result = json.loads(content)

            return {
                "genre": result.get("genre", "Unknown"),
                "audience": result.get("audience", "Unknown"),
                "recommendation": result.get("recommendation", "")
            }

        except Exception as e:
            print(f"  Exception: {e}")
            return {"genre": "Unknown", "audience": "Unknown", "recommendation": ""}

    return {"genre": "Unknown", "audience": "Unknown", "recommendation": ""}

def enrich_all_books(books, limit=20):
    print(f"\nEnriching {limit} books with LLM...")
    enriched = []

    for i, book in enumerate(books[:limit]):
        print(f"  [{i+1}/{limit}] {book['title'][:50]}...")
        llm_data = enrich_with_llm(book["title"], book["price"], book["rating"])
        enriched.append({**book, **llm_data})
        time.sleep(20)  # stay well under rate limit

    return enriched

# ─────────────────────────────────────────
# STEP 3: VALIDATE + SAVE
# ─────────────────────────────────────────

def validate_and_save(books):
    df = pd.DataFrame(books)

    # drop rows where LLM failed
    df = df[df["genre"] != "Unknown"]

    # normalize text fields
    df["genre"] = df["genre"].str.strip().str.title()
    df["audience"] = df["audience"].str.strip().str.title()
    df["recommendation"] = df["recommendation"].str.strip()

    # add value score (rating / price ratio)
    df["value_score"] = (df["rating"] / df["price"] * 10).round(2)

    # sort by value score descending
    df = df.sort_values("value_score", ascending=False).reset_index(drop=True)

    print(f"\nFinal clean records: {len(df)}")

    df.to_csv("enriched_books.csv", index=False, encoding="utf-8-sig")
    print("Saved to enriched_books.csv")

    with open("enriched_books.json", "w", encoding="utf-8") as f:
        json.dump(df.to_dict(orient="records"), f, indent=2, ensure_ascii=False)
    print("Saved to enriched_books.json")

    return df

# ─────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────

if __name__ == "__main__":
    # Step 1: Scrape
    books = scrape_books(max_pages=3)

    # Step 2: Enrich with LLM
    enriched = enrich_all_books(books, limit=20)

    # Step 3: Validate and save
    df = validate_and_save(enriched)

    print("\nSample output:")
    print(df[["title", "price", "rating", "genre", "audience", "value_score"]].head(5).to_string(index=False))
    print("\nDone!")