import logging
import os
from pathlib import Path


LOG_PATH = Path(os.getenv("APP_LOG_FILE", Path(__file__).resolve().parent / "logs.log"))
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

# 1. Create the logger
logger = logging.getLogger("freight_ops")
logger.setLevel(logging.DEBUG)  # Capture everything at the logger level

# 2. Create Handlers
console_handler = logging.StreamHandler()  # Outputs to Terminal
file_handler = logging.FileHandler(LOG_PATH)  # Writes to File

console_handler.setLevel(logging.INFO)  # Terminal only shows INFO and above
file_handler.setLevel(logging.ERROR)  # File only records ERRORS

# 3. Create a Formatter and attach it to handlers
formatter = logging.Formatter(
    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
console_handler.setFormatter(formatter)
file_handler.setFormatter(formatter)

# 4. Add Handlers to the Logger
logger.addHandler(console_handler)
logger.addHandler(file_handler)

