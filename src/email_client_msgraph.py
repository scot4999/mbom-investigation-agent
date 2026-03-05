"""
Microsoft Graph Email Client

Direct integration with Microsoft Graph API for email access.
This is an alternative to using the MCP server.
"""

import os
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


class MSGraphEmailClient:
    """Client for accessing Outlook emails via Microsoft Graph API."""

    BASE_URL = "https://graph.microsoft.com/v1.0"

    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        tenant_id: Optional[str] = None
    ):
        """
        Initialize Microsoft Graph email client.

        Args:
            client_id: Azure AD app client ID (defaults to env var)
            client_secret: Azure AD app client secret (defaults to env var)
            tenant_id: Azure AD tenant ID (defaults to env var)
        """
        self.client_id = client_id or os.getenv('MICROSOFT_GRAPH_CLIENT_ID')
        self.client_secret = client_secret or os.getenv('MICROSOFT_GRAPH_CLIENT_SECRET')
        self.tenant_id = tenant_id or os.getenv('MICROSOFT_GRAPH_TENANT_ID')

        if not all([self.client_id, self.client_secret, self.tenant_id]):
            raise ValueError(
                "Missing required Microsoft Graph credentials. "
                "Set MICROSOFT_GRAPH_CLIENT_ID, MICROSOFT_GRAPH_CLIENT_SECRET, "
                "and MICROSOFT_GRAPH_TENANT_ID environment variables."
            )

        self.access_token = None
        self.token_expires_at = None
        self._setup_session()

    def _setup_session(self):
        """Set up requests session with retry logic."""
        self.session = requests.Session()
        retry = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST", "PATCH"]
        )
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("https://", adapter)

    def _get_access_token(self) -> str:
        """
        Obtain OAuth access token using client credentials flow.

        Returns:
            Access token string
        """
        # Check if we have a valid cached token
        if self.access_token and self.token_expires_at:
            if datetime.now() < self.token_expires_at - timedelta(minutes=5):
                return self.access_token

        # Request new token
        token_url = f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token"

        data = {
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'scope': 'https://graph.microsoft.com/.default',
            'grant_type': 'client_credentials'
        }

        response = self.session.post(token_url, data=data)
        response.raise_for_status()

        token_data = response.json()
        self.access_token = token_data['access_token']
        expires_in = token_data.get('expires_in', 3600)
        self.token_expires_at = datetime.now() + timedelta(seconds=expires_in)

        return self.access_token

    def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None
    ) -> Dict:
        """
        Make authenticated request to Microsoft Graph API.

        Args:
            method: HTTP method (GET, POST, PATCH, etc.)
            endpoint: API endpoint path
            params: Query parameters
            json_data: JSON body for POST/PATCH requests

        Returns:
            Response JSON data
        """
        token = self._get_access_token()
        headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }

        url = f"{self.BASE_URL}/{endpoint}"
        response = self.session.request(
            method=method,
            url=url,
            headers=headers,
            params=params,
            json=json_data
        )
        response.raise_for_status()

        return response.json() if response.text else {}

    def get_emails_from_sender(
        self,
        sender_email: str,
        user_email: Optional[str] = None,
        hours_back: int = 24,
        include_read: bool = False
    ) -> List[Dict]:
        """
        Fetch emails from a specific sender.

        Args:
            sender_email: Email address of sender to filter by
            user_email: Specific user mailbox to check (None = all mailboxes)
            hours_back: How many hours back to search
            include_read: Whether to include already-read emails

        Returns:
            List of email message dictionaries
        """
        since_date = datetime.utcnow() - timedelta(hours=hours_back)
        since_str = since_date.strftime('%Y-%m-%dT%H:%M:%SZ')

        # Build OData filter
        filters = [
            f"from/emailAddress/address eq '{sender_email}'",
            f"receivedDateTime ge {since_str}"
        ]

        if not include_read:
            filters.append("isRead eq false")

        filter_query = " and ".join(filters)

        # Determine endpoint - specific user or all users
        if user_email:
            endpoint = f"users/{user_email}/messages"
        else:
            # Search across all mailboxes (requires Mail.Read permission for all)
            endpoint = "users"
            # Note: Searching all mailboxes requires iterating through users
            # For simplicity, we'll search the authenticated user's mailbox
            # In production, you'd need to implement multi-mailbox search
            endpoint = "me/messages"

        params = {
            '$filter': filter_query,
            '$select': 'id,subject,receivedDateTime,from,body,isRead,hasAttachments',
            '$orderby': 'receivedDateTime desc',
            '$top': 50  # Limit results
        }

        result = self._make_request('GET', endpoint, params=params)
        return result.get('value', [])

    def get_email_body(self, message_id: str, user_email: Optional[str] = None) -> Dict:
        """
        Get full email body content.

        Args:
            message_id: Email message ID
            user_email: User mailbox (defaults to 'me')

        Returns:
            Email body data
        """
        user = user_email or 'me'
        endpoint = f"users/{user}/messages/{message_id}"
        params = {
            '$select': 'body,bodyPreview,subject,receivedDateTime,from'
        }

        return self._make_request('GET', endpoint, params=params)

    def mark_email_as_read(
        self,
        message_id: str,
        user_email: Optional[str] = None
    ) -> bool:
        """
        Mark an email as read.

        Args:
            message_id: Email message ID
            user_email: User mailbox (defaults to 'me')

        Returns:
            True if successful
        """
        user = user_email or 'me'
        endpoint = f"users/{user}/messages/{message_id}"

        try:
            self._make_request('PATCH', endpoint, json_data={'isRead': True})
            return True
        except Exception as e:
            print(f"Failed to mark email as read: {e}")
            return False

    def get_user_mailboxes(self) -> List[Dict]:
        """
        Get list of user mailboxes in the organization.
        Requires User.Read.All permission.

        Returns:
            List of user dictionaries with email addresses
        """
        params = {
            '$select': 'id,mail,displayName,userPrincipalName',
            '$filter': 'mail ne null',
            '$top': 999
        }

        result = self._make_request('GET', 'users', params=params)
        return result.get('value', [])


def test_connection():
    """Test Microsoft Graph connection and email access."""
    try:
        client = MSGraphEmailClient()
        print("✓ Successfully initialized Microsoft Graph client")

        # Test token acquisition
        token = client._get_access_token()
        print(f"✓ Successfully obtained access token (expires at {client.token_expires_at})")

        # Test email fetching
        emails = client.get_emails_from_sender(
            sender_email="noreply@databricks.us",
            hours_back=24,
            include_read=True
        )
        print(f"✓ Successfully fetched {len(emails)} emails from Databricks")

        if emails:
            print(f"\nSample email:")
            print(f"  Subject: {emails[0].get('subject')}")
            print(f"  Received: {emails[0].get('receivedDateTime')}")
            print(f"  Is Read: {emails[0].get('isRead')}")

        return True

    except Exception as e:
        print(f"✗ Error: {e}")
        return False


if __name__ == "__main__":
    # Run connection test
    import sys
    from dotenv import load_dotenv

    # Load environment variables
    env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
    load_dotenv(env_path)

    print("Testing Microsoft Graph Email Client...")
    print("=" * 60)

    success = test_connection()

    print("=" * 60)
    sys.exit(0 if success else 1)
