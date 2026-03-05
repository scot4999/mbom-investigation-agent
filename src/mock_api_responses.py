"""
Mock API Responses for Testing

This module provides mock responses for Jules and Windchill APIs
to enable development and testing without live API access.
"""

from typing import Dict, Optional, List


class MockJulesAPI:
    """Mock responses for Jules Manufacturing API."""

    # Sample parts database
    PARTS_DB = {
        "TEST-001": {
            "part_number": "TEST-001",
            "description": "Test Widget Assembly",
            "status": "active",
            "type": "assembly",
            "parent_parts": ["TEST-PARENT-001"],
            "is_end_item": False
        },
        "TEST-PARENT-001": {
            "part_number": "TEST-PARENT-001",
            "description": "Main Test Assembly",
            "status": "active",
            "type": "assembly",
            "parent_parts": ["TEST-END-ITEM"],
            "is_end_item": False
        },
        "TEST-END-ITEM": {
            "part_number": "TEST-END-ITEM",
            "description": "Test End Item Product",
            "status": "active",
            "type": "end_item",
            "parent_parts": [],
            "is_end_item": True
        },
        "TEST-003": {
            "part_number": "TEST-003",
            "description": "Another Test Component",
            "status": "active",
            "type": "component",
            "parent_parts": ["TEST-001"],
            "is_end_item": False
        },
        # Realistic example parts from the plan
        "000-062-2504-0075": {
            "part_number": "000-062-2504-0075",
            "description": "MAIN ASSEMBLY HOUSING",
            "status": "active",
            "type": "assembly",
            "parent_parts": ["000-062-2504-0070"],
            "is_end_item": False
        },
        "000-062-2504-0070": {
            "part_number": "000-062-2504-0070",
            "description": "TOP LEVEL ASSEMBLY",
            "status": "active",
            "type": "assembly",
            "parent_parts": ["000-062-2504-0001"],
            "is_end_item": False
        },
        "000-062-2504-0001": {
            "part_number": "000-062-2504-0001",
            "description": "END ITEM PRODUCT",
            "status": "active",
            "type": "end_item",
            "parent_parts": [],
            "is_end_item": True
        },
        # Part that exists but in WRONG location (different parent)
        "000-062-2504-0080": {
            "part_number": "000-062-2504-0080",
            "description": "SENSOR MODULE",
            "status": "active",
            "type": "component",
            "parent_parts": ["000-062-2504-0070"],  # In Jules under 0070, but EBOM says should be under 0075
            "is_end_item": False
        }
    }

    @staticmethod
    def get_part_info(part_number: str) -> Optional[Dict]:
        """Mock: Get part information."""
        return MockJulesAPI.PARTS_DB.get(part_number)

    @staticmethod
    def get_parent_tree(part_number: str) -> Optional[Dict]:
        """Mock: Get complete parent tree path to end item."""
        if part_number not in MockJulesAPI.PARTS_DB:
            return None

        path = []
        current_part = part_number
        level = 0
        visited = set()  # Prevent infinite loops

        while current_part and current_part not in visited:
            visited.add(current_part)
            part_info = MockJulesAPI.PARTS_DB.get(current_part)

            if not part_info:
                break

            path.append({
                "level": level,
                "part_number": current_part,
                "description": part_info["description"],
                "is_end_item": part_info.get("is_end_item", False)
            })

            if part_info.get("is_end_item"):
                break

            # Move to parent
            parents = part_info.get("parent_parts", [])
            current_part = parents[0] if parents else None
            level += 1

        return {
            "part_number": part_number,
            "path_to_end_item": path,
            "exists_in_mbom": True,
            "end_item_found": any(p.get("is_end_item") for p in path)
        }

    @staticmethod
    def search_part(part_number: str) -> Dict:
        """
        Mock: Search for a part anywhere in the MBOM tree.

        Returns all locations where this part appears with its parent paths.
        """
        if part_number not in MockJulesAPI.PARTS_DB:
            return {
                'found': False,
                'part_number': part_number,
                'locations': [],
                'exists_in_mbom': False
            }

        part_info = MockJulesAPI.PARTS_DB[part_number]

        # Build locations list - each location is a parent path
        locations = []
        parent_parts = part_info.get("parent_parts", [])

        if parent_parts:
            for parent in parent_parts:
                # Get full path to end item for this parent
                parent_tree = MockJulesAPI.get_parent_tree(parent)
                if parent_tree:
                    locations.append({
                        'immediate_parent': parent,
                        'parent_description': MockJulesAPI.PARTS_DB.get(parent, {}).get('description', ''),
                        'full_path_to_end_item': parent_tree['path_to_end_item']
                    })
        else:
            # Part has no parents (might be an end item itself)
            locations.append({
                'immediate_parent': None,
                'parent_description': 'Top-level item',
                'full_path_to_end_item': []
            })

        return {
            'found': True,
            'part_number': part_number,
            'description': part_info.get('description', ''),
            'locations': locations,
            'exists_in_mbom': True
        }

    @staticmethod
    def verify_parent_exists(parent_part: str) -> bool:
        """Mock: Check if a parent part exists in MBOM."""
        return parent_part in MockJulesAPI.PARTS_DB

    @staticmethod
    def get_child_components(parent_part: str) -> Optional[List[Dict]]:
        """
        Mock: Get all child components of a parent part.

        Returns list of children by searching for parts that have this as a parent.
        """
        if parent_part not in MockJulesAPI.PARTS_DB:
            return None

        children = []

        # Search for all parts that have this part as a parent
        for part_number, part_data in MockJulesAPI.PARTS_DB.items():
            if parent_part in part_data.get('parent_parts', []):
                children.append({
                    'part_number': part_number,
                    'description': part_data.get('description', ''),
                    'quantity': 1,  # Default quantity
                    'type': part_data.get('type', 'component')
                })

        return children


class MockWindchillAPI:
    """Mock responses for Windchill EBOM API."""

    # Sample EBOM database
    EBOM_DB = {
        "TEST-001": {
            "part_number": "TEST-001",
            "description": "Test Widget Assembly",
            "ebom_tree": {
                "parent_assemblies": [
                    {
                        "part_number": "TEST-PARENT-001",
                        "description": "Main Test Assembly",
                        "relationship": "used_in"
                    }
                ],
                "child_components": [
                    {
                        "part_number": "TEST-003",
                        "description": "Another Test Component",
                        "quantity": 2
                    }
                ]
            },
            "exists_in_ebom": True
        },
        "TEST-002": {
            "part_number": "TEST-002",
            "description": "Missing MBOM Part",
            "ebom_tree": {
                "parent_assemblies": [
                    {
                        "part_number": "TEST-PARENT-001",
                        "description": "Main Test Assembly",
                        "relationship": "used_in"
                    }
                ],
                "child_components": []
            },
            "exists_in_ebom": True
        },
        "TEST-003": {
            "part_number": "TEST-003",
            "description": "Another Test Component",
            "ebom_tree": {
                "parent_assemblies": [
                    {
                        "part_number": "TEST-001",
                        "description": "Test Widget Assembly",
                        "relationship": "used_in"
                    }
                ],
                "child_components": []
            },
            "exists_in_ebom": True
        },
        "TEST-PARENT-001": {
            "part_number": "TEST-PARENT-001",
            "description": "Main Test Assembly",
            "ebom_tree": {
                "parent_assemblies": [
                    {
                        "part_number": "TEST-END-ITEM",
                        "description": "Test End Item Product",
                        "relationship": "used_in"
                    }
                ],
                "child_components": [
                    {
                        "part_number": "TEST-001",
                        "description": "Test Widget Assembly",
                        "quantity": 1
                    },
                    {
                        "part_number": "TEST-002",
                        "description": "Missing MBOM Part",
                        "quantity": 1
                    }
                ]
            },
            "exists_in_ebom": True
        },
        # Realistic example: Part MISSING from Jules but exists in EBOM
        "000-062-2504-0079": {
            "part_number": "000-062-2504-0079",
            "description": "PRESSURE TRANSDUCER",
            "ebom_tree": {
                "parent_assemblies": [
                    {
                        "part_number": "000-062-2504-0075",
                        "description": "MAIN ASSEMBLY HOUSING",
                        "relationship": "used_in"
                    }
                ],
                "child_components": []
            },
            "exists_in_ebom": True
        },
        "000-062-2504-0075": {
            "part_number": "000-062-2504-0075",
            "description": "MAIN ASSEMBLY HOUSING",
            "ebom_tree": {
                "parent_assemblies": [
                    {
                        "part_number": "000-062-2504-0070",
                        "description": "TOP LEVEL ASSEMBLY",
                        "relationship": "used_in"
                    }
                ],
                "child_components": [
                    {
                        "part_number": "000-062-2504-0079",
                        "description": "PRESSURE TRANSDUCER",
                        "quantity": 1
                    },
                    {
                        "part_number": "000-062-2504-0080",
                        "description": "SENSOR MODULE",
                        "quantity": 1
                    }
                ]
            },
            "exists_in_ebom": True
        },
        "000-062-2504-0070": {
            "part_number": "000-062-2504-0070",
            "description": "TOP LEVEL ASSEMBLY",
            "ebom_tree": {
                "parent_assemblies": [
                    {
                        "part_number": "000-062-2504-0001",
                        "description": "END ITEM PRODUCT",
                        "relationship": "used_in"
                    }
                ],
                "child_components": [
                    {
                        "part_number": "000-062-2504-0075",
                        "description": "MAIN ASSEMBLY HOUSING",
                        "quantity": 1
                    }
                ]
            },
            "exists_in_ebom": True
        },
        # Part in WRONG location: EBOM says should be under 0075, but Jules has it under 0070
        "000-062-2504-0080": {
            "part_number": "000-062-2504-0080",
            "description": "SENSOR MODULE",
            "ebom_tree": {
                "parent_assemblies": [
                    {
                        "part_number": "000-062-2504-0075",  # EBOM says under 0075
                        "description": "MAIN ASSEMBLY HOUSING",
                        "relationship": "used_in"
                    }
                ],
                "child_components": []
            },
            "exists_in_ebom": True
        }
    }

    @staticmethod
    def get_ebom_structure(part_number: str) -> Optional[Dict]:
        """Mock: Get EBOM structure for a part."""
        return MockWindchillAPI.EBOM_DB.get(part_number)

    @staticmethod
    def search_part(part_number: str) -> Dict:
        """Mock: Search for part in EBOM."""
        ebom_data = MockWindchillAPI.EBOM_DB.get(part_number)

        if not ebom_data:
            return {
                "found": False,
                "part_number": part_number,
                "occurrences": []
            }

        occurrences = []
        for parent in ebom_data["ebom_tree"].get("parent_assemblies", []):
            occurrences.append({
                "parent_part": parent["part_number"],
                "parent_description": parent["description"],
                "relationship": parent.get("relationship", "used_in"),
                "quantity": 1  # Default quantity
            })

        return {
            "found": True,
            "part_number": part_number,
            "occurrences": occurrences
        }


# Test scenarios for development
TEST_SCENARIOS = {
    "exists_in_both": {
        "part_number": "TEST-001",
        "description": "Part exists in both Jules MBOM and Windchill EBOM",
        "expected_jules": "found_with_path",
        "expected_windchill": "found",
        "expected_action": "no_action_needed"
    },
    "missing_from_jules": {
        "part_number": "TEST-002",
        "description": "Part missing from Jules but exists in Windchill",
        "expected_jules": "not_found",
        "expected_windchill": "found_in_TEST-PARENT-001",
        "expected_action": "suggest_adding_to_jules_under_TEST-PARENT-001"
    },
    "not_in_either": {
        "part_number": "TEST-999",
        "description": "Part doesn't exist in either system",
        "expected_jules": "not_found",
        "expected_windchill": "not_found",
        "expected_action": "alert_part_not_found_anywhere"
    },
    "simple_component": {
        "part_number": "TEST-003",
        "description": "Simple component with clear parent",
        "expected_jules": "found_with_path",
        "expected_windchill": "found",
        "expected_action": "no_action_needed"
    }
}


def get_test_scenario(scenario_name: str) -> Optional[Dict]:
    """
    Get a test scenario for development.

    Args:
        scenario_name: Name of the scenario
                      ('exists_in_both', 'missing_from_jules', 'not_in_either')

    Returns:
        Test scenario dictionary
    """
    return TEST_SCENARIOS.get(scenario_name)


def list_test_scenarios() -> List[str]:
    """Get list of available test scenarios."""
    return list(TEST_SCENARIOS.keys())


if __name__ == "__main__":
    # Demo mock APIs
    print("Mock Jules API Demo")
    print("=" * 60)

    for part in ["TEST-001", "TEST-002", "TEST-999"]:
        print(f"\nPart: {part}")
        info = MockJulesAPI.get_part_info(part)
        tree = MockJulesAPI.get_parent_tree(part)

        if info:
            print(f"  Info: {info['description']}")
        else:
            print("  Info: Not found")

        if tree:
            print(f"  Path: {len(tree['path_to_end_item'])} levels")
            for level_info in tree['path_to_end_item']:
                indent = "  " * (level_info['level'] + 1)
                print(f"{indent}└─ {level_info['part_number']}: {level_info['description']}")
        else:
            print("  Path: Not found")

    print("\n" + "=" * 60)
    print("Mock Windchill API Demo")
    print("=" * 60)

    for part in ["TEST-001", "TEST-002", "TEST-999"]:
        print(f"\nPart: {part}")
        ebom = MockWindchillAPI.get_ebom_structure(part)
        search = MockWindchillAPI.search_part(part)

        if ebom:
            print(f"  EBOM: {ebom['description']}")
            parents = ebom['ebom_tree'].get('parent_assemblies', [])
            if parents:
                print(f"  Used in: {', '.join(p['part_number'] for p in parents)}")
        else:
            print("  EBOM: Not found")

        print(f"  Search: {'Found' if search['found'] else 'Not found'}")
        if search['occurrences']:
            print(f"  Occurrences: {len(search['occurrences'])}")

    print("\n" + "=" * 60)
    print("\nAvailable test scenarios:")
    for scenario_name in list_test_scenarios():
        scenario = get_test_scenario(scenario_name)
        print(f"  - {scenario_name}: {scenario['description']}")
