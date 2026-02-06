# AI Operations Assistant

**Author:** Ujjwal Jain
**Email:** [ujjwal06092004@gmail.com](mailto:ujjwal06092004@gmail.com)
**Phone:** +91-9012298990

---

A multi-agent system that processes natural language tasks, plans execution steps using LLM-powered reasoning, calls real third-party APIs, and returns structured results.

## Overview

The AI Operations Assistant implements a three-stage pipeline:

1. **Planner Agent**: Converts natural language input into structured execution plans
2. **Executor Agent**: Executes plan steps by invoking specialized API tools
3. **Verifier Agent**: Validates results and formats output

### Architecture

```
User Input → Planner → Execution Plan → Executor → APIs → Results → Verifier → Output
```

**Key Features:**

* 🤖 **Google Gemini LLM**
  FREE API with generous limits (1,500 requests/day)
* 🔧 **Modular Tools**
  Extensible system for integrating external APIs
* ✅ **Type Safety**
  Pydantic models for data validation
* 🚀 **Dual Interface**
  FastAPI REST API and CLI

## Quick Start

### Prerequisites

* Python 3.9 or higher
* pip package manager

### Installation

1. **Clone the repository**

```bash
git clone <repository-url>
cd ai-ops-assistant
```

2. **Install dependencies**

```bash
pip install -r requirements.txt
```

3. **Set up environment variables**

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Edit `.env` and add your API keys:

```bash
# Required: Google Gemini API Key (FREE - no credit card needed!)
GOOGLE_API_KEY=your-google-api-key-here

# Required: OpenWeatherMap API Key (FREE)
OPENWEATHER_API_KEY=your-openweather-api-key-here

# Optional: GitHub Token (increases rate limits)
GITHUB_TOKEN=your-github-token-here
```

## Getting API Keys

### 1. Google Gemini API Key (Required - FREE!)

1. Go to Google AI Studio
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy the key (starts with `AIzaSy...`)
5. Add to `.env`: `GOOGLE_API_KEY=AIzaSy...`

**No credit card required! Completely free with 1,500 requests/day.**

### 2. OpenWeatherMap API Key (Required - FREE!)

1. Go to OpenWeatherMap
2. Create a free account
3. Verify your email
4. Get your API key from the API Keys page
5. Add to `.env`: `OPENWEATHER_API_KEY=your-key-here`

**Note:** Wait 10–15 minutes for the key to activate.

### 3. GitHub Token (Optional)

Without token: 60 requests/hour
With token: 5,000 requests/hour

1. Go to GitHub Settings → Tokens
2. Click "Generate new token (classic)"
3. Select scope: `public_repo`
4. Copy the token (starts with `ghp_...`)
5. Add to `.env`: `GITHUB_TOKEN=ghp_...`

## Usage

### Web UI (Recommended)

```bash
python -m uvicorn main:app --reload
```

Visit: [http://localhost:8000](http://localhost:8000)

### CLI Interface

```bash
python main.py "Find the top 3 most starred Python repositories"
python main.py "Get weather in Tokyo" --verbose
```

### API Endpoints

* **Web UI**: `GET /`
* **Process Task**: `POST /api/task`
* **Health Check**: `GET /api/health`
* **API Docs**: `GET /docs`

## Project Structure

```bash
ai-ops-assistant/
├── agents/
├── llm/
├── tools/
├── static/
├── main.py
├── models.py
├── requirements.txt
├── QUICKSTART.md
├── README.md
└── .env
```

## Configuration

Edit `.env` to customize:

```bash
GOOGLE_API_KEY=your-key-here
GEMINI_MODEL=gemini-2.5-flash
GEMINI_TEMPERATURE=0.7

GITHUB_TOKEN=your-token-here
OPENWEATHER_API_KEY=your-key-here

LOG_LEVEL=INFO
MAX_RETRIES=2
API_TIMEOUT=10

HOST=127.0.0.1
PORT=8000
```

## Cost & Limits

All services used in this project are **100% free** under their respective free tiers.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## License

[Your License Here]

## Support & Contact

For any issues, questions, or collaboration:

* **Name:** Ujjwal Jain
* **Email:** [ujjwal06092004@gmail.com](mailto:ujjwal06092004@gmail.com)
* **Phone:** +91-9012298990

You can also enable debug logs using:

```bash
LOG_LEVEL=DEBUG
```

## Acknowledgments

* Google Gemini for free LLM API
* OpenWeatherMap for weather data
* GitHub for repository data
