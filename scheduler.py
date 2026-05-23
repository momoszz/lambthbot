import os
import time
import logging
import argparse
from datetime import datetime, timedelta
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from dotenv import load_dotenv
from bot import run_bidding_flow
from notifier import send_notification

# Setup logging
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler("logs/scheduler.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("lambeth_scheduler")

load_dotenv()

def scheduled_job():
    logger.info("Starting Lambeth Bidding Bot...")
    try:
        run_bidding_flow()
    except Exception as e:
        logger.error(f"Scheduler job failed: {e}")
        send_notification("Lambeth Scheduler Error", f"The scheduled job failed: {e}")

def main():
    parser = argparse.ArgumentParser(description="Lambeth Home Connections Bidding Bot Scheduler")
    parser.add_argument("--test-now", action="store_true", help="Run the bot immediately and exit")
    args = parser.parse_args()

    if args.test_now:
        logger.info("Test mode enabled. Running bot now...")
        run_bidding_flow()
        return

    bid_day = os.getenv("BID_DAY", "wednesday").lower()
    bid_hour = int(os.getenv("BID_HOUR", 0))
    bid_minute = int(os.getenv("BID_MINUTE", 0))
    lead_seconds = int(os.getenv("BID_LEAD_SECONDS", 10))

    scheduler = BlockingScheduler()

    # Calculate the trigger time to be exactly lead_seconds BEFORE the target time.
    # We calculate the target time today (or next week) and subtract lead_seconds.

    # However, APScheduler's CronTrigger doesn't easily support "X seconds before midnight".
    # A more robust way is to schedule for a few minutes before and then sleep until exactly the right time.
    # OR, we just calculate the exact hour/minute/second for the trigger.

    # Convert bid_day to APScheduler format (0-6)
    days = {'monday': 0, 'tuesday': 1, 'wednesday': 2, 'thursday': 3, 'friday': 4, 'satruday': 5, 'sunday': 6}
    target_day_num = days.get(bid_day, 2)

    # Calculate the trigger hour/minute/second
    # Start with midnight of the target day
    # If we want to start 10s before Wednesday 00:00:00, that is Tuesday 23:59:50.

    # Total seconds in the day for target:
    target_total_seconds = bid_hour * 3600 + bid_minute * 60
    trigger_total_seconds = target_total_seconds - lead_seconds

    actual_trigger_day = target_day_num
    if trigger_total_seconds < 0:
        trigger_total_seconds += 86400
        actual_trigger_day = (target_day_num - 1) % 7

    trigger_hour = trigger_total_seconds // 3600
    trigger_minute = (trigger_total_seconds % 3600) // 60
    trigger_second = trigger_total_seconds % 60

    day_names = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
    trigger_day_name = day_names[actual_trigger_day]

    trigger = CronTrigger(
        day_of_week=trigger_day_name,
        hour=trigger_hour,
        minute=trigger_minute,
        second=trigger_second
    )

    logger.info(f"Scheduler started. Target: {bid_day} {bid_hour:02d}:{bid_minute:02d}")
    logger.info(f"Triggering {lead_seconds}s early at: {trigger_day_name} {trigger_hour:02d}:{trigger_minute:02d}:{trigger_second:02d}")

    scheduler.add_job(scheduled_job, trigger)

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped.")

if __name__ == "__main__":
    main()
