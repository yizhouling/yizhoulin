from strategy import TriStrategy
from logger import logger

if __name__ == "__main__":
    try:
        TriStrategy().run()
    except Exception as e:
        logger.exception(e)