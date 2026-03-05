"""
Jules API Client

Client for querying the Jules Manufacturing system to traverse MBOM parent trees.
"""

from typing import List, Dict, Optional, Any
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import time

from config import get_config
from logging_config import get_jules_logger, LogManager
from mock_api_responses import MockJulesAPI


class JulesAPIError(Exception):
    """Raised when Jules API call fails."""
    pass


class PartNotFoundError(JulesAPIError):
    """Raised when a part is not found in Jules."""
    pass


class JulesClient:
    """Client for interacting with Jules Manufacturing API."""

    def __init__(self, use_mock: Optional[bool] = None):
        """
        Initialize Jules API client.

        Args:
            use_mock: Whether to use mock responses (overrides config)
        """
        self.config = get_config()
        self.logger = get_jules_logger()

        # Determine if using mock
        if use_mock is not None:
            self.use_mock = use_mock
        else:
            self.use_mock = self.config.jules_use_mock

        if self.use_mock:
            self.logger.info("Jules client initialized in MOCK mode")
        else:
            self.base_url = self.config.jules_api_base_url
            if not self.base_url:
                raise JulesAPIError(
                    "Jules API base URL not configured. "
                    "Set JULES_API_BASE_URL in .env or use mock mode."
                )

            self.api_key = self.config.jules_api_key
            self.username = self.config.jules_api_username
            self.password = self.config.jules_api_password
            self.timeout = self.config.jules_timeout

            self._setup_session()
            self.logger.info(f"Jules client initialized: {self.base_url}")

    def _setup_session(self):
        """Set up requests session with retry logic."""
        self.session = requests.Session()

        # Configure retries
        retries = self.config.api_retry_attempts
        retry_strategy = Retry(
            total=retries,
            backoff_factor=self.config.api_retry_delay,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST"]
        )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)

    def _get_headers(self) -> Dict[str, str]:
        """Get request headers with authentication."""
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }

        if self.api_key:
            headers['X-API-Key'] = self.api_key

        return headers

    def _make_request(
        self,
        method: str,
        endpoint: str,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Make authenticated request to Jules API.

        Args:
            method: HTTP method
            endpoint: API endpoint path
            **kwargs: Additional request arguments

        Returns:
            Response JSON data

        Raises:
            JulesAPIError: If request fails
        """
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        headers = self._get_headers()

        # Add authentication if using username/password
        auth = None
        if self.username and self.password:
            auth = (self.username, self.password)

        start_time = time.time()

        try:
            response = self.session.request(
                method=method,
                url=url,
                headers=headers,
                auth=auth,
                timeout=self.timeout,
                **kwargs
            )

            duration = time.time() - start_time

            # Log the API call
            LogManager.log_api_call(
                api_name="Jules",
                endpoint=endpoint,
                method=method,
                status_code=response.status_code,
                duration=duration
            )

            # Handle errors
            if response.status_code == 404:
                raise PartNotFoundError(f"Part not found in Jules")
            elif response.status_code >= 400:
                error_msg = f"Jules API error: {response.status_code} - {response.text}"
                raise JulesAPIError(error_msg)

            response.raise_for_status()

            return response.json() if response.text else {}

        except requests.exceptions.Timeout:
            error_msg = f"Jules API timeout after {self.timeout}s"
            self.logger.error(error_msg)
            LogManager.log_api_call("Jules", endpoint, method, error=error_msg)
            raise JulesAPIError(error_msg)

        except requests.exceptions.RequestException as e:
            error_msg = f"Jules API request failed: {str(e)}"
            self.logger.error(error_msg)
            LogManager.log_api_call("Jules", endpoint, method, error=error_msg)
            raise JulesAPIError(error_msg)

    def get_part_info(self, part_number: str) -> Optional[Dict[str, Any]]:
        """
        Get basic part information.

        Args:
            part_number: Part number to query

        Returns:
            Part information dictionary, or None if not found

        Raises:
            JulesAPIError: If API call fails
        """
        self.logger.info(f"Querying part info: {part_number}")

        if self.use_mock:
            result = MockJulesAPI.get_part_info(part_number)
            if result:
                self.logger.info(f"Mock: Part {part_number} found")
            else:
                self.logger.warning(f"Mock: Part {part_number} not found")
            return result

        try:
            endpoint = f"api/parts/{part_number}"
            return self._make_request('GET', endpoint)
        except PartNotFoundError:
            self.logger.warning(f"Part {part_number} not found in Jules")
            return None

    def get_parent_tree(self, part_number: str) -> Optional[Dict[str, Any]]:
        """
        Get complete parent MBOM tree for a part number.

        Traverses from the part up to the end item, returning the complete path.

        Args:
            part_number: Part number to start from

        Returns:
            Dictionary with:
                - part_number: The queried part
                - path_to_end_item: List of dicts with level, part_number, description
                - exists_in_mbom: Boolean
                - end_item_found: Boolean
            Returns None if part not found

        Raises:
            JulesAPIError: If API call fails
        """
        self.logger.info(f"Traversing parent tree for: {part_number}")

        if self.use_mock:
            result = MockJulesAPI.get_parent_tree(part_number)
            if result:
                path_len = len(result.get('path_to_end_item', []))
                self.logger.info(f"Mock: Part {part_number} has {path_len} level path to end item")
            else:
                self.logger.warning(f"Mock: Part {part_number} not found in MBOM")
            return result

        try:
            # Try direct endpoint if available
            endpoint = f"api/mbom/parents/{part_number}"
            return self._make_request('GET', endpoint)

        except PartNotFoundError:
            self.logger.warning(f"Part {part_number} not found in Jules MBOM")
            return None

        except JulesAPIError as e:
            # If direct endpoint doesn't exist, try manual traversal
            self.logger.info(f"Direct parent tree endpoint failed, trying manual traversal")
            return self._traverse_parents_manually(part_number)

    def _traverse_parents_manually(self, part_number: str) -> Optional[Dict[str, Any]]:
        """
        Manually traverse parent tree by repeatedly querying part info.

        Args:
            part_number: Starting part number

        Returns:
            Parent tree dictionary or None if not found
        """
        path = []
        current_part = part_number
        level = 0
        visited = set()  # Prevent infinite loops

        while current_part and current_part not in visited:
            visited.add(current_part)

            # Get part info
            part_info = self.get_part_info(current_part)

            if not part_info:
                if level == 0:
                    # Starting part not found
                    return None
                else:
                    # Parent not found, stop here
                    break

            # Add to path
            path.append({
                "level": level,
                "part_number": current_part,
                "description": part_info.get("description", ""),
                "is_end_item": part_info.get("is_end_item", False)
            })

            # Check if we reached end item
            if part_info.get("is_end_item"):
                break

            # Move to parent
            parents = part_info.get("parent_parts", [])
            if parents:
                current_part = parents[0]  # Take first parent
                level += 1
            else:
                break

        if not path:
            return None

        return {
            "part_number": part_number,
            "path_to_end_item": path,
            "exists_in_mbom": True,
            "end_item_found": any(p.get("is_end_item") for p in path)
        }

    def part_exists(self, part_number: str) -> bool:
        """
        Check if a part exists in Jules MBOM.

        Args:
            part_number: Part number to check

        Returns:
            True if part exists
        """
        try:
            result = self.get_part_info(part_number)
            return result is not None
        except JulesAPIError:
            return False

    def search_part(self, part_number: str) -> Dict[str, Any]:
        """
        Search for a part anywhere in the MBOM tree.

        Returns all parent paths where this part exists, allowing identification
        of parts that may be present but under a different parent than expected.

        Args:
            part_number: Part number to search for

        Returns:
            Dictionary with:
                - found: Boolean indicating if part exists anywhere
                - part_number: The searched part
                - locations: List of parent paths where part appears
                - exists_in_mbom: Boolean (same as found)

        Raises:
            JulesAPIError: If API call fails
        """
        self.logger.info(f"Searching for part in MBOM: {part_number}")

        if self.use_mock:
            result = MockJulesAPI.search_part(part_number)
            if result['found']:
                self.logger.info(f"Mock: Part {part_number} found in {len(result['locations'])} location(s)")
            else:
                self.logger.warning(f"Mock: Part {part_number} not found anywhere in MBOM")
            return result

        try:
            endpoint = f"api/mbom/search/{part_number}"
            response = self._make_request('GET', endpoint)
            return response

        except PartNotFoundError:
            self.logger.warning(f"Part {part_number} not found anywhere in Jules MBOM")
            return {
                'found': False,
                'part_number': part_number,
                'locations': [],
                'exists_in_mbom': False
            }

    def verify_parent_exists(self, parent_part: str) -> bool:
        """
        Check if a parent part exists in Jules MBOM.

        This is a simple existence check for a parent assembly.

        Args:
            parent_part: Parent part number to verify

        Returns:
            True if parent exists in MBOM, False otherwise
        """
        self.logger.info(f"Verifying parent exists: {parent_part}")

        if self.use_mock:
            result = MockJulesAPI.verify_parent_exists(parent_part)
            self.logger.info(f"Mock: Parent {parent_part} {'exists' if result else 'does not exist'}")
            return result

        try:
            part_info = self.get_part_info(parent_part)
            return part_info is not None
        except (JulesAPIError, PartNotFoundError):
            return False

    def get_child_components(self, parent_part: str) -> Optional[List[Dict[str, Any]]]:
        """
        Get all child components of a parent part in Jules MBOM.

        Args:
            parent_part: Parent part number

        Returns:
            List of child component dictionaries with:
                - part_number: Child part number
                - description: Part description
                - quantity: Quantity used
            Returns None if parent doesn't exist

        Raises:
            JulesAPIError: If API call fails
        """
        self.logger.info(f"Getting child components for: {parent_part}")

        if self.use_mock:
            result = MockJulesAPI.get_child_components(parent_part)
            if result:
                self.logger.info(f"Mock: Parent {parent_part} has {len(result)} child components")
            else:
                self.logger.warning(f"Mock: Parent {parent_part} not found or has no children")
            return result

        try:
            endpoint = f"api/mbom/children/{parent_part}"
            response = self._make_request('GET', endpoint)
            return response.get('children', [])

        except PartNotFoundError:
            self.logger.warning(f"Parent {parent_part} not found in Jules MBOM")
            return None


if __name__ == "__main__":
    # Test Jules client
    from config import reload_config
    import sys

    print("Jules API Client Test")
    print("=" * 60)

    # Initialize with mock mode
    print("\nTesting with MOCK data...")
    client = JulesClient(use_mock=True)

    test_parts = ["TEST-001", "TEST-002", "TEST-999"]

    for part in test_parts:
        print(f"\n--- Part: {part} ---")

        # Test part info
        info = client.get_part_info(part)
        if info:
            print(f"✓ Part found: {info.get('description')}")
        else:
            print(f"✗ Part not found")

        # Test parent tree
        tree = client.get_parent_tree(part)
        if tree:
            print(f"✓ Parent tree found: {len(tree['path_to_end_item'])} levels")
            for level_info in tree['path_to_end_item']:
                indent = "  " * (level_info['level'] + 1)
                marker = "END" if level_info.get('is_end_item') else ""
                print(f"{indent}└─ L{level_info['level']}: {level_info['part_number']} {marker}")
        else:
            print(f"✗ Parent tree not found")

    print("\n" + "=" * 60)
    print("✓ Jules client test complete!")

    # Test real API if configured
    if not client.use_mock:
        print("\n" + "=" * 60)
        print("Testing with REAL Jules API...")
        real_client = JulesClient(use_mock=False)
        print("⚠ Configure JULES_API_BASE_URL and credentials to test")
        print("=" * 60)
