# AI Operations Assistant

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
- 🤖 **Google Gemini LLM** - FREE API with generous limits (1,500 requests/day)
- 🔧 **Modular Tools** - Extensible system for integrating external APIs
- ✅ **Type Safety** - Pydantic models for data validation
- 🚀 **Dual Interface** - FastAPI REST API and CLI

## Quick Start

### Prerequisites

- Python 3.9 or higher
- pip package manager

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

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy the key (starts with `AIzaSy...`)
5. Add to `.env`: `GOOGLE_API_KEY=AIzaSy...`

**No credit card required! Completely free with 1,500 requests/day.**

### 2. OpenWeatherMap API Key (Required - FREE!)

1. Go to [OpenWeatherMap](https://home.openweathermap.org/users/sign_up)
2. Create a free account
3. Verify your email
4. Get your API key from [API Keys page](https://home.openweathermap.org/api_keys)
5. Add to `.env`: `OPENWEATHER_API_KEY=your-key-here`

**Note:** Wait 10-15 minutes for the key to activate.

### 3. GitHub Token (Optional)

Without token: 60 requests/hour  
With token: 5,000 requests/hour

1. Go to [GitHub Settings → Tokens](https://github.com/settings/tokens)
2. Click "Generate new token (classic)"
3. Select scope: `public_repo`
4. Copy the token (starts with `ghp_...`)
5. Add to `.env`: `GITHUB_TOKEN=ghp_...`

## Usage

### Web UI (Recommended)

The easiest way to use the AI Operations Assistant is through the web interface:

```bash
# Start the server
python -m uvicorn main:app --reload

# Open your browser
# Visit: http://localhost:8000
```

The web UI provides:
- 🎨 Clean, modern interface
- 📝 Easy task input
- 📊 Formatted JSON output
- 💡 Example tasks to get started
- ⚡ Real-time processing

### CLI Interface

```bash
# Basic usage
python main.py "Find the top 3 most starred Python repositories"

# With verbose logging
python main.py "Get weather in Tokyo" --verbose
```

### API Endpoints

The FastAPI server also provides REST API endpoints:

- **Web UI**: `GET /` - Interactive web interface
- **Process Task**: `POST /api/task` - Process a natural language task
- **Health Check**: `GET /api/health` - Check API status
- **API Docs**: `GET /docs` - Interactive API documentation

### Example API Request

```bash
# Using curl
curl -X POST "http://localhost:8000/api/task" \
  -H "Content-Type: application/json" \
  -d '{"task": "Find popular Python repositories and get weather in San Francisco"}'

# Using Python requests
import requests
response = requests.post(
    "http://localhost:8000/api/task",
    json={"task": "Find the top 5 Python web frameworks"}
)
print(response.json())
```

## Example Tasks

```bash
# GitHub queries
python main.py "Find the top 5 Python web frameworks on GitHub"
python main.py "Get details about the tensorflow/tensorflow repository"

# Weather queries
python main.py "What's the weather like in Tokyo?"
python main.py "Get current weather for London in Celsius"

# Combined queries
python main.py "Find popular machine learning repositories and tell me the weather in San Francisco"
```

## Running Tests

The application includes comprehensive logging and error handling. To test:

```bash
# Test with CLI
python main.py "Find the top 3 most starred Python repositories"

# Test with Web UI
python -m uvicorn main:app --reload
# Visit: http://localhost:8000

# Test with API
curl -X POST "http://localhost:8000/api/task" \
  -H "Content-Type: application/json" \
  -d '{"task": "What is the weather in Tokyo?"}'
```

## Project Structure

```
ai-ops-assistant/
├── agents/              # Agent implementations
│   ├── planner.py      # Planner Agent
│   ├── executor.py     # Executor Agent
│   └── verifier.py     # Verifier Agent
├── llm/                # LLM client
│   └── client.py       # Gemini API client
├── tools/              # API tool integrations
│   ├── base.py         # Base tool interface
│   ├── github_tool.py  # GitHub API tool
│   ├── weather_tool.py # Weather API tool
│   └── registry.py     # Tool registry
├── static/             # Web UI files
│   └── index.html      # Web interface
├── main.py             # Main application (CLI + API + UI)
├── models.py           # Pydantic data models
├── requirements.txt    # Python dependencies
├── QUICKSTART.md       # Quick start guide
├── README.md           # Full documentation
└── .env               # Environment configuration
```

## Configuration

Edit `.env` to customize:

```bash
# LLM Configuration
GOOGLE_API_KEY=your-key-here
GEMINI_MODEL=gemini-2.5-flash  # or gemini-2.5-pro
GEMINI_TEMPERATURE=0.7

# API Keys
GITHUB_TOKEN=your-token-here
OPENWEATHER_API_KEY=your-key-here

# Application Settings
LOG_LEVEL=INFO
MAX_RETRIES=2
API_TIMEOUT=10

# Server Configuration
HOST=127.0.0.1
PORT=8000
```

## Available Models

- **gemini-2.5-flash** (default) - Fast, free, excellent quality
- **gemini-2.5-pro** - More capable, slower, still free

## Cost & Limits

### Google Gemini (FREE!)
- **Cost**: $0.00 (completely free)
- **Daily Limit**: 1,500 requests/day
- **Rate Limit**: 15 requests/minute
- **No credit card required**

### OpenWeatherMap (FREE!)
- **Cost**: $0.00 (free tier)
- **Daily Limit**: 1,000 requests/day
- **No credit card required**

### GitHub API (FREE!)
- **Without token**: 60 requests/hour
- **With token**: 5,000 requests/hour
- **Cost**: $0.00 (free for public repos)

## Troubleshooting

### "Invalid API key" Error

**Gemini:**
- Verify key starts with `AIzaSy`
- Check for extra spaces in `.env`
- Regenerate at: https://makersuite.google.com/app/apikey

**Weather:**
- Wait 10-15 minutes after creating key
- Verify key is 32 characters
- Check for typos in `.env`

### "Rate limit exceeded" Error

**Gemini:**
- Wait 1 minute (15 RPM limit)
- System has built-in retry logic

**GitHub:**
- Add GitHub token to increase limits
- Or wait for rate limit to reset (hourly)

### Import Errors

```bash
# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

## Development

### Adding New Tools

1. Create a new tool class in `tools/`:

```python
from tools.base import BaseTool
from models import ToolResult

class MyTool(BaseTool):
    @property
    def name(self) -> str:
        return "my_tool"
    
    @property
    def description(self) -> str:
        return "Description for the LLM"
    
    def execute(self, **kwargs) -> ToolResult:
        # Your implementation
        return ToolResult(success=True, data={...})
```

2. Register in `main.py`:

```python
from tools.my_tool import MyTool

my_tool = MyTool()
tool_registry.register(my_tool)
```

### Running in Development Mode

```bash
# With auto-reload
python -m uvicorn main:app --reload

# With debug logging
LOG_LEVEL=DEBUG python main.py "your task"
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

[Your License Here]

## Support

For issues and questions:
- Check the troubleshooting section above
- Review error logs with `LOG_LEVEL=DEBUG`
- Check API status pages:
  - Gemini: https://status.cloud.google.com/
  - GitHub: https://www.githubstatus.com/
  - OpenWeatherMap: https://openweathermap.statuspage.io/

## Acknowledgments

- Google Gemini for free LLM API
- OpenWeatherMap for weather data
- GitHub for repository data
