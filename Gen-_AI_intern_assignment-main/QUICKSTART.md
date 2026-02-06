# Quick Start Guide

Get up and running in 5 minutes!

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 2: Get API Keys (All FREE!)

### Google Gemini (Required)
1. Visit: https://makersuite.google.com/app/apikey
2. Sign in with Google
3. Click "Create API Key"
4. Copy the key

### OpenWeatherMap (Required)
1. Visit: https://home.openweathermap.org/users/sign_up
2. Create account & verify email
3. Get key from: https://home.openweathermap.org/api_keys
4. Wait 10-15 minutes for activation

### GitHub Token (Optional)
1. Visit: https://github.com/settings/tokens
2. Generate new token (classic)
3. Select scope: `public_repo`
4. Copy the token

## Step 3: Configure Environment

```bash
# Copy example file
cp .env.example .env

# Edit .env and add your keys:
GOOGLE_API_KEY=AIzaSy...
OPENWEATHER_API_KEY=...
GITHUB_TOKEN=ghp_...  # optional
```

## Step 4: Start Using!

### Option 1: Web UI (Easiest)

```bash
# Start the server
python -m uvicorn main:app --reload

# Open your browser and visit:
# http://localhost:8000
```

The web UI provides a clean interface with:
- Easy task input
- Formatted output
- Example tasks
- Real-time processing

### Option 2: CLI

```bash
# Try a simple task
python main.py "Find the top 3 most starred Python repositories"
```

### Option 3: API

```bash
# Start server
python -m uvicorn main:app --reload

# Make API request
curl -X POST "http://localhost:8000/api/task" \
  -H "Content-Type: application/json" \
  -d '{"task": "What is the weather in Tokyo?"}'

# Or visit API docs: http://localhost:8000/docs
```

## Example Tasks

### Using Web UI
1. Visit http://localhost:8000
2. Click on any example task or type your own
3. Click "Process Task"
4. View formatted results

### Using CLI
```bash
# GitHub
python main.py "Find popular Python web frameworks"

# Weather
python main.py "What's the weather in Tokyo?"

# Combined
python main.py "Find ML repos and get weather in San Francisco"
```

## Troubleshooting

**"Invalid API key"**
- Check for typos in `.env`
- Verify key format (Gemini starts with `AIzaSy`)
- Wait 10-15 min for Weather API key activation

**"Rate limit exceeded"**
- Wait 1 minute (Gemini: 15 requests/min)
- Add GitHub token for higher limits

**Import errors**
- Run: `pip install -r requirements.txt --force-reinstall`

## Need Help?

See full documentation in [README.md](README.md)

---

**That's it! You're ready to go!** 🚀

All APIs are FREE with no credit card required!
