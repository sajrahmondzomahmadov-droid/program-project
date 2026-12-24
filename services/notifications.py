import logging
from threading import Thread

logger = logging.getLogger(__name__)

def _write_notification(message):
    try:
        with open("notifications.log", "a", encoding="utf-8") as stream:
            stream.write(message + "\n")
        logger.info("Background notification completed")
    except Exception:
        logger.exception("Background notification failed")

def notify_async(message):
    Thread(target=_write_notification, args=(message,), daemon=True).start()
