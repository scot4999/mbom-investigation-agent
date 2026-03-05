"""
Configuration Management Module

Handles loading and validation of all configuration settings for the
MBOM Investigation Agent.
"""

import os
from typing import Optional, Dict, Any
from pathlib import Path
from dotenv import load_dotenv
import pytz
from datetime import datetime


class ConfigurationError(Exception):
    """Raised when configuration is invalid or missing required values."""
    pass


class Config:
    """Central configuration management for MBOM Investigation Agent."""

    def __init__(self, env_file: Optional[str] = None):
        """
        Initialize configuration.

        Args:
            env_file: Path to .env file (defaults to project root .env)
        """
        # Load environment variables
        if env_file:
            load_dotenv(env_file)
        else:
            # Try to find .env in project root
            project_root = Path(__file__).parent.parent
            env_path = project_root / '.env'
            if env_path.exists():
                load_dotenv(env_path)

        # Validate required configuration
        self._validate_required_config()

    def _validate_required_config(self):
        """Validate that all required configuration values are present."""
        required_vars = [
            'ANTHROPIC_API_KEY',
            # Note: Jules and Windchill credentials are optional for testing
            # with mock APIs, but should be required for production
        ]

        missing_vars = []
        for var in required_vars:
            if not os.getenv(var):
                missing_vars.append(var)

        if missing_vars:
            raise ConfigurationError(
                f"Missing required environment variables: {', '.join(missing_vars)}. "
                "Please set them in your .env file. See .env.example for reference."
            )

    # ==================== Anthropic Claude API ====================

    @property
    def anthropic_api_key(self) -> str:
        """Get Anthropic API key."""
        return os.getenv('ANTHROPIC_API_KEY', '')

    @property
    def claude_model(self) -> str:
        """Get Claude model to use (defaults to Opus 4.6 for complex reasoning)."""
        return os.getenv('CLAUDE_MODEL', 'claude-opus-4-6')

    @property
    def claude_max_tokens(self) -> int:
        """Maximum tokens for Claude API responses."""
        return int(os.getenv('CLAUDE_MAX_TOKENS', '4096'))

    # ==================== Jules API ====================

    @property
    def jules_api_base_url(self) -> Optional[str]:
        """Get Jules API base URL."""
        return os.getenv('JULES_API_BASE_URL')

    @property
    def jules_api_key(self) -> Optional[str]:
        """Get Jules API key."""
        return os.getenv('JULES_API_KEY')

    @property
    def jules_api_username(self) -> Optional[str]:
        """Get Jules API username (alternative to API key)."""
        return os.getenv('JULES_API_USERNAME')

    @property
    def jules_api_password(self) -> Optional[str]:
        """Get Jules API password (alternative to API key)."""
        return os.getenv('JULES_API_PASSWORD')

    @property
    def jules_use_mock(self) -> bool:
        """Whether to use mock Jules API responses."""
        return os.getenv('JULES_USE_MOCK', 'true').lower() == 'true'

    @property
    def jules_timeout(self) -> int:
        """Jules API request timeout in seconds."""
        return int(os.getenv('JULES_TIMEOUT', '30'))

    # ==================== Windchill API ====================

    @property
    def windchill_api_base_url(self) -> Optional[str]:
        """Get Windchill API base URL."""
        return os.getenv('WINDCHILL_API_BASE_URL')

    @property
    def windchill_api_key(self) -> Optional[str]:
        """Get Windchill API key."""
        return os.getenv('WINDCHILL_API_KEY')

    @property
    def windchill_api_username(self) -> Optional[str]:
        """Get Windchill API username (alternative to API key)."""
        return os.getenv('WINDCHILL_API_USERNAME')

    @property
    def windchill_api_password(self) -> Optional[str]:
        """Get Windchill API password (alternative to API key)."""
        return os.getenv('WINDCHILL_API_PASSWORD')

    @property
    def windchill_use_mock(self) -> bool:
        """Whether to use mock Windchill API responses."""
        return os.getenv('WINDCHILL_USE_MOCK', 'true').lower() == 'true'

    @property
    def windchill_timeout(self) -> int:
        """Windchill API request timeout in seconds."""
        return int(os.getenv('WINDCHILL_TIMEOUT', '30'))

    # ==================== Microsoft Graph API ====================

    @property
    def microsoft_graph_client_id(self) -> Optional[str]:
        """Get Microsoft Graph client ID."""
        return os.getenv('MICROSOFT_GRAPH_CLIENT_ID')

    @property
    def microsoft_graph_client_secret(self) -> Optional[str]:
        """Get Microsoft Graph client secret."""
        return os.getenv('MICROSOFT_GRAPH_CLIENT_SECRET')

    @property
    def microsoft_graph_tenant_id(self) -> Optional[str]:
        """Get Microsoft Graph tenant ID."""
        return os.getenv('MICROSOFT_GRAPH_TENANT_ID')

    # ==================== Email Configuration ====================

    @property
    def databricks_email_sender(self) -> str:
        """Email address to filter for Databricks notifications."""
        return os.getenv('DATABRICKS_EMAIL_SENDER', 'noreply@databricks.us')

    @property
    def email_check_hours_back(self) -> int:
        """How many hours back to check for emails."""
        return int(os.getenv('EMAIL_CHECK_HOURS_BACK', '24'))

    @property
    def email_include_read(self) -> bool:
        """Whether to include already-read emails."""
        return os.getenv('EMAIL_INCLUDE_READ', 'false').lower() == 'true'

    @property
    def email_mark_as_read(self) -> bool:
        """Whether to mark processed emails as read."""
        return os.getenv('EMAIL_MARK_AS_READ', 'true').lower() == 'true'

    # ==================== Report Configuration ====================

    @property
    def report_output_dir(self) -> Path:
        """Directory for saving reports."""
        report_dir = os.getenv('REPORT_OUTPUT_DIR', './reports')
        path = Path(report_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def report_format(self) -> str:
        """Report output format (html, text, json)."""
        return os.getenv('REPORT_FORMAT', 'html')

    @property
    def report_email_recipient(self) -> Optional[str]:
        """Email address to send reports to."""
        return os.getenv('REPORT_EMAIL_RECIPIENT')

    @property
    def report_include_debug_info(self) -> bool:
        """Whether to include debug information in reports."""
        return os.getenv('REPORT_INCLUDE_DEBUG_INFO', 'false').lower() == 'true'

    # ==================== Logging Configuration ====================

    @property
    def log_level(self) -> str:
        """Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)."""
        return os.getenv('LOG_LEVEL', 'INFO').upper()

    @property
    def log_dir(self) -> Path:
        """Directory for log files."""
        log_dir = os.getenv('LOG_DIR', './logs')
        path = Path(log_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def log_max_bytes(self) -> int:
        """Maximum size of log file before rotation (in bytes)."""
        return int(os.getenv('LOG_MAX_BYTES', '10485760'))  # 10MB default

    @property
    def log_backup_count(self) -> int:
        """Number of backup log files to keep."""
        return int(os.getenv('LOG_BACKUP_COUNT', '5'))

    @property
    def log_to_console(self) -> bool:
        """Whether to also log to console."""
        return os.getenv('LOG_TO_CONSOLE', 'true').lower() == 'true'

    # ==================== Scheduling Configuration ====================

    @property
    def timezone(self) -> pytz.tzinfo.BaseTzInfo:
        """Timezone for scheduling (default: America/New_York for EST)."""
        tz_name = os.getenv('TIMEZONE', 'America/New_York')
        try:
            return pytz.timezone(tz_name)
        except pytz.exceptions.UnknownTimeZoneError:
            print(f"Warning: Unknown timezone '{tz_name}', using America/New_York")
            return pytz.timezone('America/New_York')

    @property
    def scheduled_run_time(self) -> str:
        """Scheduled run time (24-hour format, e.g., '09:00')."""
        return os.getenv('SCHEDULED_RUN_TIME', '09:00')

    # ==================== State Management ====================

    @property
    def state_file_path(self) -> Path:
        """Path to file tracking last execution time."""
        config_dir = Path(__file__).parent.parent / 'config'
        config_dir.mkdir(parents=True, exist_ok=True)
        return config_dir / 'last_run.json'

    # ==================== General Settings ====================

    @property
    def dry_run(self) -> bool:
        """Dry run mode - don't mark emails as read or make changes."""
        return os.getenv('DRY_RUN', 'false').lower() == 'true'

    @property
    def max_parts_per_run(self) -> int:
        """Maximum number of parts to investigate per run."""
        return int(os.getenv('MAX_PARTS_PER_RUN', '100'))

    @property
    def api_retry_attempts(self) -> int:
        """Number of times to retry failed API calls."""
        return int(os.getenv('API_RETRY_ATTEMPTS', '3'))

    @property
    def api_retry_delay(self) -> float:
        """Delay between API retry attempts (seconds)."""
        return float(os.getenv('API_RETRY_DELAY', '2.0'))

    # ==================== Helper Methods ====================

    def to_dict(self) -> Dict[str, Any]:
        """Export configuration as dictionary (excluding sensitive data)."""
        return {
            'claude_model': self.claude_model,
            'jules_use_mock': self.jules_use_mock,
            'windchill_use_mock': self.windchill_use_mock,
            'databricks_email_sender': self.databricks_email_sender,
            'email_check_hours_back': self.email_check_hours_back,
            'report_format': self.report_format,
            'log_level': self.log_level,
            'timezone': str(self.timezone),
            'scheduled_run_time': self.scheduled_run_time,
            'dry_run': self.dry_run,
            'max_parts_per_run': self.max_parts_per_run
        }

    def __repr__(self) -> str:
        """String representation."""
        config_dict = self.to_dict()
        config_str = '\n'.join(f"  {k}: {v}" for k, v in config_dict.items())
        return f"Config(\n{config_str}\n)"


# Global configuration instance
_config_instance: Optional[Config] = None


def get_config() -> Config:
    """
    Get global configuration instance (singleton pattern).

    Returns:
        Config instance
    """
    global _config_instance
    if _config_instance is None:
        _config_instance = Config()
    return _config_instance


def reload_config(env_file: Optional[str] = None):
    """
    Reload configuration (useful for testing or when .env changes).

    Args:
        env_file: Optional path to .env file
    """
    global _config_instance
    _config_instance = Config(env_file=env_file)


if __name__ == "__main__":
    # Test configuration loading
    try:
        config = get_config()
        print("Configuration loaded successfully!")
        print("=" * 60)
        print(config)
        print("=" * 60)

        # Check for potential issues
        warnings = []

        if config.jules_use_mock:
            warnings.append("⚠ Jules API is using MOCK responses (set JULES_USE_MOCK=false for production)")

        if config.windchill_use_mock:
            warnings.append("⚠ Windchill API is using MOCK responses (set WINDCHILL_USE_MOCK=false for production)")

        if not config.microsoft_graph_client_id:
            warnings.append("⚠ Microsoft Graph credentials not configured (email access will fail)")

        if warnings:
            print("\nWarnings:")
            for warning in warnings:
                print(f"  {warning}")

        print("\n✓ Configuration validation passed!")

    except ConfigurationError as e:
        print(f"✗ Configuration Error: {e}")
        print("\nPlease check your .env file and ensure all required variables are set.")
        print("See .env.example for reference.")
