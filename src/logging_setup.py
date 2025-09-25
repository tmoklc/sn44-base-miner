from __future__ import annotations

import logging
import os
import sys
from datetime import datetime, timezone
from colorama import Fore, Back, Style, init as colorama_init


class ColoredFormatter(logging.Formatter):
    COLORS = {
        "DEBUG": Fore.WHITE,
        "INFO": Fore.GREEN,
        "WARNING": Fore.YELLOW,
        "ERROR": Fore.RED,
        "CRITICAL": Fore.RED + Back.WHITE,
    }

    def formatTime(self, record, datefmt=None):
        dt = datetime.fromtimestamp(record.created, tz=timezone.utc)
        return dt.isoformat(timespec="milliseconds")

    def format(self, record):
        fmt = (
            "$BLUE%(asctime)s$RESET | "
            "$COLOR$BOLD%(levelname)-8s$RESET | "
            "$BLUE%(name)s$RESET:$BLUE%(funcName)s$RESET:$BLUE%(lineno)d$RESET - "
            "$COLOR$BOLD%(message)s$RESET"
        )
        self._style._fmt = fmt

        original_levelname = record.levelname
        message = super().format(record)
        record.levelname = original_levelname

        color = self.COLORS.get(original_levelname, Fore.WHITE)
        message = message.replace("$RESET", Style.RESET_ALL)
        message = message.replace("$BOLD", Style.BRIGHT)
        message = message.replace("$COLOR", color)
        message = message.replace("$BLUE", Fore.BLUE + Style.BRIGHT)
        return message


def setup_logging() -> None:
    colorama_init(autoreset=True)
    debug_on = os.getenv("DEBUG_ON", "0") == "1"

    root = logging.getLogger()
    root.handlers[:] = []
    root.setLevel(logging.DEBUG if debug_on else logging.INFO)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(ColoredFormatter())
    root.addHandler(handler)

    logging.getLogger("uvicorn").propagate = False
    logging.getLogger("uvicorn.error").propagate = False
    logging.getLogger("uvicorn.access").propagate = False

    class UvicornIntercept(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            logging.getLogger("base-miner").log(record.levelno, record.getMessage())

    uvicorn_access = logging.getLogger("uvicorn.access")
    uvicorn_access.handlers = [UvicornIntercept()]
    uvicorn_access.propagate = False


