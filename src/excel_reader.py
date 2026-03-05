"""
Excel Reader Module

Reads part numbers from Excel files as an alternative to email parsing.
"""

from typing import List, Optional
from datetime import datetime
from pathlib import Path
import csv

from email_parser import PartNumberData


class ExcelReader:
    """Reads part numbers from Excel/CSV files."""

    @staticmethod
    def read_from_csv(file_path: str) -> List[PartNumberData]:
        """
        Read part numbers from CSV file.

        Expected CSV format:
        part_number,description,status,notes
        TEST-001,Widget Assembly,Missing,Found in EBOM
        TEST-002,Component,Missing,

        Args:
            file_path: Path to CSV file

        Returns:
            List of PartNumberData objects
        """
        parts = []
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        try:
            with open(file_path, 'r', encoding='utf-8-sig') as f:  # utf-8-sig handles BOM
                reader = csv.DictReader(f)

                for row in reader:
                    # Get part number from various possible column names
                    part_number = (
                        row.get('part_number') or
                        row.get('Part Number') or
                        row.get('PartNumber') or
                        row.get('part_num') or
                        row.get('Part Num')
                    )

                    if not part_number or not part_number.strip():
                        continue  # Skip empty rows

                    # Get parent part number from EBOM if available
                    parent_part = (
                        row.get('parent_part_number_in_ebom') or
                        row.get('Parent Part Number In EBOM') or
                        row.get('parent_part_number') or
                        row.get('Parent Part Number') or
                        row.get('ebom_parent') or
                        row.get('EBOM Parent')
                    )

                    part_data = PartNumberData(
                        part_number=part_number.strip(),
                        parent_part_number_in_ebom=parent_part.strip() if parent_part else None,
                        row_data=dict(row),
                        email_subject=f"Excel Import: {file_path.name}",
                        email_date=datetime.now()
                    )
                    parts.append(part_data)

            return parts

        except Exception as e:
            raise Exception(f"Failed to read CSV file: {e}")

    @staticmethod
    def read_from_excel(file_path: str) -> List[PartNumberData]:
        """
        Read part numbers from Excel file (.xlsx).

        Requires: pip install openpyxl

        Args:
            file_path: Path to Excel file

        Returns:
            List of PartNumberData objects
        """
        try:
            import openpyxl
        except ImportError:
            raise ImportError(
                "openpyxl is required to read Excel files. "
                "Install with: pip install openpyxl"
            )

        parts = []
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        try:
            workbook = openpyxl.load_workbook(file_path, read_only=True)
            sheet = workbook.active

            # Get headers from first row
            headers = []
            for cell in sheet[1]:
                headers.append(str(cell.value).lower().strip() if cell.value else '')

            # Find part_number column
            part_col_idx = None
            for idx, header in enumerate(headers):
                if any(name in header for name in ['part_number', 'part number', 'partnumber', 'part_num']):
                    part_col_idx = idx
                    break

            if part_col_idx is None:
                raise ValueError(
                    "Could not find 'part_number' column. "
                    "Please ensure your Excel has a column named 'part_number' or 'Part Number'"
                )

            # Find parent_part_number_in_ebom column
            parent_col_idx = None
            for idx, header in enumerate(headers):
                if any(name in header for name in [
                    'parent_part_number_in_ebom', 'parent part number in ebom',
                    'parent_part_number', 'parent part number',
                    'ebom_parent', 'ebom parent'
                ]):
                    parent_col_idx = idx
                    break

            # Read data rows
            for row in sheet.iter_rows(min_row=2, values_only=True):
                if not row or len(row) <= part_col_idx:
                    continue

                part_number = row[part_col_idx]
                if not part_number:
                    continue

                # Get parent part number from EBOM if available
                parent_part = None
                if parent_col_idx is not None and len(row) > parent_col_idx:
                    parent_part = row[parent_col_idx]
                    if parent_part:
                        parent_part = str(parent_part).strip()

                # Build row data dictionary
                row_data = {}
                for idx, value in enumerate(row):
                    header_name = headers[idx] if idx < len(headers) else f'column_{idx}'
                    row_data[header_name] = str(value) if value is not None else ''

                part_data = PartNumberData(
                    part_number=str(part_number).strip(),
                    parent_part_number_in_ebom=parent_part,
                    row_data=row_data,
                    email_subject=f"Excel Import: {file_path.name}",
                    email_date=datetime.now()
                )
                parts.append(part_data)

            workbook.close()
            return parts

        except Exception as e:
            raise Exception(f"Failed to read Excel file: {e}")


def read_parts_from_file(file_path: str) -> List[PartNumberData]:
    """
    Auto-detect file type and read part numbers.

    Supports: .csv, .xlsx, .xls

    Args:
        file_path: Path to file

    Returns:
        List of PartNumberData objects
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    # Detect file type by extension
    ext = file_path.suffix.lower()

    if ext == '.csv':
        return ExcelReader.read_from_csv(str(file_path))
    elif ext in ['.xlsx', '.xls']:
        return ExcelReader.read_from_excel(str(file_path))
    else:
        raise ValueError(
            f"Unsupported file type: {ext}. "
            "Supported formats: .csv, .xlsx, .xls"
        )


if __name__ == "__main__":
    # Test the Excel reader
    import sys

    print("Excel Reader Test")
    print("=" * 60)

    # Create a sample CSV for testing
    sample_csv = Path("sample_parts.csv")
    with open(sample_csv, 'w', newline='') as f:
        f.write("part_number,description,status\n")
        f.write("TEST-001,Widget Assembly,Missing\n")
        f.write("TEST-002,Component,Missing\n")
        f.write("TEST-003,Subassembly,Missing\n")

    print(f"Created sample file: {sample_csv}")

    # Test reading
    try:
        parts = read_parts_from_file(str(sample_csv))
        print(f"\n✓ Successfully read {len(parts)} part numbers:\n")

        for i, part in enumerate(parts, 1):
            print(f"{i}. {part.part_number}")
            if part.row_data.get('description'):
                print(f"   Description: {part.row_data['description']}")

        print("\n" + "=" * 60)
        print("✓ Excel reader test complete!")

    except Exception as e:
        print(f"\n✗ Error: {e}")
        sys.exit(1)

    finally:
        # Cleanup
        if sample_csv.exists():
            sample_csv.unlink()
