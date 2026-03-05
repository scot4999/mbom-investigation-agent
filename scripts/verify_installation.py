"""
Installation Verification Script

Runs a series of checks to verify the MBOM Investigation Agent is properly installed.
"""

import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

def print_header(text):
    """Print a section header."""
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70)

def print_check(text, passed, details=None):
    """Print a check result."""
    # Use simple characters for Windows compatibility
    status = "[OK]" if passed else "[FAIL]"
    # Skip color codes for Windows compatibility
    print(f"{status} {text}")
    if details:
        print(f"    {details}")

def main():
    """Run all verification checks."""
    print_header("MBOM Investigation Agent - Installation Verification")

    all_passed = True

    # Check 1: Python version
    print_header("1. Python Environment")
    python_version = sys.version_info
    passed = python_version >= (3, 10)
    print_check(
        f"Python version {python_version.major}.{python_version.minor}.{python_version.micro}",
        passed,
        "Requires Python 3.10 or higher" if not passed else None
    )
    all_passed = all_passed and passed

    # Check 2: Required modules
    print_header("2. Python Dependencies")

    required_modules = [
        ('anthropic', 'Anthropic Claude API'),
        ('requests', 'HTTP client'),
        ('bs4', 'BeautifulSoup HTML parser'),
        ('dotenv', 'python-dotenv'),
        ('pytz', 'Timezone support'),
        ('azure.identity', 'Azure authentication')
    ]

    for module_name, description in required_modules:
        try:
            __import__(module_name)
            print_check(f"{description} ({module_name})", True)
        except ImportError:
            print_check(f"{description} ({module_name})", False, "Not installed")
            all_passed = False

    # Check 3: Project structure
    print_header("3. Project Structure")

    project_root = Path(__file__).parent.parent

    required_dirs = [
        'src',
        'config',
        'logs',
        'reports',
        'docs',
        'scripts',
        'tests'
    ]

    for dir_name in required_dirs:
        dir_path = project_root / dir_name
        passed = dir_path.exists() and dir_path.is_dir()
        print_check(f"Directory: {dir_name}/", passed)
        all_passed = all_passed and passed

    # Check 4: Source files
    print_header("4. Source Code Files")

    required_files = [
        'src/mbom_investigation_agent.py',
        'src/config.py',
        'src/logging_config.py',
        'src/email_client_msgraph.py',
        'src/email_parser.py',
        'src/jules_client.py',
        'src/windchill_client.py',
        'src/claude_investigator.py',
        'src/report_generator.py',
        'src/state_manager.py',
        'src/mock_api_responses.py'
    ]

    for file_path in required_files:
        full_path = project_root / file_path
        passed = full_path.exists() and full_path.is_file()
        print_check(f"File: {file_path}", passed)
        all_passed = all_passed and passed

    # Check 5: Configuration
    print_header("5. Configuration")

    env_file = project_root / '.env'
    env_example = project_root / '.env.example'

    print_check(".env.example exists", env_example.exists())

    if env_file.exists():
        print_check(".env file exists", True, "Configuration file found")

        # Try to load config
        try:
            from config import get_config
            config = get_config()
            print_check("Configuration loads successfully", True)

            # Check key settings
            has_api_key = bool(config.anthropic_api_key)
            print_check("ANTHROPIC_API_KEY is set", has_api_key,
                       None if has_api_key else "Required for Claude AI")

            print_check(f"Jules mock mode: {config.jules_use_mock}", True,
                       "Set to false when ready for production")
            print_check(f"Windchill mock mode: {config.windchill_use_mock}", True,
                       "Set to false when ready for production")

        except Exception as e:
            print_check("Configuration loads successfully", False, str(e))
            all_passed = False
    else:
        print_check(".env file exists", False, "Copy .env.example to .env and configure")
        all_passed = False

    # Check 6: Module imports
    print_header("6. Module Imports")

    modules_to_test = [
        ('config', 'Configuration management'),
        ('logging_config', 'Logging infrastructure'),
        ('email_parser', 'Email parser'),
        ('jules_client', 'Jules API client'),
        ('windchill_client', 'Windchill API client'),
        ('claude_investigator', 'Claude investigator'),
        ('report_generator', 'Report generator'),
        ('state_manager', 'State manager')
    ]

    for module_name, description in modules_to_test:
        try:
            __import__(module_name)
            print_check(f"{description}", True)
        except Exception as e:
            print_check(f"{description}", False, str(e))
            all_passed = False

    # Final summary
    print_header("Verification Summary")

    if all_passed:
        print("\n[SUCCESS] All checks passed!")
        print("\nThe MBOM Investigation Agent is properly installed.")
        print("\nNext steps:")
        print("  1. Configure .env with your API credentials")
        print("  2. Test email access: python scripts/test_email_access.py")
        print("  3. Run a dry-run: python src/mbom_investigation_agent.py --dry-run --part-number TEST-001")
        print("  4. Review the generated report in reports/")
        print("  5. Set up scheduling: .\\scripts\\setup_scheduler.ps1")
    else:
        print("\n[FAILED] Some checks failed.")
        print("\nPlease fix the issues above before running the agent.")
        print("\nFor help, see:")
        print("  - README.md for full documentation")
        print("  - QUICKSTART.md for setup instructions")
        print("  - docs/ directory for detailed guides")

    print("\n" + "=" * 70 + "\n")

    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())
