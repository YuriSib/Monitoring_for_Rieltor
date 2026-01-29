from apscheduler.schedulers.blocking import BlockingScheduler
from datetime import datetime

# from app.AdsMonitoring import AdsMonitoring
from config import load_config


CNF = load_config()
# AdsMonitoring = AdsMonitoring()
scheduler = BlockingScheduler(timezone="Europe/Moscow")

# scheduler.add_job(
#     AdsMonitoring.monitoring,
#     trigger="interval",
#     seconds=CNF.pause_general,
#     next_run_time=datetime.now(),
#     id="avito_cian",
#     max_instances=1,
#     coalesce=True,
#     replace_existing=True,
# )
if __name__ == "__main__":
    scheduler.start()