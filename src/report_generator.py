"""
Report Generator Module

Generates formatted reports of MBOM investigation findings.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path
import json

from config import get_config


class ReportGenerator:
    """Generates investigation reports in multiple formats."""

    def __init__(self):
        """Initialize report generator."""
        self.config = get_config()

    def generate_report(
        self,
        investigations: List[Dict[str, Any]],
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Generate investigation report.

        Args:
            investigations: List of investigation result dictionaries
            metadata: Optional metadata (execution time, etc.)

        Returns:
            Path to generated report file
        """
        report_format = self.config.report_format.lower()

        if report_format == 'html':
            return self._generate_html_report(investigations, metadata)
        elif report_format == 'json':
            return self._generate_json_report(investigations, metadata)
        else:  # text
            return self._generate_text_report(investigations, metadata)

    def generate_excel_report(
        self,
        investigations: List[Dict[str, Any]],
        original_file_path: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Write investigation results back to original Excel file.

        Adds new columns while preserving original data:
        - jules_status
        - jules_current_locations
        - ebom_parent_status
        - recommendation
        - priority
        - investigation_date

        Args:
            investigations: List of investigation result dictionaries
            original_file_path: Path to original Excel input file
            metadata: Optional metadata

        Returns:
            Path to updated Excel file (saved with timestamp)
        """
        try:
            import openpyxl
        except ImportError:
            raise ImportError(
                "openpyxl is required for Excel output. "
                "Install with: pip install openpyxl"
            )

        from pathlib import Path

        # Load original workbook
        original_path = Path(original_file_path)
        if not original_path.exists():
            raise FileNotFoundError(f"Original file not found: {original_file_path}")

        workbook = openpyxl.load_workbook(original_file_path)
        sheet = workbook.active

        # Find the last column to add new headers
        last_col = sheet.max_column

        # Add new headers
        new_headers = [
            'jules_status',
            'jules_current_locations',
            'ebom_parent_status',
            'recommendation',
            'priority',
            'investigation_date'
        ]

        for i, header in enumerate(new_headers, start=1):
            cell = sheet.cell(row=1, column=last_col + i)
            cell.value = header

        # Create lookup dictionary: part_number -> investigation result
        investigation_map = {}
        for inv in investigations:
            part_number = inv.get('part_number')
            if part_number:
                investigation_map[part_number] = inv

        # Get timestamp
        investigation_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # Find part_number column in original sheet
        part_col_idx = None
        for col_idx, cell in enumerate(sheet[1], start=1):
            if cell.value and 'part_number' in str(cell.value).lower().replace(' ', '_'):
                part_col_idx = col_idx
                break

        if not part_col_idx:
            raise ValueError("Could not find part_number column in Excel file")

        # Add investigation results to each row
        for row_idx in range(2, sheet.max_row + 1):
            part_number_cell = sheet.cell(row=row_idx, column=part_col_idx)
            part_number = str(part_number_cell.value).strip() if part_number_cell.value else None

            if not part_number or part_number not in investigation_map:
                continue

            inv = investigation_map[part_number]

            # jules_status
            jules_status = self._get_jules_status(inv)
            sheet.cell(row=row_idx, column=last_col + 1).value = jules_status

            # jules_current_locations
            jules_locations = self._get_jules_locations(inv)
            sheet.cell(row=row_idx, column=last_col + 2).value = jules_locations

            # ebom_parent_status
            parent_status = "Parent exists in Jules" if inv.get('parent_exists_in_jules') else "Parent missing from Jules"
            if not inv.get('expected_parent'):
                parent_status = "No parent specified"
            sheet.cell(row=row_idx, column=last_col + 3).value = parent_status

            # recommendation (primary recommendation)
            recommendations = inv.get('recommendations', [])
            recommendation = recommendations[0] if recommendations else "No recommendation"
            sheet.cell(row=row_idx, column=last_col + 4).value = recommendation

            # priority
            priority = inv.get('priority', 'medium')
            sheet.cell(row=row_idx, column=last_col + 5).value = priority.upper()

            # investigation_date
            sheet.cell(row=row_idx, column=last_col + 6).value = investigation_timestamp

        # Save to new file with timestamp
        timestamp = datetime.now().strftime('%Y-%m-%d_%H%M%S')
        output_filename = f"{original_path.stem}_investigated_{timestamp}{original_path.suffix}"
        output_path = self.config.report_output_dir / output_filename

        workbook.save(output_path)
        workbook.close()

        return str(output_path)

    def _get_jules_status(self, inv: Dict[str, Any]) -> str:
        """Determine Jules status text for Excel output."""
        found_anywhere = inv.get('found_in_jules_anywhere', False)
        expected_parent = inv.get('expected_parent')
        scenario = inv.get('scenario', '')

        if not found_anywhere:
            return "Not found"
        elif scenario == 'part_in_correct_location':
            return "Found in correct parent"
        elif scenario == 'part_in_wrong_location':
            return "Found elsewhere (wrong parent)"
        else:
            return "Found"

    def _get_jules_locations(self, inv: Dict[str, Any]) -> str:
        """Get Jules locations text for Excel output."""
        locations = inv.get('jules_locations', [])

        if not locations:
            return "N/A"

        location_strs = []
        for loc in locations:
            parent = loc.get('immediate_parent', 'Top-level')
            parent_desc = loc.get('parent_description', '')
            location_strs.append(f"Under {parent} ({parent_desc})")

        return "; ".join(location_strs)

    def _generate_html_report(
        self,
        investigations: List[Dict[str, Any]],
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Generate HTML report."""
        metadata = metadata or {}

        # Calculate statistics
        stats = self._calculate_statistics(investigations)

        # Generate timestamp
        timestamp = datetime.now().strftime('%Y-%m-%d_%H%M%S')
        filename = f"MBOM_Investigation_Report_{timestamp}.html"
        output_path = self.config.report_output_dir / filename

        # Build HTML
        html_content = self._build_html(investigations, stats, metadata)

        # Write file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        return str(output_path)

    def _build_html(
        self,
        investigations: List[Dict[str, Any]],
        stats: Dict[str, Any],
        metadata: Dict[str, Any]
    ) -> str:
        """Build HTML content."""
        # Header
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MBOM Investigation Report - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            line-height: 1.6;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            background-color: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
        }}
        h2 {{
            color: #34495e;
            margin-top: 30px;
            border-bottom: 2px solid #ecf0f1;
            padding-bottom: 5px;
        }}
        .summary-box {{
            background-color: #f8f9fa;
            border-left: 4px solid #3498db;
            padding: 15px;
            margin: 20px 0;
        }}
        .stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin: 20px 0;
        }}
        .stat-card {{
            background-color: #fff;
            border: 1px solid #dee2e6;
            border-radius: 5px;
            padding: 15px;
            text-align: center;
        }}
        .stat-number {{
            font-size: 32px;
            font-weight: bold;
            color: #3498db;
        }}
        .stat-label {{
            color: #6c757d;
            font-size: 14px;
            margin-top: 5px;
        }}
        .part-card {{
            background-color: #fff;
            border: 1px solid #dee2e6;
            border-radius: 5px;
            padding: 20px;
            margin: 15px 0;
        }}
        .part-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
        }}
        .part-number {{
            font-size: 20px;
            font-weight: bold;
            color: #2c3e50;
        }}
        .priority-badge {{
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: bold;
            text-transform: uppercase;
        }}
        .priority-high {{
            background-color: #e74c3c;
            color: white;
        }}
        .priority-medium {{
            background-color: #f39c12;
            color: white;
        }}
        .priority-low {{
            background-color: #2ecc71;
            color: white;
        }}
        .status-indicator {{
            display: inline-block;
            padding: 3px 10px;
            border-radius: 3px;
            font-size: 12px;
            margin-right: 10px;
        }}
        .status-found {{
            background-color: #d4edda;
            color: #155724;
        }}
        .status-missing {{
            background-color: #f8d7da;
            color: #721c24;
        }}
        .analysis {{
            background-color: #f8f9fa;
            padding: 15px;
            border-radius: 5px;
            margin: 15px 0;
        }}
        .recommendations {{
            margin: 15px 0;
        }}
        .recommendation-item {{
            padding: 10px;
            margin: 5px 0;
            background-color: #fff3cd;
            border-left: 4px solid #ffc107;
            border-radius: 3px;
        }}
        .path-tree {{
            font-family: 'Courier New', monospace;
            background-color: #f8f9fa;
            padding: 15px;
            border-radius: 5px;
            overflow-x: auto;
        }}
        .footer {{
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #dee2e6;
            color: #6c757d;
            font-size: 14px;
            text-align: center;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🔍 MBOM Investigation Report</h1>

        <div class="summary-box">
            <strong>Report Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S EST')}<br>
            <strong>Execution Time:</strong> {metadata.get('duration', 'N/A')}<br>
            <strong>Total Parts Investigated:</strong> {stats['total_parts']}
        </div>

        <h2>📊 Summary Statistics</h2>
        <div class="stats">
            <div class="stat-card">
                <div class="stat-number">{stats['total_parts']}</div>
                <div class="stat-label">Total Parts</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">{stats['found_in_both']}</div>
                <div class="stat-label">In Both Systems</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">{stats['missing_from_jules']}</div>
                <div class="stat-label">Missing from Jules</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">{stats['high_priority']}</div>
                <div class="stat-label">High Priority Items</div>
            </div>
        </div>

        <h2>🔎 Detailed Findings</h2>
"""

        # Add each investigation
        for inv in investigations:
            html += self._build_part_html(inv)

        # Footer
        html += f"""
        <div class="footer">
            <p>
                Generated by MBOM Investigation Agent<br>
                Powered by Claude {self.config.claude_model}
            </p>
        </div>
    </div>
</body>
</html>
"""

        return html

    def _build_part_html(self, inv: Dict[str, Any]) -> str:
        """Build HTML for a single part investigation."""
        part_number = inv['part_number']
        priority = inv.get('priority', 'medium')
        found_in_jules = inv.get('found_in_jules', False)
        found_in_windchill = inv.get('found_in_windchill', False)

        # Status indicators
        jules_status = "found" if found_in_jules else "missing"
        windchill_status = "found" if found_in_windchill else "missing"

        html = f"""
        <div class="part-card">
            <div class="part-header">
                <div class="part-number">{part_number}</div>
                <div class="priority-badge priority-{priority}">{priority} Priority</div>
            </div>

            <div style="margin-bottom: 15px;">
                <span class="status-indicator status-{jules_status}">
                    Jules MBOM: {jules_status.upper()}
                </span>
                <span class="status-indicator status-{windchill_status}">
                    Windchill EBOM: {windchill_status.upper()}
                </span>
            </div>
"""

        # Add MBOM path if available
        if inv.get('jules_path'):
            html += """
            <h4>📍 Jules MBOM Path:</h4>
            <div class="path-tree">
"""
            for item in inv['jules_path']:
                indent = "  " * item['level']
                marker = " [END ITEM]" if item.get('is_end_item') else ""
                html += f"{indent}└─ L{item['level']}: {item['part_number']} - {item.get('description', '')}{marker}<br>\n"
            html += """
            </div>
"""

        # Add EBOM parents if available
        if inv.get('windchill_parents'):
            html += f"""
            <h4>🔗 Windchill EBOM Parents:</h4>
            <div class="path-tree">
                Parent Assemblies: {', '.join(inv['windchill_parents'])}
            </div>
"""

        # Add analysis
        html += f"""
            <h4>💡 Analysis:</h4>
            <div class="analysis">
                {inv.get('analysis', 'No analysis available')}
            </div>
"""

        # Add recommendations
        recommendations = inv.get('recommendations', [])
        if recommendations:
            html += """
            <h4>✅ Recommended Actions:</h4>
            <div class="recommendations">
"""
            for rec in recommendations:
                html += f"""
                <div class="recommendation-item">
                    {rec}
                </div>
"""
            html += """
            </div>
"""

        html += """
        </div>
"""

        return html

    def _generate_json_report(
        self,
        investigations: List[Dict[str, Any]],
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Generate JSON report."""
        metadata = metadata or {}
        stats = self._calculate_statistics(investigations)

        timestamp = datetime.now().strftime('%Y-%m-%d_%H%M%S')
        filename = f"MBOM_Investigation_Report_{timestamp}.json"
        output_path = self.config.report_output_dir / filename

        report_data = {
            'report_generated': datetime.now().isoformat(),
            'statistics': stats,
            'metadata': metadata,
            'investigations': investigations
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2)

        return str(output_path)

    def _generate_text_report(
        self,
        investigations: List[Dict[str, Any]],
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Generate plain text report."""
        metadata = metadata or {}
        stats = self._calculate_statistics(investigations)

        timestamp = datetime.now().strftime('%Y-%m-%d_%H%M%S')
        filename = f"MBOM_Investigation_Report_{timestamp}.txt"
        output_path = self.config.report_output_dir / filename

        lines = []
        lines.append("=" * 80)
        lines.append("MBOM INVESTIGATION REPORT")
        lines.append("=" * 80)
        lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S EST')}")
        lines.append(f"Total Parts: {stats['total_parts']}")
        lines.append("")

        lines.append("SUMMARY STATISTICS")
        lines.append("-" * 80)
        lines.append(f"  Found in both systems:     {stats['found_in_both']}")
        lines.append(f"  Missing from Jules MBOM:   {stats['missing_from_jules']}")
        lines.append(f"  Missing from Windchill:    {stats['missing_from_windchill']}")
        lines.append(f"  Not in either system:      {stats['not_in_either']}")
        lines.append(f"  High priority items:       {stats['high_priority']}")
        lines.append("")

        lines.append("DETAILED FINDINGS")
        lines.append("=" * 80)

        for inv in investigations:
            lines.append("")
            lines.append(f"Part Number: {inv['part_number']}")
            lines.append(f"Priority: {inv.get('priority', 'medium').upper()}")
            lines.append(f"Jules MBOM: {'FOUND' if inv.get('found_in_jules') else 'NOT FOUND'}")
            lines.append(f"Windchill EBOM: {'FOUND' if inv.get('found_in_windchill') else 'NOT FOUND'}")
            lines.append("")
            lines.append(f"Analysis: {inv.get('analysis', 'No analysis')}")
            lines.append("")
            lines.append("Recommendations:")
            for rec in inv.get('recommendations', []):
                lines.append(f"  • {rec}")
            lines.append("-" * 80)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))

        return str(output_path)

    def _calculate_statistics(self, investigations: List[Dict[str, Any]]) -> Dict[str, int]:
        """Calculate summary statistics."""
        stats = {
            'total_parts': len(investigations),
            'found_in_both': 0,
            'missing_from_jules': 0,
            'missing_from_windchill': 0,
            'not_in_either': 0,
            'high_priority': 0,
            'medium_priority': 0,
            'low_priority': 0
        }

        for inv in investigations:
            scenario = inv.get('scenario', '')

            if scenario == 'exists_in_both':
                stats['found_in_both'] += 1
            elif scenario == 'missing_from_jules':
                stats['missing_from_jules'] += 1
            elif scenario == 'missing_from_windchill':
                stats['missing_from_windchill'] += 1
            elif scenario == 'not_in_either':
                stats['not_in_either'] += 1

            priority = inv.get('priority', 'medium')
            if priority == 'high':
                stats['high_priority'] += 1
            elif priority == 'medium':
                stats['medium_priority'] += 1
            else:
                stats['low_priority'] += 1

        return stats


if __name__ == "__main__":
    # Test report generator
    print("Report Generator Test")
    print("=" * 60)

    # Sample investigation data
    sample_investigations = [
        {
            'part_number': 'TEST-001',
            'found_in_jules': True,
            'found_in_windchill': True,
            'scenario': 'exists_in_both',
            'jules_path': [
                {'level': 0, 'part_number': 'TEST-001', 'description': 'Widget', 'is_end_item': False},
                {'level': 1, 'part_number': 'TEST-PARENT', 'description': 'Assembly', 'is_end_item': True}
            ],
            'windchill_parents': ['TEST-PARENT'],
            'analysis': 'Part exists in both systems with matching structure.',
            'recommendations': ['Verify that MBOM quantities match EBOM'],
            'priority': 'low',
            'confidence': 'high'
        },
        {
            'part_number': 'TEST-002',
            'found_in_jules': False,
            'found_in_windchill': True,
            'scenario': 'missing_from_jules',
            'windchill_parents': ['TEST-PARENT'],
            'analysis': 'Part exists in Windchill EBOM but is missing from Jules MBOM.',
            'recommendations': [
                'Add TEST-002 to Jules MBOM under parent TEST-PARENT',
                'Verify part specifications match EBOM',
                'Update manufacturing routing if needed'
            ],
            'priority': 'high',
            'confidence': 'high'
        }
    ]

    sample_metadata = {
        'duration': '12.5 seconds',
        'emails_processed': 1,
        'api_calls': 15
    }

    generator = ReportGenerator()

    # Generate reports in all formats
    html_path = generator._generate_html_report(sample_investigations, sample_metadata)
    print(f"✓ HTML report generated: {html_path}")

    json_path = generator._generate_json_report(sample_investigations, sample_metadata)
    print(f"✓ JSON report generated: {json_path}")

    text_path = generator._generate_text_report(sample_investigations, sample_metadata)
    print(f"✓ Text report generated: {text_path}")

    print("\n" + "=" * 60)
    print("✓ Report generator test complete!")
