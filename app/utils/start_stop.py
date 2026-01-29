# app/services/monitoring_runner.py
import asyncio
from app.AdsMonitoring import AdsMonitoring
from app.utils.logger import logger

_monitoring_task: asyncio.Task | None = None
_stop_event = None


async def _monitoring_loop():
    global _stop_event
    _stop_event = AdsMonitoring.stop_event

    try:
        while not _stop_event.is_set():
            await asyncio.to_thread(AdsMonitoring().monitoring)
            await asyncio.sleep(30)
    except asyncio.CancelledError:
        logger.info("Monitoring task cancelled")
        raise


def start_monitoring():
    global _monitoring_task

    if _monitoring_task and not _monitoring_task.done():
        return False

    _monitoring_task = asyncio.create_task(_monitoring_loop())
    return True


def stop_monitoring():
    global _monitoring_task, _stop_event

    if _stop_event:
        _stop_event.set()

    if _monitoring_task:
        _monitoring_task.cancel()
        _monitoring_task = None
