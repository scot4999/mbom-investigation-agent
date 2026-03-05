# Email Integration Options

The MBOM Investigation Agent supports multiple approaches for accessing Outlook emails. Choose the option that best fits your environment and preferences.

## Option 1: Direct Microsoft Graph API (Recommended)

**Pros:**
- Pure Python solution, no Node.js required
- Full control over API calls
- Easier to debug and customize
- Works in any Python environment

**Cons:**
- Requires Azure AD app registration setup
- More code to maintain

**Implementation:**
- Use `src/email_client_msgraph.py`
- Requires dependencies: `requests`, `azure-identity`
- See `docs/mcp_setup.md` for Azure AD setup

**Setup Steps:**
1. Create Azure AD app registration
2. Configure API permissions (Mail.Read, Mail.ReadWrite)
3. Set environment variables in `.env`
4. Test with `python scripts/test_email_access.py`

## Option 2: Microsoft Graph MCP Server

**Pros:**
- Standardized MCP protocol integration
- Works with Claude Code MCP ecosystem
- May get automatic updates and improvements

**Cons:**
- Requires Node.js installation
- Additional dependency to manage
- Less control over implementation details

**Implementation:**
- Install: `npm install -g @microsoft/mcp-server-graph`
- Configure in `~/.claude.json` under `mcpServers`
- Requires same Azure AD setup as Option 1

**Configuration Example:**
```json
{
  "mcpServers": {
    "microsoft-graph": {
      "command": "npx",
      "args": ["-y", "@microsoft/mcp-server-graph"],
      "env": {
        "MICROSOFT_GRAPH_CLIENT_ID": "your-client-id",
        "MICROSOFT_GRAPH_CLIENT_SECRET": "your-client-secret",
        "MICROSOFT_GRAPH_TENANT_ID": "your-tenant-id"
      }
    }
  }
}
```

## Option 3: IMAP/POP3 (Not Recommended)

**Pros:**
- Standard email protocol
- No Azure AD required

**Cons:**
- May be disabled by IT policy
- Less reliable for Office 365
- Limited functionality compared to Graph API
- May require app-specific passwords

**Note:** Not implemented by default. Use Microsoft Graph API for better reliability.

## Recommendation

**For this project, use Option 1 (Direct Microsoft Graph API)** because:
1. It's a Python-only solution
2. Better integration with the rest of the Python codebase
3. Easier to debug and customize
4. No Node.js dependency required

The `src/email_client_msgraph.py` module is already implemented and ready to use.

## Azure AD Setup (Required for Both Graph Options)

Both Option 1 and Option 2 require the same Azure AD configuration:

1. **App Registration**: Create app in Azure AD
2. **Permissions**: Grant `Mail.Read` and `Mail.ReadWrite` (application permissions)
3. **Admin Consent**: Get admin to consent to permissions
4. **Credentials**: Note Client ID, Tenant ID, and Client Secret

See `docs/mcp_setup.md` for detailed step-by-step instructions.

## Testing Email Access

After setup, test your configuration:

```bash
# Set up environment
cd C:\Users\sjohnson7\mbom_investigation_agent
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Copy and configure .env
cp .env.example .env
# Edit .env with your credentials

# Run test
python scripts/test_email_access.py
```

Expected output:
```
✓ Client initialized successfully
✓ Authentication successful
✓ Successfully fetched N email(s)
```

## Troubleshooting

### "Insufficient privileges" Error
- Ensure admin consent was granted in Azure AD
- Wait 5-10 minutes after granting consent
- Verify permissions are **Application** type, not Delegated

### "Invalid client secret" Error
- Check that secret is not expired
- Ensure secret is copied correctly (no extra spaces)
- Create new secret if needed

### "Tenant ID not found" Error
- Verify tenant ID from Azure portal
- Ensure using organizational tenant, not personal

### No Emails Found
- Normal if no recent Databricks emails
- Check email address: `noreply@databricks.us`
- Verify time range in configuration
- Check if emails are in a different mailbox

For more help, see the full troubleshooting guide in `docs/mcp_setup.md`.
