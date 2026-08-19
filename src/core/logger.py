import logging
import os
import sys
from pathlib import Path


def get_config_dir() -> Path:
    """Returns the configuration/log directory path, creating it if needed."""
    env_dir = os.environ.get("CINNAMON_BAR_CONFIG_DIR")
    if env_dir:
        path = Path(env_dir)
    else:
        path = Path.home() / ".config" / "cinnamon-monitor-bar"

    try:
        path.mkdir(parents=True, exist_ok=True)
    except (PermissionError, OSError):
        # Fallback to local project runtime directory if home config is read-only
        path = Path(__file__).resolve().parent.parent.parent / ".runtime_config"
        path.mkdir(parents=True, exist_ok=True)

    return path


_logger_initialized = False


def setup_logger(debug: bool = False) -> logging.Logger:
    """Configures and returns the application root logger."""
    global _logger_initialized

    logger = logging.getLogger("cinnamon_bar")
    log_level = logging.DEBUG if debug else logging.INFO
    logger.setLevel(log_level)

    if _logger_initialized:
        return logger

    config_dir = get_config_dir()
    log_file = config_dir / "bar.log"

    # Log formatters
    file_formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s:%(filename)s:%(lineno)d] %(message)s"
    )
    console_formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] %(message)s", datefmt="%H:%M:%S"
    )

    # File Handler
    try:
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(log_level)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
    except (PermissionError, OSError) as e:
        sys.stderr.write(f"Warning: Could not create log file {log_file}: {e}\n")

    # Console Handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    _logger_initialized = True
    logger.info("Logger initialized. Output directory: %s", config_dir)
    return logger


def get_logger() -> logging.Logger:
    """Gets the existing logger or initializes a default one."""
    return logging.getLogger("cinnamon_bar")
