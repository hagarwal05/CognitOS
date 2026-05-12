<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-3776ab?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/React-18-61dafb?style=for-the-badge&logo=react&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-0.100+-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/Sherlock-OSINT-ff6b6b?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Maigret-OSINT-a855f7?style=for-the-badge" />
</p>

<h1 align="center">🧠 CognitOS — Identity Nexus</h1>
<h3 align="center">Cross-Identity Correlation Engine for OSINT Intelligence</h3>

<p align="center">
  <em>Enter multiple usernames → Discover which online profiles belong to the same person</em>
</p>

---

## 🎯 What is CognitOS?

**CognitOS Identity Nexus** is an OSINT (Open-Source Intelligence) web application that takes multiple usernames, scans hundreds of online platforms using [Sherlock](https://github.com/sherlock-project/sherlock) and [Maigret](https://github.com/soxoj/maigret), and uses a **hybrid AI + algorithmic engine** to determine which profiles across different usernames likely belong to the **same real person**.

> **Novel Feature:** Unlike Sherlock or Maigret alone (which only find profiles for a single username), CognitOS performs **cross-identity correlation** — comparing metadata from individual profiles across different usernames to detect linked identities.

### Example Use Case

You suspect `agarwal05` and `hagarwal05` might be the same person. CognitOS will:

1. Scan 300+ platforms for both usernames using Sherlock & Maigret
2. Extract metadata from each discovered profile (fullname, bio, avatar, location, creation date, linked accounts)
3. Compare profiles **across usernames** at the individual profile level
4. Produce an AI-enhanced intelligence report explaining which specific profiles are linked and why

---

## 📸 Screenshots

### Landing Page
<p align="center">
  <img src="osint_correlator/docs/landing_page.png" width="900" alt="CognitOS Landing Page" />
</p>

### Intelligence Summary & Analysis
<p align="center">
  <img src="osint_correlator/docs/intelligence_summary.png" width="900" alt="AI Intelligence Summary" />
</p>

### Identity Clusters & Profile-Level Matching
<p align="center">
  <img src="osint_correlator/docs/cluster_analysis.png" width="900" alt="Identity Clusters with Profile Matches" />
</p>

---

## 🏗️ System Architecture

```mermaid
graph TB
    subgraph Frontend["🖥️ Frontend (React + Vite)"]
        UI[Investigation Panel]
        NG[Network Graph]
        CC[Identity Clusters]
        EP[Evidence Panel]
    end

    subgraph Backend["⚙️ Backend (FastAPI)"]
        API[REST API Layer]
        OR[OSINT Runner]
        CE[Correlation Engine]
        LLM[LLM Correlator]
    end

    subgraph OSINT["🔍 OSINT Tools"]
        SH[Sherlock CLI]
        MG[Maigret CLI]
    end

    subgraph Providers["🤖 LLM Providers"]
        GR[Groq]
        GM[Google Gemini]
        OPR[OpenRouter]
        OAI[OpenAI]
    end

    UI -->|POST /api/analyze| API
    API --> OR
    OR -->|subprocess| SH
    OR -->|subprocess| MG
    SH -->|found profiles| OR
    MG -->|profiles + metadata| OR
    OR --> CE
    CE -->|profile-level scores| LLM
    LLM -->|narrative + clusters| API
    LLM --> GR
    LLM --> GM
    LLM --> OPR
    LLM --> OAI
    API -->|JSON response| UI
    UI --> NG
    UI --> CC
    CC --> EP
```

### Pipeline Flow

```
 Usernames Input          OSINT Scanning            Metadata Extraction
┌──────────────┐     ┌─────────────────────┐     ┌───────────────────────┐
│ johndoe123   │────▶│ Sherlock (300+ sites)│────▶│ fullname, bio, avatar │
│ jdoe_dev     │     │ Maigret (2500 sites) │     │ location, created_at  │
│ xgamer_wolf  │     │ Concurrent execution │     │ cross-links, tags     │
└──────────────┘     └─────────────────────┘     └───────────┬───────────┘
                                                              │
                     ┌────────────────────────────────────────┘
                     ▼
              Profile-Level Correlation Engine
        ┌──────────────────────────────────────────┐
        │ Compare johndoe123@GitHub metadata       │
        │        vs jdoe_dev@YouTube metadata      │
        │                                          │
        │ Signals:                                 │
        │  ✅ Same Gravatar hash → same email      │
        │  ✅ Cross-linked username                │
        │  ✅ Matching fullname                    │
        │  ✅ Same location                        │
        │  ⚠️  Same platform → NEGATIVE signal     │
        └──────────────┬───────────────────────────┘
                       │
                       ▼
              ┌────────────────────┐
              │   LLM Analysis     │
              │  (Groq / Gemini /  │
              │   OpenRouter)      │
              └────────┬───────────┘
                       │
                       ▼
              ┌────────────────────┐
              │ Identity Clusters  │
              │ Confidence Scores  │
              │ Evidence Narrative │
              └────────────────────┘
```

---

## ⚡ Quick Start

### Prerequisites

| Requirement | Version | Purpose |
|---|---|---|
| **Python** | 3.10+ | Backend server |
| **Node.js** | 18+ | Frontend build |
| **pip** | Latest | Python packages |
| **Sherlock** | Latest | Username scanning |
| **Maigret** | Latest | Deep metadata extraction |

### 1. Clone the Repository

```bash
git clone https://github.com/hagarwal05/CognitOS.git
cd CognitOS
```

### 2. Install OSINT Tools

```bash
# Install Sherlock
pip install sherlock-project

# Install Maigret
pip install maigret
```

Verify both are accessible:

```bash
sherlock --version
maigret --version
```

### 3. Set Up the Backend

```bash
cd osint_correlator/backend

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate      # macOS/Linux
# venv\Scripts\activate       # Windows

# Install dependencies
pip install fastapi uvicorn requests

# Start the backend server
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`.

### 4. Set Up the Frontend

```bash
# In a new terminal
cd osint_correlator/frontend

# Install dependencies
npm install

# Start the dev server
npm run dev
```

The UI will be available at `http://localhost:5173`.

### 5. Try the Demo

Open `http://localhost:5173` and click **⚡ Instant Demo** — no OSINT tools or API keys needed. This shows pre-computed results with the full analysis pipeline.

---

## 🔧 Configuration & Settings

### Investigation Parameters

| Setting | Default | Description |
|---|---|---|
| **Target Usernames** | — | Up to 5 usernames, one per line or comma-separated |
| **LLM Provider** | Google Gemini | Choose between Gemini, Groq, OpenRouter, or OpenAI |
| **API Key** | *(optional)* | Required for AI-enhanced analysis; algorithmic analysis works without it |
| **Max Sites per Username** | 50 | Limits the number of platforms scanned per username (higher = slower but more thorough) |

### LLM Provider Options

| Provider | API Key Format | Free Tier | Default Model |
|---|---|---|---|
| **Google Gemini** | `AIzaSy...` | ✅ Yes (rate limited) | `gemini-2.0-flash-lite` |
| **Groq** | `gsk_...` | ✅ Yes (generous) | `llama-3.3-70b-versatile` |
| **OpenRouter** | `sk-or-...` | ✅ Free models available | `meta-llama/llama-3.3-70b` |
| **OpenAI** | `sk-...` | ❌ Paid | `gpt-4o-mini` |

> 💡 **Recommendation**: [Groq](https://console.groq.com) offers the best free tier with fast inference and generous rate limits.

### Correlation Engine Signals

The algorithmic engine compares profiles using these signals, ranked by strength:

| Signal | Weight | Description |
|---|---|---|
| 🔗 **Gravatar Email Hash** | Very Strong | Same email hash = same email address = same person |
| 🔗 **Cross-Linked Username** | Very Strong | Profile A explicitly links to username B |
| 🖼️ **Same Avatar URL** | Very Strong | Identical profile picture across platforms |
| 📧 **Email Hash Match** | Very Strong | Same gravatar MD5 hash in metadata |
| 👤 **Fullname Match** | Strong | Exact or fuzzy name match (handles "John Doe" ↔ "J. Doe") |
| 📝 **Bio Similarity** | Medium | Shared keywords in profile descriptions |
| 📍 **Location Match** | Medium | Same city/country/region |
| 📅 **Creation Date** | Weak | Accounts created within 1-3 years |
| 🏷️ **Shared Tags** | Weak | Similar interest tags (gaming, coding, etc.) |
| ⚠️ **Platform Overlap** | **Negative** | Same platform for different usernames = likely different people |

> **Conditional Override**: If a strong identity signal (gravatar hash, cross-link) exists between two profiles on the **same platform**, the platform overlap penalty is eliminated — because the identity evidence is stronger.

---

## 🧩 Project Structure

```
CognitOS/
├── osint_correlator/
│   ├── backend/
│   │   ├── main.py                          # FastAPI app, API routes, demo data
│   │   ├── services/
│   │   │   ├── osint_runner.py              # Sherlock & Maigret orchestration
│   │   │   ├── correlation_engine.py        # Profile-level correlation algorithm
│   │   │   └── llm_correlator.py            # Multi-provider LLM integration
│   │   └── reports/                         # Cached Maigret JSON reports
│   │
│   ├── frontend/
│   │   ├── src/
│   │   │   ├── App.jsx                      # Main React application
│   │   │   ├── index.css                    # Glassmorphism dark theme
│   │   │   └── components/
│   │   │       ├── NetworkGraph.jsx         # D3-based force network visualization
│   │   │       ├── ClusterCard.jsx          # Identity cluster display cards
│   │   │       └── EvidencePanel.jsx        # Profile-level evidence slide-out
│   │   └── package.json
│   │
│   └── docs/                                # Screenshots for README
│
├── sherlock/                                # Sherlock OSINT tool
├── maigret/                                 # Maigret OSINT tool
└── README.md
```

---

## 🔌 API Reference

### `POST /api/analyze`

Launch a full OSINT investigation.

```json
{
  "usernames": ["username1", "username2"],
  "api_key": "your-llm-api-key",
  "llm_provider": "groq",
  "max_sites": 50
}
```

**Response:**

```json
{
  "task_id": "uuid",
  "profiles_by_username": {
    "username1": [
      {
        "platform": "GitHub",
        "url": "https://github.com/username1",
        "source": "maigret",
        "metadata": {
          "fullname": "John Doe",
          "bio": "Software engineer",
          "image": "https://...",
          "location": "New York",
          "created_at": "2020-03-15",
          "other_usernames": {"username2": "linked"}
        }
      }
    ]
  },
  "algorithmic_analysis": {
    "pairs": [...],
    "clusters": [...]
  },
  "llm_analysis": {
    "narrative": "...",
    "clusters": [...],
    "enhanced_pairs": [...]
  }
}
```

### `GET /api/demo`

Returns pre-computed demo results (no OSINT tools needed).

### `POST /api/stop`

Cancel a running investigation.

```json
{
  "task_id": "uuid-of-running-task"
}
```

---

## 🧠 How the Correlation Engine Works

### 1. Profile-Level Comparison (Not Username-Level)

The engine does **NOT** compare usernames lexically. Instead, it compares **individual profile metadata** across usernames:

```
❌ Old approach:  "johndoe123" vs "jdoe_dev" → edit distance
✅ New approach:  johndoe123@GitHub metadata vs jdoe_dev@YouTube metadata
```

### 2. Signal Extraction

For each profile pair (from different usernames), the engine extracts and scores:

```python
compare_two_profiles(profile_a, profile_b)
# → Returns: {score: 0.95, signals: {cross_linked: 1.0}, evidence: [...]}
```

### 3. Deduplication

Cross-links can fire N times (once per target profile). The engine deduplicates by evidence fingerprint, keeping only the strongest match per unique signal set.

### 4. Aggregation & Clustering

Profile-pair scores are aggregated into pairwise username scores using weighted averaging (strongest match weighted 50%). A union-find algorithm clusters usernames with scores above the threshold (25%).

### 5. LLM Enhancement

All profiles with all metadata are sent to the selected LLM provider, which produces:
- A narrative intelligence summary citing specific profile matches
- Refined cluster assignments with forensic reasoning
- Per-pair confidence scores with evidence

---

## ⚙️ Technical Specifications

| Component | Technology | Notes |
|---|---|---|
| **Frontend** | React 18, Vite 5, D3.js | Glassmorphism dark theme, responsive |
| **Backend** | FastAPI, Uvicorn | Hot-reload, async request handling |
| **OSINT** | Sherlock, Maigret | Concurrent subprocess execution |
| **Correlation** | Custom Python engine | 8 profile-level signals, conditional penalties |
| **LLM** | OpenAI-compatible HTTP API | Supports 4 providers, retry with backoff |
| **Visualization** | D3.js force-directed graph | Interactive, physics-based node layout |
| **Styling** | Vanilla CSS | Custom design tokens, glassmorphism |

### Performance

| Metric | Value |
|---|---|
| Demo mode response time | < 100ms |
| Full scan (2 usernames, 50 sites each) | 30-60 seconds |
| Profile comparison complexity | O(n × m) per username pair |
| LLM inference | 2-8 seconds (depends on provider) |

---

## ⚠️ Disclaimer

This tool is designed for **authorized security research, academic study, and legitimate OSINT investigations** only. Always comply with applicable laws, terms of service, and ethical guidelines when conducting open-source intelligence gathering. The developers are not responsible for misuse of this tool.

---

## 📄 License

This project is for educational and research purposes.

---

<p align="center">
  Built with 🧠 by the CognitOS Team
</p>
