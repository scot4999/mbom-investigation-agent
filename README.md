# MBOM Investigation Agent

An automated agent that investigates manufacturing bill of materials (MBOM) discrepancies by analyzing part numbers from Databricks email alerts, traversing the Jules MBOM tree, and providing intelligent recommendations using Claude AI.

## Overview

This agent runs daily at 9 AM EST to:
1. Read emails from Databricks (noreply@databricks.us)
2. Extract part numbers from HTML tables in emails
3. Investigate each part by traversing the Jules MBOM parent tree to the end item
4. For parts not in MBOM, query Windchill EBOM to suggest correct placement
5. Generate actionable recommendations to fix MBOM discrepancies

## Architecture

### Components

- **Email Integration**: Microsoft Graph API via MCP server for Outlook access
- **Jules MBOM Client**: Queries Jules manufacturing system to traverse parent MBOM tree
- **Windchill EBOM Client**: Queries Windchill engineering BOM for missing parts
- **Claude Investigator**: Uses Claude AI (Opus 4.6) for intelligent analysis and recommendations
- **Report Generator**: Creates formatted reports with findings and action items
- **Scheduler**: Windows Task Scheduler for daily 9 AM EST execution

### Project Structure

```
mbom_investigation_agent/
├── src/                          # Source code
│   ├── mbom_investigation_agent.py    # Main orchestration script
│   ├── email_parser.py                # HTML email table parser
│   ├── jules_client.py                # Jules MBOM API wrapper
│   ├── windchill_client.py            # Windchill EBOM API wrapper
│   ├── claude_investigator.py         # Claude AI integration
│   ├── report_generator.py            # Report formatting
│   └── config.py                      # Configuration management
├── config/                       # Configuration files
├── logs/                         # Execution logs
├── reports/                      # Generated reports
├── requirements.txt              # Python dependencies
├── .env.example                  # Environment template
└── README.md                     # This file
```

## Setup

### Prerequisites

- Python 3.10 or higher
- Access to Jules API (credentials required)
- Access to Windchill API (credentials required)
- Anthropic Claude API key
- Microsoft 365 account with Outlook access
- Windows environment (for Task Scheduler) or alternative scheduling system

### Installation

1. **Clone or download this project**
   ```bash
   cd C:\Users\sjohnson7\mbom_investigation_agent
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your actual credentials
   ```

5. **Configure Microsoft Graph MCP server**
   - See `docs/mcp_setup.md` for detailed instructions
   - Add MCP server to `~/.claude.json`

6. **Test the setup**
   ```bash
   python src/mbom_investigation_agent.py --dry-run
   ```

## Configuration

### Required Environment Variables

See `.env.example` for all configuration options. Key variables:

- `ANTHROPIC_API_KEY`: Your Claude API key
- `JULES_API_BASE_URL`: Jules API endpoint
- `WINDCHILL_API_BASE_URL`: Windchill API endpoint
- API credentials for Jules and Windchill
- Microsoft Graph API credentials

### API Requirements

#### Jules Manufacturing API
- Endpoint: (to be documented)
- Authentication: API key or username/password
- Required operations: Parent tree traversal, part lookup

#### Windchill API
- Endpoint: (to be documented)
- Authentication: API key or username/password
- Required operations: EBOM structure retrieval

## Usage

### Manual Execution

Run the agent manually for testing:
```bash
python src/mbom_investigation_agent.py
```

Options:
- `--dry-run`: Test without marking emails as read
- `--date YYYY-MM-DD`: Process emails from specific date
- `--part-number PN123`: Test with specific part number

### Scheduled Execution

The agent is configured to run daily at 9 AM EST via Windows Task Scheduler.

To set up:
```bash
# Run the setup script
python scripts/setup_scheduler.py
```

To manually trigger:
```bash
# Check Task Scheduler or run:
python src/mbom_investigation_agent.py
```

## Reports

Reports are generated in `reports/` directory with format:
```
MBOM_Investigation_Report_YYYY-MM-DD.html
```

Report includes:
- Summary of parts investigated
- Detailed findings for each part
- MBOM path (if found) or EBOM suggestions (if not found)
- Claude AI recommendations
- Action items prioritized by impact

## Monitoring

Logs are stored in `logs/` directory:
- `mbom_agent.log`: Main execution log
- `email_access.log`: Email fetching operations
- `api_calls.log`: Jules/Windchill API interactions
- `errors.log`: Error tracking

Check logs regularly to ensure smooth operation.

## Troubleshooting

Common issues and solutions:

1. **Email access fails**: Verify Microsoft Graph MCP configuration and credentials
2. **API timeouts**: Check network connectivity and API endpoint availability
3. **Missing part data**: Verify part number format matches Jules/Windchill expectations
4. **Scheduler not running**: Check Task Scheduler status and user permissions

See `docs/troubleshooting.md` for detailed guidance.

## Development

### Running Tests

```bash
pytest tests/ -v --cov=src
```

### Adding New Features

1. Create feature branch
2. Implement changes with tests
3. Update documentation
4. Test end-to-end with `--dry-run`
5. Submit for review

## License

Internal use only - Company Confidential

## Support

For issues or questions:
- Check logs in `logs/` directory
- Review troubleshooting guide
- Contact the development team

## Changelog

### Version 1.0.0 (2026-03-04)
- Initial implementation
- Email parsing from Databricks
- Jules MBOM tree traversal
- Windchill EBOM integration
- Claude AI recommendations
- Automated daily scheduling
