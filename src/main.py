import sys
import os
import logging
from src.bot import GeminiBot
from src.utils import setup_logging

def main():
    setup_logging()
    logging.info("Starting Gemini-on-Wechat...")
    
    try:
        bot = GeminiBot()
        bot.run()
    except KeyboardInterrupt:
        logging.info("Stopping...")
    except Exception as e:
        logging.critical(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
