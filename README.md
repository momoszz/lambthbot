# Lambeth Property Bidding Bot

An automated Python bot for the Lambeth Home Connections housing portal. The bot is designed to log in, find properties matching your saved filters, and place bids the moment the bidding cycle opens.

## Features
- **Automated Login:** Logs in using your credentials.
- **Midnight Polling:** Fast polling for properties at the start of the bidding cycle.
- **Priority Bidding:** Bids on properties in order of appearance as fast as possible.
- **Notifications:** Email reports with bid results and screenshots.
- **Scheduler:** Persistent background process to run at the right time every week.

## Prerequisites
- Python 3.11+
- Chrome/Chromium browser (installed via Playwright)

## Installation

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd lambeth-bid-bot
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

3. **Configure the environment:**
   Copy `.env.example` to `.env` and fill in your details:
   ```bash
   cp .env.example .env
   ```
   Edit `.env` with your Lambeth account details and SMTP settings for notifications.

## Configuration (.env)

| Key | Description |
|-----|-------------|
| `LAMBETH_EMAIL` | Your account User ID / Email |
| `LAMBETH_PASSWORD` | Your account Password / PIN |
| `BID_DAY` | Day bidding opens (e.g., `wednesday`) |
| `BID_HOUR` | Hour bidding opens (e.g., `0`) |
| `BID_MINUTE` | Minute bidding opens (e.g., `0`) |
| `MAX_BIDS` | Maximum number of properties to bid on (default: 5) |
| `SMTP_*` | Email configuration for notifications |
| `HEADLESS` | `true` to run invisibly, `false` to see the browser |

## Usage

### Testing the Bot
Run the bot immediately to verify login and navigation:
```bash
python scheduler.py --test-now
```
*Note: This will attempt to bid on live properties if any are available matching your filters.*

### Running the Scheduler
Start the persistent scheduler that will wake up at the configured time:
```bash
python scheduler.py
```

### Background Execution
To keep the bot running in the background:
- **Linux/Mac:** Use `nohup` or a `systemd` service.
  ```bash
  nohup python scheduler.py &
  ```
- **Windows:** Use Task Scheduler to run `python scheduler.py` on startup or at a specific time.

## Project Structure
- `bot.py`: Core bidding logic and browser automation.
- `scheduler.py`: The task runner and scheduler.
- `notifier.py`: Email notification module.
- `logs/`: Contains `bot.log` and `screenshots/` from each run.

## Troubleshooting
- **Login Failure:** Double-check your `LAMBETH_EMAIL` and `LAMBETH_PASSWORD` in `.env`.
- **Selector Changes:** If Lambeth updates their website, the selectors in `bot.py` may need to be updated.
- **Cloudflare:** If the bot is blocked by Cloudflare, it may be necessary to run it from a residential IP or use a proxy.

## Disclaimer
This bot is for personal use only. Use it responsibly and in accordance with the terms of service of the Lambeth Home Connections portal.
