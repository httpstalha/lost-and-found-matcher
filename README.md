# Lost and Found Matcher

[![CI](https://github.com/httpstalha/lost-and-found-matcher/actions/workflows/ci.yml/badge.svg)](https://github.com/httpstalha/lost-and-found-matcher/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Every university campus, bus terminal and office in Pakistan has the same
quiet problem: a drawer (or a WhatsApp group) full of found wallets, phones,
keys and bags, and owners who never find out their item was handed in.
Descriptions do not match word for word either — one person writes *"mera
kala batwa gum ho gaya"*, the finder writes *"black wallet found near
cafeteria"*. **Lost and Found Matcher** compares lost and found reports the
way a good desk officer would: by what the item is, what it looks like,
where it changed hands, and when — then explains every match in plain
reasons staff can trust.

## Features

- **TF-IDF text matching from scratch** — pure Python, no scikit-learn, no
  numpy. Tokenisation understands English and Roman Urdu together:
  stopwords in both languages are dropped and synonyms are unified
  (`batwa`/`purse` → `wallet`, `phone` → `mobile`, `kala` → `black`,
  `chabiyan` → `keys`, `CNIC` → `id`, and more), so a Roman Urdu loss
  report matches an English found report.
- **Six-signal scoring** — text similarity, category, colour (Roman Urdu
  colour names included), brand, location proximity (same place, or nearby
  places in the same campus/terminal/office zone) and date closeness. An
  item found *before* it was reported lost cannot match on date.
- **Confidence bands with reasons** — every match is labelled **strong**,
  **possible** or **weak**, with human-readable reasons such as
  "same colour (black)", "same place (cafeteria)", "found within two days
  of the loss".
- **Claim verification** — the finder sets a secret-detail question
  (*"Wallet ke andar kis bank ka card hai?"*). Only salted per-token hashes
  of the answer are stored, never the plain answer. Claimants get a few
  attempts; repeated wrong answers lock the claim for staff review. A
  verified claim issues a short handover code.
- **Duplicate detection** — when a report is added, near-identical open
  reports of the same kind are flagged so the same wallet is not entered
  three times.
- **Expiry** — open reports older than a configurable window (60 days by
  default) expire in a sweep, keeping the desk list honest.
- **Roman Urdu + English notifications** — ready-to-paste WhatsApp/SMS
  messages for a match, a verified claim, an expiry and a thank-you to the
  finder. The secret question is quoted; its answer never is. Phone numbers
  are masked in API responses.
- **Analytics** — match rate, top categories/locations/zones, median days
  to match, status breakdown and reports expiring soon.
- **CSV import/export** — bulk-load a desk register from CSV (bad rows are
  reported, not fatal) and export reports back out.
- **Three interfaces** — FastAPI service, Streamlit dashboard and a CLI,
  all over one pure-stdlib core that is fully unit-tested offline.

## How matching scores work

Each candidate pair gets six component scores between 0 and 1, combined
with fixed weights that sum to 1.0:

| Signal | Weight | How it is scored |
| --- | --- | --- |
| Text | 0.45 | TF-IDF cosine similarity of title + description (title counted twice), after Roman Urdu/English normalisation |
| Category | 0.15 | Same category = 1.0, one side `other` = 0.4, different = 0 |
| Colour | 0.10 | Same normalised colour = 1.0 (`kala` = `black`), unknown = 0.5, different = 0 |
| Brand | 0.10 | Same brand = 1.0, unknown = 0.5, otherwise token overlap |
| Location | 0.10 | Same place = 1.0, same zone (e.g. library ↔ cafeteria) = 0.6, unknown = 0.5, far apart = 0.1 |
| Date | 0.10 | Found same day = 1.0, decaying over 60 days; found before the loss = 0 |

Bands: **strong** ≥ 0.70, **possible** ≥ 0.45, **weak** ≥ 0.25. Staff see
the band, the percentage, every component and the reasons — no black box.

## Quick start

```bash
pip install -r requirements.txt
pip install -e .

# Sample dataset end to end: matches, notifications and analytics
lost-and-found-matcher demo

# Match your own registers (see data/sample_lost.csv for the format)
lost-and-found-matcher match \
  --lost data/sample_lost.csv \
  --found data/sample_found.csv

# Desk analytics and CSV export
lost-and-found-matcher analytics
lost-and-found-matcher export --output reports.csv
```

Example output (trimmed):

```text
{
  "lost_id": "L001",
  "lost": "Black leather wallet",
  "top_match": {
    "found_id": "F001",
    "score": 0.8607,
    "band": "strong",
    "reasons": ["descriptions are very similar", "same category (wallet)",
                "same colour (black)", "same place (cafeteria)",
                "found within two days of the loss"]
  }
}
Assalam o Alaikum Ahmed Raza, khushkhabri hai!
Aap ki gumshuda cheez (Black leather wallet) ka bohat mazboot match mil gaya hai (86%).
Isi jaisi cheez (Black wallet found) cafeteria par jama karwayi gayi hai.
Cheez lene ke liye desk par is sawal ka jawab dena hoga: "Wallet ke andar kis bank ka card hai?"
Aate waqt apna student/office ID card zaroor le aayein.
```

## API

```bash
uvicorn lostfound.api:app --reload
```

| Endpoint | Description |
| --- | --- |
| `GET /health` | Service status and report count |
| `GET /reports?kind=&status=` | List reports (phone masked, no secret hashes) |
| `POST /reports` | Add a lost/found report; returns possible duplicates |
| `GET /reports/{id}` | One report |
| `PATCH /reports/{id}/status` | Update status (open/matched/claimed/expired/closed) |
| `POST /match` | Ranked matches for a lost report, with notifications |
| `POST /claims/verify` | Answer the secret question; issues a claim code |
| `POST /expire` | Expire stale open reports |
| `GET /analytics` | Match rate, top categories/locations, median days to match |

## Dashboard

```bash
streamlit run app.py
```

Browse ranked matches with reasons and ready-to-send notifications, add
reports, verify claims against the secret question, and see desk analytics.

## Docker

```bash
docker compose up --build
# API on http://localhost:8000, dashboard on http://localhost:8501
```

## Project structure

```text
src/lostfound/
  models.py     Report model, categories, location zones, expiry
  textnorm.py   English + Roman Urdu tokenising, stopwords, synonyms
  tfidf.py      TF-IDF vectoriser and cosine similarity, from scratch
  matcher.py    Six-signal scoring, bands, reasons, duplicate detection
  claims.py     Secret-question claim verification with lockout
  store.py      In-memory store, JSON persistence, expiry sweep
  analytics.py  Match rate, top categories/locations, median days to match
  messages.py   Roman Urdu + English notification messages
  dataio.py     CSV import/export with row-level error reporting
  sample.py     Labelled sample dataset with ground-truth pairs
  config.py     Environment settings (see .env.example)
  schemas.py    Pydantic API schemas
  api.py        FastAPI service
  cli.py        Command-line interface
app.py          Streamlit dashboard
data/           Sample lost/found CSV registers
eval/           Offline evaluation against labelled pairs
scripts/        Sample-data validation
tests/          Unit and API/CLI tests
```

## Testing and evaluation

```bash
python -m pytest -q
python eval/run_eval.py
python scripts/check_data.py
```

The evaluation ranks every found report against each lost report that has a
known true match in the sample dataset and reports top-1 match accuracy
plus precision/recall at the "possible" threshold.

## Limitations

- Storage is in-memory (with JSON save/load); a production desk should swap
  `ReportStore` for a database and add staff authentication.
- Matching is lexical, not semantic: a description with no shared or
  synonym-mapped words will score low on text even for the same item.
- Secret answers are stored as salted token hashes, which stops casual
  reading but not brute force of very short answers — keep questions
  specific and let staff make the final handover decision.
- Notifications are generated text only; sending them (WhatsApp/SMS) is
  left to the operator's own channel.
- Location zones cover common campus, terminal, office and market places;
  extend `ZONES` in `models.py` for your own site.

## License

MIT — see [LICENSE](LICENSE).
