"""
Logging Configuration Module

Sets up comprehensive logging for the MBOM Investigation Agent with
separate logs for different components and rotating file handlers.
"""

import logging
import logging.handlers
from pathlib import Path
from typing import Optional
from datetime import datetime
import sys


class LogManager:
    """Manages logging configuration for the MBOM Investigation Agent."""

    # Logger names for different components
    LOGGER_MAIN = 'mbom_agent'
    LOGGER_EMAIL = 'mbom_agent.email'
    LOGGER_API = 'mbom_agent.api'
    LOGGER_CLAUDE = 'mbom_agent.claude'
    LOGGER_JULES = 'mbom_agent.jules'
    LOGGER_WINDCHILL = 'mbom_agent.windchill'

    _initialized = False
    _log_dir: Optional[Path] = None

    @classmethod
    def initialize(
        cls,
        log_dir: str = './logs',
        log_level: str = 'INFO',
        max_bytes: int = 10485760,  # 10MB
        backup_count: int = 5,
        log_to_console: bool = True
    ):
        """
        Initialize logging configuration.

        Args:
            log_dir: Directory for log files
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            max_bytes: Maximum size of log file before rotation
            backup_count: Number of backup files to keep
            log_to_console: Whether to also log to console
        """
        if cls._initialized:
            return

        # Create log directory
        cls._log_dir = Path(log_dir)
        cls._log_dir.mkdir(parents=True, exist_ok=True)

        # Convert log level string to logging constant
        numeric_level = getattr(logging, log_level.upper(), logging.INFO)

        # Configure formatters
        detailed_formatter = logging.Formatter(
            fmt='%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        simple_formatter = logging.Formatter(
            fmt='%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        console_formatter = logging.Formatter(
            fmt='%(levelname)s - %(name)s - %(message)s'
        )

        # Set up root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(numeric_level)

        # Remove any existing handlers
        root_logger.handlers = []

        # Console handler
        if log_to_console:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(numeric_level)
            console_handler.setFormatter(console_formatter)
            root_logger.addHandler(console_handler)

        # Main application log
        cls._setup_logger(
            cls.LOGGER_MAIN,
            cls._log_dir / 'mbom_agent.log',
            detailed_formatter,
            numeric_level,
            max_bytes,
            backup_count
        )

        # Email access log
        cls._setup_logger(
            cls.LOGGER_EMAIL,
            cls._log_dir / 'email_access.log',
            detailed_formatter,
            numeric_level,
            max_bytes,
            backup_count
        )

        # API calls log (combined Jules and Windchill)
        cls._setup_logger(
            cls.LOGGER_API,
            cls._log_dir / 'api_calls.log',
            detailed_formatter,
            numeric_level,
            max_bytes,
            backup_count
        )

        # Claude API log
        cls._setup_logger(
            cls.LOGGER_CLAUDE,
            cls._log_dir / 'claude_api.log',
            detailed_formatter,
            numeric_level,
            max_bytes,
            backup_count
        )

        # Jules-specific log
        cls._setup_logger(
            cls.LOGGER_JULES,
            cls._log_dir / 'jules_api.log',
            detailed_formatter,
            numeric_level,
            max_bytes,
            backup_count
        )

        # Windchill-specific log
        cls._setup_logger(
            cls.LOGGER_WINDCHILL,
            cls._log_dir / 'windchill_api.log',
            detailed_formatter,
            numeric_level,
            max_bytes,
            backup_count
        )

        # Errors log (captures all ERROR and CRITICAL across all loggers)
        error_handler = logging.handlers.RotatingFileHandler(
            cls._log_dir / 'errors.log',
            maxBytes=max_bytes,
            backupCount=backup_count
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(detailed_formatter)
        root_logger.addHandler(error_handler)

        cls._initialized = True

        # Log initialization
        logger = cls.get_logger()
        logger.info("=" * 70)
        logger.info("MBOM Investigation Agent - Logging Initialized")
        logger.info(f"Log Directory: {cls._log_dir.absolute()}")
        logger.info(f"Log Level: {log_level}")
        logger.info(f"Max File Size: {max_bytes / 1024 / 1024:.1f} MB")
        logger.info(f"Backup Count: {backup_count}")
        logger.info("=" * 70)

    @classmethod
    def _setup_logger(
        cls,
        logger_name: str,
        log_file: Path,
        formatter: logging.Formatter,
        level: int,
        max_bytes: int,
        backup_count: int
    ):
        """Set up a specific logger with rotating file handler."""
        logger = logging.getLogger(logger_name)
        logger.setLevel(level)

        # Rotating file handler
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=max_bytes,
            backupCount=backup_count
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)

        logger.addHandler(file_handler)

    @classmethod
    def get_logger(cls, name: Optional[str] = None) -> logging.Logger:
        """
        Get a logger instance.

        Args:
            name: Logger name (None for main logger)

        Returns:
            Logger instance
        """
        if not cls._initialized:
            # Initialize with defaults if not already done
            cls.initialize()

        if name is None:
            return logging.getLogger(cls.LOGGER_MAIN)

        return logging.getLogger(name)

    @classmethod
    def log_execution_start(cls, run_id: Optional[str] = None):
        """Log the start of an execution run."""
        logger = cls.get_logger()
        logger.info("=" * 70)
        logger.info("EXECUTION START")
        if run_id:
            logger.info(f"Run ID: {run_id}")
        logger.info(f"Start Time: {datetime.now().isoformat()}")
        logger.info("=" * 70)

    @classmethod
    def log_execution_end(cls, run_id: Optional[str] = None, duration: Optional[float] = None):
        """Log the end of an execution run."""
        logger = cls.get_logger()
        logger.info("=" * 70)
        logger.info("EXECUTION END")
        if run_id:
            logger.info(f"Run ID: {run_id}")
        logger.info(f"End Time: {datetime.now().isoformat()}")
        if duration is not None:
            logger.info(f"Duration: {duration:.2f} seconds")
        logger.info("=" * 70)

    @classmethod
    def log_api_call(
        cls,
        api_name: str,
        endpoint: str,
        method: str = 'GET',
        status_code: Optional[int] = None,
        duration: Optional[float] = None,
        error: Optional[str] = None
    ):
        """
        Log an API call with details.

        Args:
            api_name: Name of the API (Jules, Windchill, Claude, etc.)
            endpoint: API endpoint
            method: HTTP method
            status_code: HTTP status code
            duration: Request duration in seconds
            error: Error message if failed
        """
        logger = cls.get_logger(cls.LOGGER_API)

        log_msg = f"{api_name} API - {method} {endpoint}"

        if status_code:
            log_msg += f" - Status: {status_code}"

        if duration:
            log_msg += f" - Duration: {duration:.3f}s"

        if error:
            logger.error(f"{log_msg} - ERROR: {error}")
        elif status_code and status_code >= 400:
            logger.warning(log_msg)
        else:
            logger.info(log_msg)

    @classmethod
    def log_email_access(
        cls,
        action: str,
        count: Optional[int] = None,
        details: Optional[str] = None
    ):
        """
        Log email access operations.

        Args:
            action: Action performed (fetch, parse, mark_read, etc.)
            count: Number of emails affected
            details: Additional details
        """
        logger = cls.get_logger(cls.LOGGER_EMAIL)

        log_msg = f"Email {action}"

        if count is not None:
            log_msg += f" - Count: {count}"

        if details:
            log_msg += f" - {details}"

        logger.info(log_msg)

    @classmethod
    def log_part_investigation(
        cls,
        part_number: str,
        found_in_jules: bool,
        found_in_windchill: bool,
        recommendation: Optional[str] = None
    ):
        """
        Log part number investigation results.

        Args:
            part_number: Part number investigated
            found_in_jules: Whether part was found in Jules
            found_in_windchill: Whether part was found in Windchill
            recommendation: Recommendation generated
        """
        logger = cls.get_logger()

        status = []
        if found_in_jules:
            status.append("Jules:YES")
        else:
            status.append("Jules:NO")

        if found_in_windchill:
            status.append("Windchill:YES")
        else:
            status.append("Windchill:NO")

        log_msg = f"Part Investigation - {part_number} - {' | '.join(status)}"

        if recommendation:
            log_msg += f" - Recommendation: {recommendation[:100]}"

        logger.info(log_msg)

    @classmethod
    def get_log_stats(cls) -> dict:
        """
        Get statistics about log files.

        Returns:
            Dictionary with log file statistics
        """
        if not cls._log_dir:
            return {}

        stats = {}

        for log_file in cls._log_dir.glob('*.log'):
            try:
                size = log_file.stat().st_size
                stats[log_file.name] = {
                    'size_bytes': size,
                    'size_mb': size / 1024 / 1024,
                    'modified': datetime.fromtimestamp(log_file.stat().st_mtime).isoformat()
                }
            except Exception as e:
                stats[log_file.name] = {'error': str(e)}

        return stats


# Convenience functions for quick access to loggers

def get_main_logger() -> logging.Logger:
    """Get the main application logger."""
    return LogManager.get_logger()


def get_email_logger() -> logging.Logger:
    """Get the email operations logger."""
    return LogManager.get_logger(LogManager.LOGGER_EMAIL)


def get_api_logger() -> logging.Logger:
    """Get the API calls logger."""
    return LogManager.get_logger(LogManager.LOGGER_API)


def get_claude_logger() -> logging.Logger:
    """Get the Claude API logger."""
    return LogManager.get_logger(LogManager.LOGGER_CLAUDE)


def get_jules_logger() -> logging.Logger:
    """Get the Jules API logger."""
    return LogManager.get_logger(LogManager.LOGGER_JULES)


def get_windchill_logger() -> logging.Logger:
    """Get the Windchill API logger."""
    return LogManager.get_logger(LogManager.LOGGER_WINDCHILL)


if __name__ == "__main__":
    # Test logging setup
    print("Logging Configuration Test")
    print("=" * 60)

    # Initialize logging
    LogManager.initialize(
        log_dir='../logs',
        log_level='DEBUG',
        log_to_console=True
    )

    print("✓ Logging initialized\n")

    # Test different loggers
    main_logger = get_main_logger()
    email_logger = get_email_logger()
    api_logger = get_api_logger()

    main_logger.info("This is a main logger test message")
    main_logger.warning("This is a warning")
    main_logger.error("This is an error message")

    email_logger.info("Testing email logger")
    api_logger.info("Testing API logger")

    # Test convenience methods
    LogManager.log_execution_start(run_id="TEST-001")
    LogManager.log_email_access("fetch", count=5, details="From Databricks")
    LogManager.log_api_call("Jules", "/api/parts/TEST-001", status_code=200, duration=0.523)
    LogManager.log_part_investigation(
        "TEST-001",
        found_in_jules=True,
        found_in_windchill=True,
        recommendation="No action needed"
    )
    LogManager.log_execution_end(run_id="TEST-001", duration=10.5)

    print("\n✓ Test messages logged successfully\n")

    # Show log statistics
    stats = LogManager.get_log_stats()
    print("Log File Statistics:")
    print("-" * 60)
    for log_file, file_stats in stats.items():
        if 'error' in file_stats:
            print(f"  {log_file}: Error - {file_stats['error']}")
        else:
            print(f"  {log_file}:")
            print(f"    Size: {file_stats['size_mb']:.2f} MB")
            print(f"    Modified: {file_stats['modified']}")

    print("\n" + "=" * 60)
    print("✓ Logging test complete!")
