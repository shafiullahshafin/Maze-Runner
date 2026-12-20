import logging
import os
import sys
from logging.handlers import RotatingFileHandler

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame  # noqa: E402

from src.storage import data_dir  # noqa: E402


def setup_logging():
    handler = RotatingFileHandler(os.path.join(data_dir(), "maze_runner.log"),
                                  maxBytes=512 * 1024, backupCount=1, encoding="utf-8")
    logging.basicConfig(level=logging.INFO, handlers=[handler],
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def main():
    setup_logging()
    logging.info("Starting Maze Runner")
    pygame.mixer.pre_init(44100, -16, 2, 512)
    pygame.init()
    try:
        from src.app import App
        App().run()
    except Exception:
        logging.exception("Unhandled exception")
        raise
    finally:
        pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
