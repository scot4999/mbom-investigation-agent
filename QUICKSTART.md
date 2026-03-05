# Quick Start Guide

Get the MBOM Investigation Agent up and running in minutes.

## Prerequisites

- Python 3.10 or higher
- Git (optional)
- Azure AD app registration (for email access)
- Access to Jules and Windchill APIs

## Installation

### 1. Navigate to Project Directory

```bash
cd C:\Users\sjohnson7\mbom_investigation_agent
```

### 2. Create Virtual Environment

```bash
python -m venv venv
```

Activate it:
- **Windows**: `venv\Scripts\activate`
- **Linux/Mac**: `source venv/bin/activate`

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env` and add your credentials:

```env
# Required
ANTHROPIC_API_KEY=your_key_here

# For email access (see docs/mcp_setup.md)
MICROSOFT_GRAPH_CLIENT_ID=your_client_id
MICROSOFT_GRAPH_CLIENT_SECRET=your_secret
MICROSOFT_GRAPH_TENANT_ID=your_tenant_id

# For production (initially use mock mode)
JULES_USE_MOCK=true
WINDCHILL_USE_MOCK=true
```

## Quick Test

### Test Configuration

```bash
python src/config.py
```

You should see "✓ Configuration validation passed!"

### Test Email Parser

```bash
python src/email_parser.py
```

Should parse sample HTML and extract part numbers.

### Test Logging

```bash
python src/logging_config.py
```

Check that log files are created in `logs/` directory.

### Test Mock APIs

```bash
python src/mock_api_responses.py
```

Should show mock data for Jules and Windchill.

### Test Email Access (Requires Azure AD Setup)

```bash
python scripts/test_email_access.py
```

If credentials are configured, should fetch emails from Outlook.

## Running the Agent

### Manual Run

```bash
python src/mbom_investigation_agent.py
```

### Dry Run (Don't Mark Emails as Read)

```bash
python src/mbom_investigation_agent.py --dry-run
```

### Test with Specific Part Number

```bash
python src/mbom_investigation_agent.py --part-number TEST-001
```

## Expected Workflow

1. **Agent starts** and checks for new emails from `noreply@databricks.us`
2. **Parses emails** to extract part numbers from HTML tables
3. **For each part number:**
   - Queries Jules API to get MBOM parent tree
   - If not found in Jules, queries Windchill EBOM
   - Uses Claude AI to analyze and generate recommendations
4. **Generates report** with findings and action items
5. **Saves report** to `reports/` directory
6. **Marks emails as read** (unless in dry-run mode)

## Viewing Reports

Reports are saved in `reports/` directory:

```bash
# Open the latest report
open reports/MBOM_Investigation_Report_*.html
```

## Setting Up Scheduled Execution

See [docs/mcp_setup.md](docs/mcp_setup.md) for Windows Task Scheduler configuration.

Quick setup:

```bash
python scripts/setup_scheduler.py
```

This will configure the agent to run daily at 9 AM EST.

## Troubleshooting

### "Configuration Error: Missing required environment variables"

- Ensure `.env` file exists and contains `ANTHROPIC_API_KEY`
- Check for typos in variable names

### "No emails found"

- Normal if you haven't received Databricks emails recently
- Check `DATABRICKS_EMAIL_SENDER` is set correctly
- Verify email check time range with `EMAIL_CHECK_HOURS_BACK`

### "Microsoft Graph authentication failed"

- Verify Azure AD app registration is complete
- Ensure admin consent was granted for API permissions
- Check that client secret is not expired

### API Errors

- Start with mock mode: `JULES_USE_MOCK=true` and `WINDCHILL_USE_MOCK=true`
- Once working with mocks, configure real API credentials
- Check API documentation in `docs/api_requirements.md`

## Next Steps

1. **Configure Real APIs**: Update `.env` with Jules and Windchill credentials
2. **Test with Real Data**: Run with actual Databricks emails
3. **Review Reports**: Check that recommendations are accurate
4. **Schedule Automation**: Set up daily execution at 9 AM
5. **Monitor Logs**: Regularly check `logs/` for issues

## Getting Help

- **Documentation**: See `docs/` directory for detailed guides
- **Logs**: Check `logs/errors.log` for error messages
- **Configuration**: Review `.env.example` for all options
- **API Setup**: See `docs/api_requirements.md`

## Common Commands

```bash
# Run in test mode
python src/mbom_investigation_agent.py --dry-run --part-number TEST-001

# Check logs
tail -f logs/mbom_agent.log

# View configuration
python src/config.py

# Test email parsing
python src/email_parser.py

# Check state/statistics
python -c "from src.state_manager import StateManager; import json; sm = StateManager(); print(json.dumps(sm.get_statistics(), indent=2))"
```

## File Structure

```
mbom_investigation_agent/
├── src/                    # Source code
├── config/                 # Configuration files (auto-generated)
├── logs/                   # Log files (auto-generated)
├── reports/                # Generated reports (auto-generated)
├── tests/                  # Test files and sample data
├── docs/                   # Documentation
├── scripts/                # Utility scripts
├── .env                    # Your credentials (DON'T COMMIT!)
├── .env.example            # Template for .env
├── requirements.txt        # Python dependencies
└── README.md               # Full documentation
```

## Success Checklist

- [ ] Python 3.10+ installed
- [ ] Virtual environment created and activated
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] `.env` file configured with API keys
- [ ] Configuration test passes (`python src/config.py`)
- [ ] Mock APIs working (`python src/mock_api_responses.py`)
- [ ] Email parsing works (`python src/email_parser.py`)
- [ ] (Optional) Email access configured and tested
- [ ] First manual run successful
- [ ] Report generated in `reports/` directory
- [ ] (Optional) Scheduled task configured

---

**Ready to run!** Start with a dry-run to test:

```bash
python src/mbom_investigation_agent.py --dry-run
```

Then check the generated report in `reports/` directory.
