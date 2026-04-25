# 🤖 Social Media Agent — Complete Setup Guide

## Architecture Overview

```
You (Telegram) ←→ Telegram Bot ←→ Claude Brain ←→ Playwright ←→ LinkedIn/Facebook/Instagram
```

---

## Step 1: Find Your Browser Profile Path

This is the most important step. The agent uses YOUR existing browser profile so it's already logged in — **no passwords needed**.

### Chrome on Windows
1. Open Chrome → type in address bar: `chrome://version`
2. Find **"Profile Path"** — it looks like:
   `C:\Users\YourName\AppData\Local\Google\Chrome\User Data\Default`
3. **Important:** Use the parent folder (remove `\Default` at the end):
   `C:\Users\YourName\AppData\Local\Google\Chrome\User Data`

### Chrome on macOS
```
/Users/YourName/Library/Application Support/Google/Chrome
```
(Replace `YourName` with your actual macOS username)

### Chrome on Linux
```
/home/yourname/.config/google-chrome
```

### Microsoft Edge on Windows
```
C:\Users\YourName\AppData\Local\Microsoft\Edge\User Data
```

> ⚠️ **CRITICAL**: Close Chrome/Edge completely before running the agent. Two processes cannot share the same profile simultaneously.

---

## Step 2: Get Your Telegram Bot Token

1. Open Telegram → search for `@BotFather`
2. Send `/newbot`
3. Follow prompts → choose a name and username
4. Copy the token (looks like `7123456789:AAH...`)

**Get your personal Telegram User ID:**
1. Search for `@userinfobot` on Telegram
2. Send it any message
3. It will reply with your User ID number

---

## Step 3: Get Your Anthropic API Key

1. Go to [console.anthropic.com](https://console.anthropic.com)
2. API Keys → Create Key
3. Copy the key (starts with `sk-ant-`)

---

## Step 4: Configure Environment

```bash
# Clone or create the project folder
cd social_media_agent

# Copy the example config
cp .env.example .env

# Edit .env with your values
nano .env   # or use any text editor
```

Fill in:
```
TELEGRAM_TOKEN=7123456789:AAH...
TELEGRAM_USER_ID=987654321
ANTHROPIC_API_KEY=sk-ant-...
BROWSER_PROFILE_PATH=/path/from/step/1
BROWSER_TYPE=chrome
HEADLESS=false
```

---

## Step 5: Install Dependencies

```bash
# Create virtual environment (recommended)
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install packages
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium
```

---

## Step 6: First Run & Login Verification

**Before running the agent**, make sure you're logged in on all platforms:

1. Open Chrome/Edge normally
2. Log in to LinkedIn, Facebook, and Instagram
3. Close the browser completely

Now run the agent:

```bash
python agent.py
```

You should see:
```
2025-XX-XX | INFO | SocialAgent | 🤖 Social Media Agent is running...
```

Open Telegram, find your bot, and send `/start`

---

## Using the Agent

### Basic Workflow

```
You: /draft "3 things I learned from 10,000 hours of data science"
Bot: Generates LinkedIn + Instagram + Facebook drafts

You: [Click ✅ Approve & Post on LinkedIn]
Bot: Opens browser, navigates to LinkedIn, types and posts → confirms success
```

### Commands

| Command | Description |
|---------|-------------|
| `/start` | Show help menu |
| `/brainstorm` | Start a content strategy conversation |
| `/draft <topic>` | Generate posts for a specific topic |
| `/week` | Generate a full 7-day content calendar |
| `/trends` | Get current algorithm intelligence |
| `/status` | Check pending/scheduled posts |

### Natural Language

You can also just chat naturally:
- *"I want to post about my experience speaking at a conference"*
- *"Help me plan content for next week focusing on Python tips"*
- *"Write something about the importance of data literacy for non-technical people"*

---

## Headless vs. Headed Mode

In your `.env`:

```
# Watch the browser work (recommended for testing)
HEADLESS=false

# Run silently in background (for production)
HEADLESS=true
```

---

## Troubleshooting

### "Could not find Start a post button"
- Make sure you're logged into LinkedIn in your browser profile
- The profile path must be exact (no trailing slash)
- Make sure Chrome/Edge is fully closed before running the agent

### "Two processes cannot use the same user data directory"
- Close ALL Chrome/Edge windows before starting the agent
- Check Task Manager (Windows) or Activity Monitor (Mac) for any lingering browser processes

### Browser Opens But Looks Like New Profile
- Your profile path is incorrect
- Double-check using `chrome://version` in the address bar

### Bot Not Responding
- Verify `TELEGRAM_TOKEN` is correct
- Verify `TELEGRAM_USER_ID` matches your actual user ID
- Check `agent.log` for errors

---

## Project Structure

```
social_media_agent/
├── agent.py          # Telegram bot interface (main entry)
├── brain.py          # Claude AI content engine
├── executor.py       # Playwright browser automation
├── state_manager.py  # Conversation & draft state
├── .env.example      # Configuration template
├── .env              # Your config (never commit this!)
├── requirements.txt  # Python dependencies
├── agent.log         # Runtime logs
└── state.json        # Persisted drafts & history (auto-created)
```

---

## Security Notes

- ✅ **No passwords stored** — uses browser profile inheritance
- ✅ **No credentials in code** — all config in `.env`
- ✅ **Single-user bot** — `TELEGRAM_USER_ID` restricts access to only you
- ⚠️ **Never commit `.env`** — add it to `.gitignore`
- ⚠️ **Profile path contains session cookies** — treat it as sensitive

---

## Legal & Ethical Notes

Browser automation on social platforms may conflict with their Terms of Service. This tool is intended for personal use to automate your own posting workflow. Use responsibly, keep posting volumes human-like, and avoid spammy behavior.
