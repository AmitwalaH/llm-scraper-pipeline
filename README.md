# 🤖 LLM-Enhanced Book Scraping Pipeline

An end-to-end data pipeline that scrapes book data, enriches it using an LLM via OpenRouter, and delivers clean structured datasets in CSV and JSON — directly mirroring the Mindrift AI Pilot workflow.

---

## 🚀 Features

- Scrapes book data (title, price, rating, availability) from books.toscrape.com
- Enriches each record using a free LLM via OpenRouter API (genre, audience, recommendation)
- Handles rate limiting with automatic retry and exponential backoff
- Gracefully handles empty/invalid LLM responses
- Computes a value score (rating/price ratio) for each book
- Exports clean enriched datasets to CSV and JSON

---

## 🛠️ Tech Stack

- **Python 3.x**
- **Requests + BeautifulSoup4** — scraping
- **OpenRouter API** — LLM enrichment (free tier)
- **Pandas** — data cleaning, validation, export
- **python-dotenv** — secure API key management

---

## ⚙️ Setup & Installation

**1. Clone the repository**
```bash
git clone https://github.com/AmitwalaH/llm-scraper-pipeline.git
cd llm-scraper-pipeline
```

**2. Create and activate virtual environment**
```bash
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux
```

**3. Install dependencies**
```bash
pip install -r requirements.txt
```

**4. Set up your OpenRouter API key**

Create a `.env` file in the root folder:
```
OPENROUTER_API_KEY=your_key_here
```

Get a free key at [openrouter.ai](https://openrouter.ai)

---

## ▶️ Usage
```bash
python scraper.py
```

---

## 📊 Sample Output

| title | price | rating | genre | audience | value_score |
|---|---|---|---|---|---|
| The Boys in the Boat | 22.60 | 4 | Non-Fiction | Adults | 1.77 |
| Sapiens | 54.23 | 5 | History | Adults | 0.92 |
| A Light in the Attic | 51.77 | 3 | Children | All Ages | 0.58 |

---

## 🔄 Pipeline Architecture
```
Scrape (BeautifulSoup)
        ↓
Enrich (OpenRouter LLM)
        ↓
Validate + Clean (Pandas)
        ↓
Export (CSV + JSON)
```

---

## 🧹 Data Processing

- Drops records where LLM enrichment failed
- Normalizes genre and audience to Title Case
- Computes `value_score = (rating / price) × 10`
- Sorts by value score descending
- Handles rate limits with automatic retry (25s / 50s / 75s backoff)

---

## 👤 Author

**Amit Wala**
[GitHub](https://github.com/AmitwalaH)