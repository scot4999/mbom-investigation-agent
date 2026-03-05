"""
Test script for Microsoft Graph email access.

This script tests the email client connection and ability to fetch
emails from Databricks.
"""

import os
import sys

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from dotenv import load_dotenv
from email_client_msgraph import MSGraphEmailClient


def main():
    """Test email access functionality."""
    # Load environment variables
    env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
    if os.path.exists(env_path):
        load_dotenv(env_path)
        print("✓ Loaded .env file")
    else:
        print("⚠ Warning: .env file not found. Using system environment variables.")

    print("\n" + "=" * 70)
    print("Microsoft Graph Email Access Test")
    print("=" * 70 + "\n")

    # Check for required environment variables
    required_vars = [
        'MICROSOFT_GRAPH_CLIENT_ID',
        'MICROSOFT_GRAPH_CLIENT_SECRET',
        'MICROSOFT_GRAPH_TENANT_ID'
    ]

    missing_vars = [var for var in required_vars if not os.getenv(var)]

    if missing_vars:
        print("✗ Missing required environment variables:")
        for var in missing_vars:
            print(f"  - {var}")
        print("\nPlease set these variables in your .env file.")
        print("See .env.example for reference.")
        return False

    print("✓ All required environment variables are set\n")

    try:
        # Initialize client
        print("Initializing Microsoft Graph client...")
        client = MSGraphEmailClient()
        print("✓ Client initialized successfully\n")

        # Test authentication
        print("Testing authentication...")
        token = client._get_access_token()
        print(f"✓ Authentication successful")
        print(f"  Token expires at: {client.token_expires_at}\n")

        # Test email fetching
        print("Fetching emails from noreply@databricks.us...")
        sender = os.getenv('DATABRICKS_EMAIL_SENDER', 'noreply@databricks.us')
        hours_back = int(os.getenv('EMAIL_CHECK_HOURS_BACK', '24'))

        emails = client.get_emails_from_sender(
            sender_email=sender,
            hours_back=hours_back,
            include_read=True  # Include read emails for testing
        )

        print(f"✓ Successfully fetched {len(emails)} email(s)\n")

        if emails:
            print("Recent emails:")
            print("-" * 70)
            for i, email in enumerate(emails[:5], 1):  # Show first 5
                print(f"\n{i}. Subject: {email.get('subject', 'No subject')}")
                print(f"   Received: {email.get('receivedDateTime')}")
                print(f"   From: {email.get('from', {}).get('emailAddress', {}).get('address')}")
                print(f"   Is Read: {email.get('isRead')}")
                print(f"   Has Attachments: {email.get('hasAttachments')}")

            # Test getting full email body
            if emails:
                print("\n" + "-" * 70)
                print("Testing full email body retrieval...")
                first_email_id = emails[0]['id']
                full_email = client.get_email_body(first_email_id)

                body = full_email.get('body', {})
                content_type = body.get('contentType', 'unknown')
                content_preview = body.get('content', '')[:200]

                print(f"✓ Retrieved full email body")
                print(f"  Content Type: {content_type}")
                print(f"  Content Preview: {content_preview}...")

        else:
            print("ℹ No emails found from Databricks in the specified time period.")
            print(f"  Searched for emails from: {sender}")
            print(f"  Time range: Last {hours_back} hours")
            print("\nThis is normal if you haven't received any emails recently.")

        print("\n" + "=" * 70)
        print("✓ All tests passed successfully!")
        print("=" * 70 + "\n")

        return True

    except Exception as e:
        print(f"\n✗ Test failed with error:")
        print(f"  {type(e).__name__}: {str(e)}")
        print("\nPlease check:")
        print("  1. Your Azure AD app registration is configured correctly")
        print("  2. API permissions are granted with admin consent")
        print("  3. Client secret is valid and not expired")
        print("  4. Network connectivity to Microsoft Graph API")
        print("\nSee docs/mcp_setup.md for detailed setup instructions.")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
