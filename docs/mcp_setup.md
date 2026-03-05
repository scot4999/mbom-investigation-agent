# Microsoft Graph MCP Server Setup Guide

## Overview

The MBOM Investigation Agent uses the Microsoft Graph MCP (Model Context Protocol) server to access Outlook emails programmatically. This guide walks through the complete setup process.

## Prerequisites

- Microsoft 365 account with Outlook access
- Azure portal access to create app registrations
- Node.js installed (for MCP server)
- Admin permissions (or ability to request admin consent)

## Step 1: Azure AD App Registration

1. **Navigate to Azure Portal**
   - Go to https://portal.azure.com
   - Navigate to "Azure Active Directory" > "App registrations"

2. **Create New Registration**
   - Click "New registration"
   - Name: "MBOM Investigation Agent"
   - Supported account types: "Accounts in this organizational directory only"
   - Redirect URI: Leave empty for now
   - Click "Register"

3. **Note Application Details**
   - Copy the **Application (client) ID**
   - Copy the **Directory (tenant) ID**
   - Save these for configuration

4. **Create Client Secret**
   - Go to "Certificates & secrets"
   - Click "New client secret"
   - Description: "MBOM Agent Access"
   - Expiration: Choose appropriate duration (e.g., 24 months)
   - Click "Add"
   - **Copy the secret value immediately** (it won't be shown again)

## Step 2: Configure API Permissions

1. **Navigate to API Permissions**
   - In your app registration, go to "API permissions"
   - Click "Add a permission"

2. **Add Microsoft Graph Permissions**
   - Select "Microsoft Graph"
   - Choose "Application permissions" (for daemon/service access)

   Required permissions:
   - `Mail.Read` - Read mail in all mailboxes
   - `Mail.ReadWrite` - Read and write mail in all mailboxes (for marking as read)
   - `User.Read.All` - Read all users' basic profiles (optional)

3. **Grant Admin Consent**
   - Click "Grant admin consent for [Your Organization]"
   - Confirm the consent
   - Verify all permissions show "Granted for [Your Organization]"

## Step 3: Install Microsoft Graph MCP Server

### Option A: Using npm (Recommended)

```bash
# Install the Microsoft Graph MCP server globally
npm install -g @microsoft/mcp-server-graph

# Or install locally in the project
cd C:\Users\sjohnson7\mbom_investigation_agent
npm init -y
npm install @microsoft/mcp-server-graph
```

### Option B: Using Python Alternative

If a Python-based solution is preferred, you can use the `msgraph-core` library directly:

```bash
pip install msgraph-core msgraph-sdk
```

And create a custom MCP wrapper (see `alternative_email_client.py` in the project).

## Step 4: Configure MCP Server in Claude

Add the Microsoft Graph MCP server to your Claude configuration:

**Edit: `C:\Users\sjohnson7\.claude.json`**

Add to the `"projects"` > `"C:/Users/sjohnson7"` > `"mcpServers"` section:

```json
"mcpServers": {
  "microsoft-graph": {
    "command": "npx",
    "args": ["-y", "@microsoft/mcp-server-graph"],
    "env": {
      "MICROSOFT_GRAPH_CLIENT_ID": "your-client-id-here",
      "MICROSOFT_GRAPH_CLIENT_SECRET": "your-client-secret-here",
      "MICROSOFT_GRAPH_TENANT_ID": "your-tenant-id-here"
    }
  }
}
```

## Step 5: Alternative - Direct Python Integration

If MCP server is not suitable, implement direct Microsoft Graph API access:

**Create: `src/email_client_msgraph.py`**

```python
from msgraph.core import GraphClient
from azure.identity import ClientSecretCredential
import os

class EmailClient:
    def __init__(self):
        credential = ClientSecretCredential(
            tenant_id=os.getenv('MICROSOFT_GRAPH_TENANT_ID'),
            client_id=os.getenv('MICROSOFT_GRAPH_CLIENT_ID'),
            client_secret=os.getenv('MICROSOFT_GRAPH_CLIENT_SECRET')
        )
        self.client = GraphClient(credential=credential)

    def get_emails_from_sender(self, sender_email, since_date=None):
        """Fetch emails from specific sender"""
        # Implementation here
        pass
```

This approach may be simpler for a Python-only project.

## Step 6: Test the Configuration

Create a test script to verify email access:

**Create: `scripts/test_email_access.py`**

```python
import os
from dotenv import load_dotenv

load_dotenv()

def test_email_access():
    # Test MCP connection or direct Graph API
    print("Testing email access...")
    # Implementation
    print("✓ Successfully connected to Microsoft Graph")

if __name__ == "__main__":
    test_email_access()
```

Run the test:
```bash
python scripts/test_email_access.py
```

## Step 7: Update Environment Variables

Add the following to your `.env` file:

```env
MICROSOFT_GRAPH_CLIENT_ID=your-client-id-here
MICROSOFT_GRAPH_CLIENT_SECRET=your-client-secret-here
MICROSOFT_GRAPH_TENANT_ID=your-tenant-id-here
```

## Troubleshooting

### Common Issues

1. **"Insufficient privileges to complete the operation"**
   - Ensure admin consent was granted
   - Verify API permissions are application-level, not delegated
   - Wait 5-10 minutes after granting consent

2. **"Client secret has expired"**
   - Create a new client secret in Azure portal
   - Update the secret in your `.env` file
   - Restart the application

3. **"Invalid tenant ID"**
   - Verify the tenant ID is correct
   - Ensure you're using the organizational tenant, not personal Microsoft account

4. **MCP server not found**
   - Verify npm installation: `npm list -g @microsoft/mcp-server-graph`
   - Try local installation instead of global
   - Check Node.js version compatibility

### Alternative Approach

If MCP server proves difficult, consider:
- Using Microsoft Graph REST API directly via `requests` library
- Using the `msgraph-sdk-python` package
- Setting up OAuth device flow for interactive authentication

## Security Considerations

1. **Secret Management**
   - Never commit secrets to version control
   - Use Azure Key Vault for production
   - Rotate secrets regularly

2. **Least Privilege**
   - Only request necessary permissions
   - Use application permissions (not delegated) for daemon scenarios
   - Review permissions periodically

3. **Audit Logging**
   - Enable audit logs in Azure AD
   - Monitor email access patterns
   - Alert on unusual activity

## Next Steps

After successful setup:
1. Test email fetching with a sample Databricks email
2. Verify table parsing works correctly
3. Configure email filtering in the main application
4. Set up automated scheduling

## References

- [Microsoft Graph API Documentation](https://docs.microsoft.com/en-us/graph/overview)
- [Azure AD App Registration Guide](https://docs.microsoft.com/en-us/azure/active-directory/develop/quickstart-register-app)
- [MCP Protocol Documentation](https://modelcontextprotocol.io/)

## Support

For issues specific to:
- **Azure/Microsoft Graph**: Contact IT department or Azure support
- **MCP Server**: Check MCP GitHub repository
- **MBOM Agent**: Review project logs and documentation
