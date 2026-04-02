# ⬡ TalentScout — AI-Powered JD Candidate Sourcing

> Upload a Job Description → AI parses requirements → Instantly surface matched candidate profiles → Export to Excel

---

## 📁 Project Structure

```
talent-scout/
├── main.py                    # FastAPI app entry point
├── requirements.txt           # Python dependencies
├── vercel.json                # Vercel deployment config
├── .env.example               # Environment variables template
├── .gitignore
│
├── api/
│   ├── __init__.py
│   └── routes.py              # API endpoints
│
├── models/
│   ├── __init__.py
│   └── schemas.py             # Pydantic data models
│
├── utils/
│   ├── __init__.py
│   ├── jd_parser.py           # JD text extraction + NLP parsing
│   ├── candidate_engine.py    # Candidate search/generation engine
│   └── export_handler.py      # Excel + CSV export
│
├── templates/
│   └── index.html             # Main UI (Jinja2)
│
└── static/
    ├── css/
    │   └── main.css           # Design system + styles
    └── js/
        └── main.js            # Frontend application logic
```

---

## 🚀 Quick Start (Local)

### 1. Clone & Setup

```bash
git clone https://github.com/yourusername/talent-scout.git
cd talent-scout

# Create virtual environment
python -m venv venv
source venv/bin/activate        # macOS/Linux
# OR
venv\Scripts\activate           # Windows
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env with your API keys (optional for basic mode)
```

### 4. Run Locally

```bash
uvicorn main:app --reload --port 8000
```

Open: http://localhost:8000

### 5. API Documentation

- Swagger UI: http://localhost:8000/api/docs
- ReDoc: http://localhost:8000/api/redoc

---

## 🌐 Deploy to Vercel

### Prerequisites
- [Vercel account](https://vercel.com) (free)
- [Vercel CLI](https://vercel.com/cli): `npm i -g vercel`

### Step 1: GitHub Upload

```bash
# Initialize git
git init
git add .
git commit -m "feat: initial TalentScout setup"

# Create repo on GitHub, then:
git remote add origin https://github.com/yourusername/talent-scout.git
git branch -M main
git push -u origin main
```

### Step 2: Deploy

**Option A — Via CLI:**
```bash
vercel login
vercel --prod
```

**Option B — Via Dashboard:**
1. Go to [vercel.com/new](https://vercel.com/new)
2. Import your GitHub repository
3. Framework: Other
4. Root directory: `./`
5. Click Deploy

### Step 3: Environment Variables

In Vercel Dashboard → Project → Settings → Environment Variables:

| Key | Value |
|-----|-------|
| `ENV` | `production` |
| `PROXYCURL_API_KEY` | *(your key, optional)* |
| `APOLLO_API_KEY` | *(your key, optional)* |

### Step 4: Verify

Your app will be live at: `https://talent-scout-xxx.vercel.app`

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/analyze-jd` | Upload & analyze JD file |
| `GET` | `/api/search-candidates` | Fetch candidate batch |
| `GET` | `/api/export` | Download Excel/CSV |
| `GET` | `/api/session/{id}` | Get session state |
| `DELETE` | `/api/session/{id}` | Clear session |
| `GET` | `/health` | Health check |

---

## 🔗 Connecting Real LinkedIn Data

The app ships with an intelligent **synthetic data engine** for demo/testing. To source real LinkedIn profiles, integrate one of these APIs in `utils/candidate_engine.py`:

### Option 1: Proxycurl (Recommended)
```python
# https://nubela.co/proxycurl — $49/mo, 500 credits
import requests

headers = {"Authorization": f"Bearer {os.getenv('PROXYCURL_API_KEY')}"}
response = requests.get(
    "https://nubela.co/proxycurl/api/linkedin/profile/search",
    headers=headers,
    params={
        "keywords": " ".join(analysis.skills[:5]),
        "location": analysis.location,
        "page_size": 50
    }
)
profiles = response.json().get("results", [])
```

### Option 2: Apollo.io
```python
# https://www.apollo.io — Free tier available
response = requests.post(
    "https://api.apollo.io/v1/mixed_people/search",
    headers={"X-Api-Key": os.getenv("APOLLO_API_KEY")},
    json={
        "q_keywords": analysis.job_title,
        "person_titles": [analysis.job_title],
        "person_locations": [analysis.location],
        "page": page + 1,
        "per_page": batch_size
    }
)
```

### Option 3: Google X-Ray via SerpAPI
```python
# Search: site:linkedin.com/in/ "Software Engineer" "Python" "Bangalore"
from serpapi import GoogleSearch
search = GoogleSearch({
    "q": f'site:linkedin.com/in/ "{analysis.job_title}" "{" ".join(analysis.skills[:3])}"',
    "api_key": os.getenv("SERPAPI_KEY"),
    "num": 100
})
```

---

## 📈 Scaling Beyond 500 Profiles

### Architecture for 10,000+ Profiles

1. **Background Jobs** — Use Celery + Redis for async batch fetching
2. **Database** — Store all profiles in PostgreSQL (Supabase free tier)
3. **Caching** — Cache identical JD searches for 24h with Redis
4. **Rate Limiting** — Rotate API keys, add delays between requests
5. **Queue** — RabbitMQ or Redis Queue for batch processing

### Database Schema (PostgreSQL)

```sql
CREATE TABLE candidates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID,
    full_name TEXT,
    email TEXT UNIQUE,
    linkedin_url TEXT UNIQUE,
    phone TEXT,
    skills TEXT[],
    experience_years INT,
    current_company TEXT,
    location TEXT,
    education TEXT,
    match_score INT,
    headline TEXT,
    summary TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    raw_data JSONB
);

CREATE INDEX idx_candidates_email ON candidates(email);
CREATE INDEX idx_candidates_linkedin ON candidates(linkedin_url);
CREATE INDEX idx_candidates_session ON candidates(session_id);
```

---

## 🚫 Avoiding Duplicate Candidates

The app uses **URL-based deduplication** in memory. For production:

```python
# In candidate_engine.py
seen_urls = set()

def deduplicate(candidates):
    unique = []
    for c in candidates:
        key = c["linkedin_url"].lower().strip("/")
        if key not in seen_urls:
            seen_urls.add(key)
            unique.append(c)
    return unique
```

For database-level dedup, use `INSERT ... ON CONFLICT DO NOTHING` with PostgreSQL.

---

## 🗄️ Best Database Options

| Database | Use Case | Free Tier | Recommended |
|----------|----------|-----------|-------------|
| **Supabase** (PostgreSQL) | Full production | 500MB | ✅ Best for most |
| **PlanetScale** (MySQL) | High scale | 5GB | ✅ Great scale |
| **MongoDB Atlas** | Flexible schema | 512MB | Good for raw profiles |
| **Redis** (Upstash) | Session caching | 10K req/day | ✅ For sessions |
| **SQLite** | Local dev only | — | Dev only |

---

## ✅ Production Deployment Checklist

- [ ] Set `ENV=production` in Vercel env vars
- [ ] Replace in-memory sessions with Redis (Upstash)
- [ ] Connect real candidate data API (Proxycurl/Apollo)
- [ ] Set up PostgreSQL for persistent storage
- [ ] Add rate limiting middleware
- [ ] Configure CORS for your domain
- [ ] Set up error monitoring (Sentry)
- [ ] Add request logging
- [ ] Enable HTTPS (automatic on Vercel)
- [ ] Set up custom domain
- [ ] Add authentication (if needed)
- [ ] Monitor API costs and usage

---

## 🛠 Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI (Python) |
| Frontend | Vanilla HTML/CSS/JS |
| Templates | Jinja2 |
| JD Parsing | Custom NLP + RegEx |
| Export | Pandas + OpenPyXL |
| Deployment | Vercel |
| Sessions | In-memory (→ Redis in prod) |

---

## 📄 License

MIT — Free to use and modify.
