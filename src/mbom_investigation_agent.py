"""
MBOM Investigation Agent - Main Orchestration Script

Automated agent that:
1. Reads emails from Databricks about missing MBOM parts
2. Investigates each part by checking Jules MBOM and Windchill EBOM
3. Uses Claude AI to generate intelligent recommendations
4. Produces actionable reports

Usage:
    python mbom_investigation_agent.py [--dry-run] [--part-number PN]
"""

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import uuid

# Add src to path if needed
sys.path.insert(0, str(Path(__file__).parent))

from config import get_config, ConfigurationError
from logging_config import LogManager, get_main_logger
from state_manager import StateManager
from email_client_msgraph import MSGraphEmailClient
from email_parser import EmailParser, PartNumberData
from jules_client import JulesClient
from windchill_client import WindchillClient
from claude_investigator import ClaudeInvestigator
from report_generator import ReportGenerator


class MBOMInvestigationAgent:
    """Main orchestration class for the MBOM Investigation Agent."""

    def __init__(self, dry_run: bool = False):
        """
        Initialize the agent.

        Args:
            dry_run: If True, don't mark emails as read or make permanent changes
        """
        self.dry_run = dry_run
        self.config = get_config()
        self.logger = get_main_logger()
        self.run_id = str(uuid.uuid4())[:8]

        # Initialize state manager
        self.state_manager = StateManager()

        # Initialize clients (will be created on demand)
        self.email_client: Optional[MSGraphEmailClient] = None
        self.jules_client: Optional[JulesClient] = None
        self.windchill_client: Optional[WindchillClient] = None
        self.claude_investigator: Optional[ClaudeInvestigator] = None
        self.report_generator: Optional[ReportGenerator] = None

        self.logger.info(f"MBOM Investigation Agent initialized (Run ID: {self.run_id}, Dry Run: {dry_run})")

    def run(self, part_numbers: Optional[List[str]] = None, file_path: Optional[str] = None) -> str:
        """
        Main execution method.

        Args:
            part_numbers: Optional list of specific part numbers to investigate
            file_path: Optional path to CSV/Excel file with part numbers
                      (if None and no part_numbers, fetches from email)

        Returns:
            Path to generated report
        """
        start_time = time.time()
        input_file_path = None  # Track if we're processing from a file for Excel output

        try:
            LogManager.log_execution_start(self.run_id)
            self.state_manager.mark_run_start(self.run_id)

            # Step 1: Get part numbers to investigate
            if part_numbers:
                self.logger.info(f"Investigating {len(part_numbers)} provided part numbers")
                parts_to_investigate = [
                    PartNumberData(part_number=pn) for pn in part_numbers
                ]
            elif file_path:
                self.logger.info(f"Reading part numbers from file: {file_path}")
                parts_to_investigate = self._fetch_parts_from_file(file_path)
                input_file_path = file_path  # Save for Excel output
            else:
                parts_to_investigate = self._fetch_parts_from_email()

            if not parts_to_investigate:
                self.logger.warning("No parts to investigate")
                return None

            # Limit parts per run
            max_parts = self.config.max_parts_per_run
            if len(parts_to_investigate) > max_parts:
                self.logger.warning(f"Limiting investigation to {max_parts} parts (found {len(parts_to_investigate)})")
                parts_to_investigate = parts_to_investigate[:max_parts]

            # Step 2: Investigate each part
            self.logger.info(f"Starting investigation of {len(parts_to_investigate)} parts")
            investigations = []

            for i, part_data in enumerate(parts_to_investigate, 1):
                self.logger.info(f"Investigating part {i}/{len(parts_to_investigate)}: {part_data.part_number}")

                result = self._investigate_part(part_data)
                investigations.append(result)

                # Log progress
                LogManager.log_part_investigation(
                    part_number=result['part_number'],
                    found_in_jules=result['found_in_jules'],
                    found_in_windchill=result['found_in_windchill'],
                    recommendation=result.get('recommendations', [None])[0]
                )

            # Step 3: Generate report
            duration = time.time() - start_time
            metadata = {
                'run_id': self.run_id,
                'duration': f"{duration:.2f} seconds",
                'parts_investigated': len(investigations),
                'dry_run': self.dry_run
            }

            self.logger.info("Generating investigation report...")
            report_path = self._generate_report(investigations, metadata)

            # Also generate Excel report if input was from Excel/CSV file
            if input_file_path:
                self.logger.info("Generating Excel report with investigation results...")
                excel_report_path = self._generate_excel_report(investigations, input_file_path, metadata)
                self.logger.info(f"Excel report generated: {excel_report_path}")

            # Step 4: Mark as complete
            self.state_manager.mark_run_complete(
                success=True,
                parts_investigated=len(investigations)
            )

            LogManager.log_execution_end(self.run_id, duration)

            self.logger.info(f"Investigation complete! Report: {report_path}")

            return report_path

        except Exception as e:
            duration = time.time() - start_time
            self.logger.error(f"Investigation failed: {e}", exc_info=True)

            self.state_manager.mark_run_complete(
                success=False,
                parts_investigated=0,
                error=str(e)
            )

            LogManager.log_execution_end(self.run_id, duration)

            raise

    def _fetch_parts_from_file(self, file_path: str) -> List[PartNumberData]:
        """
        Fetch part numbers from Excel/CSV file.

        Args:
            file_path: Path to Excel or CSV file

        Returns:
            List of PartNumberData objects
        """
        from excel_reader import read_parts_from_file

        try:
            parts = read_parts_from_file(file_path)
            self.logger.info(f"Successfully read {len(parts)} part numbers from file")
            return parts
        except Exception as e:
            self.logger.error(f"Failed to read file {file_path}: {e}")
            raise

    def _fetch_parts_from_email(self) -> List[PartNumberData]:
        """
        Fetch part numbers from Databricks emails.

        Returns:
            List of PartNumberData objects
        """
        self.logger.info("Fetching emails from Databricks...")

        # Initialize email client if needed
        if not self.email_client:
            try:
                self.email_client = MSGraphEmailClient()
            except Exception as e:
                self.logger.error(f"Failed to initialize email client: {e}")
                raise

        # Determine how far back to check
        since_time = self.state_manager.should_check_emails_since(
            default_hours_back=self.config.email_check_hours_back,
            tz=self.config.timezone
        )

        self.logger.info(f"Checking for emails since: {since_time}")

        # Fetch emails
        try:
            emails = self.email_client.get_emails_from_sender(
                sender_email=self.config.databricks_email_sender,
                hours_back=self.config.email_check_hours_back,
                include_read=self.config.email_include_read
            )

            LogManager.log_email_access("fetch", count=len(emails), details=f"Since {since_time}")

            if not emails:
                self.logger.info("No new emails found")
                return []

            # Parse emails
            all_parts = []

            for email in emails:
                email_id = email.get('id')
                subject = email.get('subject', 'No subject')

                self.logger.info(f"Processing email: {subject}")

                # Get full email body
                full_email = self.email_client.get_email_body(email_id)
                body = full_email.get('body', {})
                content = body.get('content', '')
                content_type = body.get('contentType', 'html').lower()

                # Parse email
                try:
                    parts = EmailParser.parse_email_html(
                        content,
                        email_subject=subject,
                        email_date=datetime.fromisoformat(email.get('receivedDateTime', '').replace('Z', '+00:00'))
                    )

                    self.logger.info(f"Extracted {len(parts)} part numbers from email")
                    all_parts.extend(parts)

                    # Mark as read if not dry run
                    if not self.dry_run and self.config.email_mark_as_read:
                        self.email_client.mark_email_as_read(email_id)
                        LogManager.log_email_access("mark_read", count=1, details=email_id)

                except Exception as e:
                    self.logger.error(f"Failed to parse email {email_id}: {e}")
                    continue

            LogManager.log_email_access("parse", count=len(all_parts), details="Parts extracted")

            return all_parts

        except Exception as e:
            self.logger.error(f"Failed to fetch emails: {e}")
            raise

    def _investigate_part(self, part_data) -> Dict:
        """
        Investigate a single part number with EBOM parent context.

        Args:
            part_data: PartNumberData object with part number and expected parent

        Returns:
            Investigation results dictionary
        """
        # Extract part number and expected parent from EBOM
        if isinstance(part_data, str):
            # Handle backward compatibility if just a string is passed
            part_number = part_data
            expected_parent = None
        else:
            part_number = part_data.part_number
            expected_parent = part_data.parent_part_number_in_ebom

        # Initialize clients if needed
        if not self.jules_client:
            self.jules_client = JulesClient()

        if not self.windchill_client:
            self.windchill_client = WindchillClient()

        if not self.claude_investigator:
            self.claude_investigator = ClaudeInvestigator()

        # 1. Search Jules MBOM for part anywhere in the tree
        self.logger.info(f"Searching Jules MBOM for {part_number} in all locations")
        jules_search_results = self.jules_client.search_part(part_number)

        # 2. Check if expected EBOM parent exists in Jules
        parent_exists_in_jules = False
        if expected_parent:
            self.logger.info(f"Verifying expected parent {expected_parent} exists in Jules")
            parent_exists_in_jules = self.jules_client.verify_parent_exists(expected_parent)

        # 3. Get expected parent's children in Jules (if parent exists)
        jules_parent_children = None
        if expected_parent and parent_exists_in_jules:
            self.logger.info(f"Getting children of expected parent {expected_parent}")
            jules_parent_children = self.jules_client.get_child_components(expected_parent)

        # 4. Get EBOM structure for the part
        self.logger.info(f"Querying Windchill EBOM for {part_number}")
        windchill_data = self.windchill_client.get_ebom_structure(part_number)

        # 5. Get EBOM structure for expected parent (if provided)
        windchill_parent_data = None
        if expected_parent:
            self.logger.info(f"Querying Windchill EBOM for expected parent {expected_parent}")
            windchill_parent_data = self.windchill_client.get_ebom_structure(expected_parent)

        # 6. Use Claude to analyze with full context
        self.logger.info(f"Running Claude analysis for {part_number} with EBOM parent context")
        investigation = self.claude_investigator.investigate_part_with_context(
            part_number=part_number,
            expected_parent=expected_parent,
            jules_search_results=jules_search_results,
            parent_exists_in_jules=parent_exists_in_jules,
            jules_parent_children=jules_parent_children,
            windchill_data=windchill_data,
            windchill_parent_data=windchill_parent_data
        )

        return investigation

    def _generate_report(self, investigations: List[Dict], metadata: Dict) -> str:
        """
        Generate investigation report.

        Args:
            investigations: List of investigation results
            metadata: Report metadata

        Returns:
            Path to generated report
        """
        if not self.report_generator:
            self.report_generator = ReportGenerator()

        return self.report_generator.generate_report(investigations, metadata)

    def _generate_excel_report(self, investigations: List[Dict], original_file_path: str, metadata: Dict) -> str:
        """
        Generate Excel report with investigation results.

        Args:
            investigations: List of investigation results
            original_file_path: Path to original input Excel file
            metadata: Report metadata

        Returns:
            Path to generated Excel report
        """
        if not self.report_generator:
            self.report_generator = ReportGenerator()

        return self.report_generator.generate_excel_report(investigations, original_file_path, metadata)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="MBOM Investigation Agent - Automated manufacturing data quality tool"
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help="Run without marking emails as read or making permanent changes"
    )
    parser.add_argument(
        '--part-number',
        type=str,
        action='append',
        dest='part_numbers',
        help="Investigate specific part number(s). Can be specified multiple times."
    )
    parser.add_argument(
        '--file',
        type=str,
        help="Path to CSV/Excel file containing part numbers (alternative to email)"
    )
    parser.add_argument(
        '--log-level',
        type=str,
        default='INFO',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help="Set logging level (default: INFO)"
    )

    args = parser.parse_args()

    # Initialize logging
    try:
        config = get_config()
        LogManager.initialize(
            log_dir=str(config.log_dir),
            log_level=args.log_level,
            max_bytes=config.log_max_bytes,
            backup_count=config.log_backup_count,
            log_to_console=config.log_to_console
        )
    except ConfigurationError as e:
        print(f"Configuration Error: {e}")
        print("\nPlease check your .env file and ensure all required variables are set.")
        return 1

    logger = get_main_logger()

    # Print startup banner
    logger.info("=" * 70)
    logger.info("MBOM Investigation Agent Starting")
    logger.info("=" * 70)

    if args.dry_run:
        logger.info("🔶 DRY RUN MODE - No permanent changes will be made")

    # Create and run agent
    try:
        agent = MBOMInvestigationAgent(dry_run=args.dry_run)

        report_path = agent.run(part_numbers=args.part_numbers, file_path=args.file)

        if report_path:
            logger.info("=" * 70)
            logger.info(f"✅ SUCCESS - Report generated: {report_path}")
            logger.info("=" * 70)
            print(f"\n✅ Investigation complete! Report saved to:\n   {report_path}\n")
            return 0
        else:
            logger.info("=" * 70)
            logger.info("⚠️  No parts to investigate")
            logger.info("=" * 70)
            print("\n⚠️  No parts found to investigate.\n")
            return 0

    except KeyboardInterrupt:
        logger.info("Investigation cancelled by user")
        print("\n\n⚠️  Investigation cancelled by user\n")
        return 130

    except Exception as e:
        logger.error(f"Investigation failed: {e}", exc_info=True)
        print(f"\n❌ Investigation failed: {e}\n")
        print("Check logs for details:\n")
        print(f"   {config.log_dir}/errors.log\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
