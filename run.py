"""
Runs the full pipeline once, or on a weekly schedule.

Usage:
    python run.py            # run once
    python run.py --watch    # run weekly (every Monday 07:00)
    python run.py --seed     # regenerate sample data then run
"""

import argparse
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("runner")


def run_pipeline():
    log.info("pipeline started")
    from dashboard import build_dashboard
    from report import build_reports

    log.info("building dashboard...")
    hdl = build_dashboard()

    log.info("building reports...")
    build_reports()

    log.info(
        f"done. YTD revenue: ${hdl['ytd_revenue']:,.0f} | "
        f"margin: {hdl['avg_gross_margin']:.1f}% | "
        f"churn: {hdl['avg_churn_rate']:.1f}%"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--watch",  action="store_true",
                        help="run on a weekly schedule")
    parser.add_argument("--seed",   action="store_true",
                        help="regenerate sample data before running")
    args = parser.parse_args()

    if args.seed:
        import seed_data
        seed_data.run()

    run_pipeline()

    if args.watch:
        import schedule, time
        # runs every Monday at 7am - tweak the time here
        schedule.every().monday.at("07:00").do(run_pipeline)
        log.info("scheduled for every Monday 07:00. ctrl-c to stop.")
        while True:
            schedule.run_pending()
            time.sleep(60)


if __name__ == "__main__":
    main()
