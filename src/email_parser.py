"""
Email Parser Module

Extracts part numbers and relevant data from HTML email tables sent by Databricks.
"""

from typing import List, Dict, Optional, Any
from bs4 import BeautifulSoup, Tag
import re
from datetime import datetime


class EmailParseError(Exception):
    """Raised when email parsing fails."""
    pass


class PartNumberData:
    """Represents a part number extracted from an email."""

    def __init__(
        self,
        part_number: str,
        parent_part_number_in_ebom: Optional[str] = None,
        row_data: Optional[Dict[str, Any]] = None,
        email_subject: Optional[str] = None,
        email_date: Optional[datetime] = None
    ):
        """
        Initialize part number data.

        Args:
            part_number: The part number
            parent_part_number_in_ebom: Expected parent part per EBOM structure
            row_data: Complete row data from the table
            email_subject: Subject of the email
            email_date: Date the email was received
        """
        self.part_number = part_number.strip()
        self.parent_part_number_in_ebom = parent_part_number_in_ebom.strip() if parent_part_number_in_ebom else None
        self.row_data = row_data or {}
        self.email_subject = email_subject
        self.email_date = email_date

    def __repr__(self) -> str:
        """String representation."""
        return f"PartNumberData('{self.part_number}')"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'part_number': self.part_number,
            'parent_part_number_in_ebom': self.parent_part_number_in_ebom,
            'row_data': self.row_data,
            'email_subject': self.email_subject,
            'email_date': self.email_date.isoformat() if self.email_date else None
        }


class EmailParser:
    """Parser for extracting part numbers from Databricks HTML emails."""

    # Common part number patterns (adjust based on your part number format)
    PART_NUMBER_PATTERNS = [
        r'\b[A-Z0-9]{3,}-[A-Z0-9]{3,}\b',  # Format: ABC-123
        r'\b[A-Z]{2,}\d{4,}\b',             # Format: AB1234
        r'\b\d{5,}\b',                       # Format: 12345 (5+ digits)
    ]

    # Column names that likely contain part numbers
    PART_NUMBER_COLUMN_NAMES = [
        'part_number',
        'part_num',
        'partnumber',
        'part',
        'part_id',
        'item_number',
        'item_num',
        'item',
        'material_number',
        'material_num',
        'material'
    ]

    @staticmethod
    def parse_email_html(
        html_content: str,
        email_subject: Optional[str] = None,
        email_date: Optional[datetime] = None
    ) -> List[PartNumberData]:
        """
        Parse HTML email content to extract part numbers.

        Args:
            html_content: HTML content of the email
            email_subject: Subject line of the email
            email_date: Date the email was received

        Returns:
            List of PartNumberData objects

        Raises:
            EmailParseError: If parsing fails
        """
        try:
            soup = BeautifulSoup(html_content, 'html.parser')

            # Try multiple strategies to find tables
            tables = soup.find_all('table')

            if not tables:
                raise EmailParseError("No tables found in email HTML")

            part_numbers = []

            # Process each table
            for table in tables:
                extracted = EmailParser._extract_from_table(
                    table,
                    email_subject=email_subject,
                    email_date=email_date
                )
                part_numbers.extend(extracted)

            if not part_numbers:
                raise EmailParseError("No part numbers found in email tables")

            # Remove duplicates while preserving order
            seen = set()
            unique_parts = []
            for part in part_numbers:
                if part.part_number not in seen:
                    seen.add(part.part_number)
                    unique_parts.append(part)

            return unique_parts

        except Exception as e:
            if isinstance(e, EmailParseError):
                raise
            raise EmailParseError(f"Failed to parse email HTML: {str(e)}")

    @staticmethod
    def _extract_from_table(
        table: Tag,
        email_subject: Optional[str] = None,
        email_date: Optional[datetime] = None
    ) -> List[PartNumberData]:
        """
        Extract part numbers from a single HTML table.

        Args:
            table: BeautifulSoup table element
            email_subject: Email subject
            email_date: Email date

        Returns:
            List of PartNumberData objects
        """
        part_numbers = []

        # Find headers
        headers = []
        header_row = table.find('thead')
        if header_row:
            header_cells = header_row.find_all(['th', 'td'])
        else:
            # Try first row as headers
            first_row = table.find('tr')
            if first_row:
                header_cells = first_row.find_all(['th', 'td'])
            else:
                header_cells = []

        headers = [cell.get_text(strip=True).lower() for cell in header_cells]

        # Find part number column index
        part_col_idx = EmailParser._find_part_number_column(headers)

        # Extract rows
        rows = table.find_all('tr')

        for row in rows[1:]:  # Skip header row
            cells = row.find_all(['td', 'th'])

            if not cells:
                continue

            # Extract cell values
            cell_values = [cell.get_text(strip=True) for cell in cells]

            # Create row data dictionary
            row_data = {}
            for i, value in enumerate(cell_values):
                header_name = headers[i] if i < len(headers) else f'column_{i}'
                row_data[header_name] = value

            # Extract part number
            part_number = None

            if part_col_idx is not None and part_col_idx < len(cell_values):
                # Use specific column
                part_number = cell_values[part_col_idx]
            else:
                # Try to find part number in any cell
                for value in cell_values:
                    if EmailParser._looks_like_part_number(value):
                        part_number = value
                        break

            if part_number and part_number.strip():
                part_data = PartNumberData(
                    part_number=part_number,
                    row_data=row_data,
                    email_subject=email_subject,
                    email_date=email_date
                )
                part_numbers.append(part_data)

        return part_numbers

    @staticmethod
    def _find_part_number_column(headers: List[str]) -> Optional[int]:
        """
        Find the index of the part number column in headers.

        Args:
            headers: List of header names (lowercase)

        Returns:
            Index of part number column, or None if not found
        """
        for i, header in enumerate(headers):
            for pattern in EmailParser.PART_NUMBER_COLUMN_NAMES:
                if pattern in header.lower().replace(' ', '_').replace('-', '_'):
                    return i
        return None

    @staticmethod
    def _looks_like_part_number(value: str) -> bool:
        """
        Check if a string looks like a part number.

        Args:
            value: String to check

        Returns:
            True if it matches part number patterns
        """
        if not value or len(value) < 3:
            return False

        # Check against known patterns
        for pattern in EmailParser.PART_NUMBER_PATTERNS:
            if re.match(pattern, value):
                return True

        # Additional heuristics
        # Must have at least one letter and one digit
        has_letter = any(c.isalpha() for c in value)
        has_digit = any(c.isdigit() for c in value)

        if has_letter and has_digit and len(value) >= 5:
            return True

        return False

    @staticmethod
    def parse_plain_text_table(
        text_content: str,
        email_subject: Optional[str] = None,
        email_date: Optional[datetime] = None
    ) -> List[PartNumberData]:
        """
        Parse plain text email with ASCII table.

        Args:
            text_content: Plain text content
            email_subject: Email subject
            email_date: Email date

        Returns:
            List of PartNumberData objects
        """
        part_numbers = []
        lines = text_content.split('\n')

        for line in lines:
            # Skip separator lines (e.g., "----", "====")
            if not line.strip() or set(line.strip()) <= {'-', '=', '|', '+', ' '}:
                continue

            # Split by common delimiters
            cells = re.split(r'[|\t]', line)
            cells = [c.strip() for c in cells if c.strip()]

            # Look for part numbers in cells
            for cell in cells:
                if EmailParser._looks_like_part_number(cell):
                    part_data = PartNumberData(
                        part_number=cell,
                        email_subject=email_subject,
                        email_date=email_date
                    )
                    part_numbers.append(part_data)

        # Remove duplicates
        seen = set()
        unique_parts = []
        for part in part_numbers:
            if part.part_number not in seen:
                seen.add(part.part_number)
                unique_parts.append(part)

        return unique_parts


def parse_email_body(
    body_content: str,
    content_type: str = 'html',
    email_subject: Optional[str] = None,
    email_date: Optional[datetime] = None
) -> List[PartNumberData]:
    """
    Convenience function to parse email body.

    Args:
        body_content: Email body content
        content_type: 'html' or 'text'
        email_subject: Email subject
        email_date: Email date

    Returns:
        List of PartNumberData objects
    """
    if content_type.lower() == 'html':
        return EmailParser.parse_email_html(
            body_content,
            email_subject=email_subject,
            email_date=email_date
        )
    else:
        return EmailParser.parse_plain_text_table(
            body_content,
            email_subject=email_subject,
            email_date=email_date
        )


if __name__ == "__main__":
    # Test with sample HTML
    sample_html = """
    <html>
    <body>
        <h1>Databricks Alert: Missing MBOM Parts</h1>
        <p>The following parts are missing from the MBOM:</p>
        <table border="1">
            <thead>
                <tr>
                    <th>Part Number</th>
                    <th>Description</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td>TEST-001</td>
                    <td>Test Widget Assembly</td>
                    <td>Missing</td>
                </tr>
                <tr>
                    <td>TEST-002</td>
                    <td>Another Component</td>
                    <td>Missing</td>
                </tr>
                <tr>
                    <td>AB12345</td>
                    <td>Part with different format</td>
                    <td>Missing</td>
                </tr>
            </tbody>
        </table>
    </body>
    </html>
    """

    print("Email Parser Test")
    print("=" * 60)

    try:
        parts = EmailParser.parse_email_html(
            sample_html,
            email_subject="Test Email",
            email_date=datetime.now()
        )

        print(f"✓ Successfully parsed {len(parts)} part numbers:\n")

        for i, part in enumerate(parts, 1):
            print(f"{i}. {part.part_number}")
            print(f"   Row data: {part.row_data}")
            print()

    except EmailParseError as e:
        print(f"✗ Parse error: {e}")

    print("=" * 60)

    # Test plain text parsing
    sample_text = """
    Missing MBOM Parts Report

    Part Number | Description       | Status
    ------------|-------------------|--------
    TEST-003    | Component A       | Missing
    TEST-004    | Component B       | Missing
    """

    print("\nPlain Text Parser Test")
    print("=" * 60)

    parts_text = EmailParser.parse_plain_text_table(sample_text)
    print(f"✓ Successfully parsed {len(parts_text)} part numbers from plain text:\n")

    for i, part in enumerate(parts_text, 1):
        print(f"{i}. {part.part_number}")

    print("=" * 60)
