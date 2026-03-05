"""
Windchill API Client

Client for querying the Windchill EBOM system to find part structures.
"""

from typing import List, Dict, Optional, Any
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import time

from config import get_config
from logging_config import get_windchill_logger, LogManager
from mock_api_responses import MockWindchillAPI


class WindchillAPIError(Exception):
    """Raised when Windchill API call fails."""
    pass


class PartNotFoundError(WindchillAPIError):
    """Raised when a part is not found in Windchill."""
    pass


class WindchillClient:
    """Client for interacting with Windchill EBOM API."""

    def __init__(self, use_mock: Optional[bool] = None):
        """
        Initialize Windchill API client.

        Args:
            use_mock: Whether to use mock responses (overrides config)
        """
        self.config = get_config()
        self.logger = get_windchill_logger()

        # Determine if using mock
        if use_mock is not None:
            self.use_mock = use_mock
        else:
            self.use_mock = self.config.windchill_use_mock

        if self.use_mock:
            self.logger.info("Windchill client initialized in MOCK mode")
        else:
            self.base_url = self.config.windchill_api_base_url
            if not self.base_url:
                raise WindchillAPIError(
                    "Windchill API base URL not configured. "
                    "Set WINDCHILL_API_BASE_URL in .env or use mock mode."
                )

            self.api_key = self.config.windchill_api_key
            self.username = self.config.windchill_api_username
            self.password = self.config.windchill_api_password
            self.timeout = self.config.windchill_timeout

            self._setup_session()
            self.logger.info(f"Windchill client initialized: {self.base_url}")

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
            headers['Authorization'] = f'Bearer {self.api_key}'

        return headers

    def _make_request(
        self,
        method: str,
        endpoint: str,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Make authenticated request to Windchill API.

        Args:
            method: HTTP method
            endpoint: API endpoint path
            **kwargs: Additional request arguments

        Returns:
            Response JSON data

        Raises:
            WindchillAPIError: If request fails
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
                api_name="Windchill",
                endpoint=endpoint,
                method=method,
                status_code=response.status_code,
                duration=duration
            )

            # Handle errors
            if response.status_code == 404:
                raise PartNotFoundError(f"Part not found in Windchill")
            elif response.status_code >= 400:
                error_msg = f"Windchill API error: {response.status_code} - {response.text}"
                raise WindchillAPIError(error_msg)

            response.raise_for_status()

            return response.json() if response.text else {}

        except requests.exceptions.Timeout:
            error_msg = f"Windchill API timeout after {self.timeout}s"
            self.logger.error(error_msg)
            LogManager.log_api_call("Windchill", endpoint, method, error=error_msg)
            raise WindchillAPIError(error_msg)

        except requests.exceptions.RequestException as e:
            error_msg = f"Windchill API request failed: {str(e)}"
            self.logger.error(error_msg)
            LogManager.log_api_call("Windchill", endpoint, method, error=error_msg)
            raise WindchillAPIError(error_msg)

    def get_ebom_structure(self, part_number: str) -> Optional[Dict[str, Any]]:
        """
        Get EBOM structure for a part number.

        Returns the engineering BOM showing parent assemblies and child components.

        Args:
            part_number: Part number to query

        Returns:
            Dictionary with:
                - part_number: The queried part
                - description: Part description
                - ebom_tree: Tree with parent_assemblies and child_components
                - exists_in_ebom: Boolean
            Returns None if part not found

        Raises:
            WindchillAPIError: If API call fails
        """
        self.logger.info(f"Querying EBOM structure for: {part_number}")

        if self.use_mock:
            result = MockWindchillAPI.get_ebom_structure(part_number)
            if result:
                self.logger.info(f"Mock: Part {part_number} found in EBOM")
            else:
                self.logger.warning(f"Mock: Part {part_number} not found in EBOM")
            return result

        try:
            endpoint = f"api/ebom/parts/{part_number}"
            return self._make_request('GET', endpoint)
        except PartNotFoundError:
            self.logger.warning(f"Part {part_number} not found in Windchill EBOM")
            return None

    def search_part(self, part_number: str) -> Dict[str, Any]:
        """
        Search for a part in the EBOM.

        Returns all occurrences of the part across different assemblies.

        Args:
            part_number: Part number to search for

        Returns:
            Dictionary with:
                - found: Boolean
                - part_number: The searched part
                - occurrences: List of dicts with parent_part, parent_description, etc.

        Raises:
            WindchillAPIError: If API call fails
        """
        self.logger.info(f"Searching EBOM for: {part_number}")

        if self.use_mock:
            result = MockWindchillAPI.search_part(part_number)
            if result['found']:
                self.logger.info(f"Mock: Part {part_number} found in {len(result['occurrences'])} locations")
            else:
                self.logger.warning(f"Mock: Part {part_number} not found in EBOM")
            return result

        try:
            endpoint = f"api/ebom/search"
            params = {'part_number': part_number}
            return self._make_request('GET', endpoint, params=params)
        except PartNotFoundError:
            return {
                "found": False,
                "part_number": part_number,
                "occurrences": []
            }

    def get_parent_suggestions(self, part_number: str) -> List[Dict[str, Any]]:
        """
        Get suggestions for where a part should be placed based on EBOM.

        Args:
            part_number: Part number

        Returns:
            List of suggested parent assemblies
        """
        # Get EBOM structure
        ebom_data = self.get_ebom_structure(part_number)

        if not ebom_data:
            # Part not in EBOM either
            return []

        # Extract parent assemblies
        parent_assemblies = ebom_data.get('ebom_tree', {}).get('parent_assemblies', [])

        suggestions = []
        for parent in parent_assemblies:
            suggestions.append({
                'parent_part_number': parent['part_number'],
                'parent_description': parent['description'],
                'relationship': parent.get('relationship', 'used_in'),
                'source': 'windchill_ebom',
                'confidence': 'high'  # High confidence since it's in engineering BOM
            })

        return suggestions

    def part_exists(self, part_number: str) -> bool:
        """
        Check if a part exists in Windchill EBOM.

        Args:
            part_number: Part number to check

        Returns:
            True if part exists
        """
        try:
            result = self.get_ebom_structure(part_number)
            return result is not None
        except WindchillAPIError:
            return False


if __name__ == "__main__":
    # Test Windchill client
    from config import reload_config
    import sys

    print("Windchill API Client Test")
    print("=" * 60)

    # Initialize with mock mode
    print("\nTesting with MOCK data...")
    client = WindchillClient(use_mock=True)

    test_parts = ["TEST-001", "TEST-002", "TEST-999"]

    for part in test_parts:
        print(f"\n--- Part: {part} ---")

        # Test EBOM structure
        ebom = client.get_ebom_structure(part)
        if ebom:
            print(f"✓ EBOM found: {ebom.get('description')}")

            parents = ebom.get('ebom_tree', {}).get('parent_assemblies', [])
            if parents:
                print(f"  Parent assemblies ({len(parents)}):")
                for parent in parents:
                    print(f"    └─ {parent['part_number']}: {parent['description']}")

            children = ebom.get('ebom_tree', {}).get('child_components', [])
            if children:
                print(f"  Child components ({len(children)}):")
                for child in children:
                    print(f"    └─ {child['part_number']} (qty: {child.get('quantity', 1)})")
        else:
            print(f"✗ EBOM not found")

        # Test search
        search_result = client.search_part(part)
        if search_result['found']:
            print(f"✓ Search found {len(search_result['occurrences'])} occurrence(s)")
            for occ in search_result['occurrences']:
                print(f"    └─ Used in: {occ['parent_part']}")
        else:
            print(f"✗ Part not found in search")

        # Test parent suggestions
        suggestions = client.get_parent_suggestions(part)
        if suggestions:
            print(f"✓ Suggestions: {len(suggestions)} potential parent(s)")
            for sugg in suggestions:
                print(f"    └─ {sugg['parent_part_number']}: {sugg['parent_description']}")

    print("\n" + "=" * 60)
    print("✓ Windchill client test complete!")

    # Test real API if configured
    if not client.use_mock:
        print("\n" + "=" * 60)
        print("Testing with REAL Windchill API...")
        real_client = WindchillClient(use_mock=False)
        print("⚠ Configure WINDCHILL_API_BASE_URL and credentials to test")
        print("=" * 60)
