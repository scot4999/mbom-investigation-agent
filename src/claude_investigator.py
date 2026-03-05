"""
Claude Investigator Module

Uses Claude AI to analyze MBOM vs EBOM discrepancies and generate
intelligent recommendations for fixing the MBOM.
"""

from typing import Dict, List, Optional, Any
from anthropic import Anthropic
import json

from config import get_config
from logging_config import get_claude_logger, LogManager


class ClaudeInvestigator:
    """Uses Claude AI to analyze MBOM discrepancies and suggest fixes."""

    def __init__(self):
        """Initialize Claude investigator."""
        self.config = get_config()
        self.logger = get_claude_logger()

        # Initialize Anthropic client
        self.client = Anthropic(api_key=self.config.anthropic_api_key)
        self.model = self.config.claude_model

        self.logger.info(f"Claude investigator initialized with model: {self.model}")

    def investigate_part_with_context(
        self,
        part_number: str,
        expected_parent: Optional[str],
        jules_search_results: Dict,
        parent_exists_in_jules: bool,
        jules_parent_children: Optional[List[Dict]],
        windchill_data: Optional[Dict],
        windchill_parent_data: Optional[Dict]
    ) -> Dict[str, Any]:
        """
        Investigate a part with EBOM parent context and generate recommendations.

        Args:
            part_number: Part number to investigate
            expected_parent: Expected parent per EBOM structure
            jules_search_results: Results from searching Jules for this part
            parent_exists_in_jules: Whether expected parent exists in Jules
            jules_parent_children: Children of expected parent in Jules (if exists)
            windchill_data: EBOM data for the part
            windchill_parent_data: EBOM data for the expected parent

        Returns:
            Dictionary with investigation results and recommendations
        """
        self.logger.info(f"Investigating part with context: {part_number}")

        found_in_jules_anywhere = jules_search_results.get('found', False)
        found_in_windchill = windchill_data is not None

        # Determine more specific scenario based on EBOM parent context
        scenario = self._determine_scenario_with_context(
            part_number=part_number,
            expected_parent=expected_parent,
            found_in_jules_anywhere=found_in_jules_anywhere,
            jules_locations=jules_search_results.get('locations', []),
            parent_exists_in_jules=parent_exists_in_jules,
            found_in_windchill=found_in_windchill
        )

        # Build enhanced prompt with EBOM parent context
        prompt = self._build_context_investigation_prompt(
            part_number=part_number,
            expected_parent=expected_parent,
            jules_search_results=jules_search_results,
            parent_exists_in_jules=parent_exists_in_jules,
            jules_parent_children=jules_parent_children,
            windchill_data=windchill_data,
            windchill_parent_data=windchill_parent_data,
            scenario=scenario
        )

        # Call Claude API
        try:
            analysis = self._call_claude(prompt)

            return {
                'part_number': part_number,
                'expected_parent': expected_parent,
                'found_in_jules_anywhere': found_in_jules_anywhere,
                'jules_locations': jules_search_results.get('locations', []),
                'parent_exists_in_jules': parent_exists_in_jules,
                'found_in_windchill': found_in_windchill,
                'scenario': scenario,
                'analysis': analysis.get('analysis', ''),
                'recommendations': analysis.get('recommendations', []),
                'priority': analysis.get('priority', 'medium'),
                'confidence': analysis.get('confidence', 'medium'),
                'action_required': analysis.get('action_required', 'verify')
            }

        except Exception as e:
            self.logger.error(f"Claude investigation failed for {part_number}: {e}")
            return self._fallback_investigation_with_context(
                part_number=part_number,
                expected_parent=expected_parent,
                found_in_jules_anywhere=found_in_jules_anywhere,
                parent_exists_in_jules=parent_exists_in_jules,
                found_in_windchill=found_in_windchill
            )

    def investigate_part(
        self,
        part_number: str,
        jules_data: Optional[Dict],
        windchill_data: Optional[Dict]
    ) -> Dict[str, Any]:
        """
        Investigate a part and generate recommendations (legacy method).

        Args:
            part_number: Part number to investigate
            jules_data: Data from Jules MBOM (or None if not found)
            windchill_data: Data from Windchill EBOM (or None if not found)

        Returns:
            Dictionary with:
                - part_number: The part investigated
                - found_in_jules: Boolean
                - found_in_windchill: Boolean
                - analysis: Claude's analysis
                - recommendations: List of recommended actions
                - priority: 'high', 'medium', or 'low'
                - confidence: 'high', 'medium', or 'low'
        """
        self.logger.info(f"Investigating part: {part_number}")

        found_in_jules = jules_data is not None
        found_in_windchill = windchill_data is not None

        # Determine scenario
        if found_in_jules and found_in_windchill:
            scenario = "exists_in_both"
        elif not found_in_jules and found_in_windchill:
            scenario = "missing_from_jules"
        elif found_in_jules and not found_in_windchill:
            scenario = "missing_from_windchill"
        else:
            scenario = "not_in_either"

        # Build prompt
        prompt = self._build_investigation_prompt(
            part_number=part_number,
            jules_data=jules_data,
            windchill_data=windchill_data,
            scenario=scenario
        )

        # Call Claude API
        try:
            analysis = self._call_claude(prompt)

            return {
                'part_number': part_number,
                'found_in_jules': found_in_jules,
                'found_in_windchill': found_in_windchill,
                'scenario': scenario,
                'jules_path': jules_data.get('path_to_end_item') if jules_data else None,
                'windchill_parents': self._extract_parents(windchill_data) if windchill_data else None,
                'analysis': analysis.get('analysis', ''),
                'recommendations': analysis.get('recommendations', []),
                'priority': analysis.get('priority', 'medium'),
                'confidence': analysis.get('confidence', 'medium')
            }

        except Exception as e:
            self.logger.error(f"Claude investigation failed for {part_number}: {e}")
            return self._fallback_investigation(part_number, found_in_jules, found_in_windchill)

    def _determine_scenario_with_context(
        self,
        part_number: str,
        expected_parent: Optional[str],
        found_in_jules_anywhere: bool,
        jules_locations: List[Dict],
        parent_exists_in_jules: bool,
        found_in_windchill: bool
    ) -> str:
        """Determine detailed scenario based on EBOM parent context."""
        if not expected_parent:
            # No EBOM parent context - fall back to simple scenarios
            if found_in_jules_anywhere and found_in_windchill:
                return "exists_in_both"
            elif not found_in_jules_anywhere and found_in_windchill:
                return "missing_from_jules"
            elif found_in_jules_anywhere and not found_in_windchill:
                return "missing_from_windchill"
            else:
                return "not_in_either"

        # Enhanced scenarios with EBOM parent context
        if found_in_jules_anywhere and found_in_windchill:
            # Check if part is in correct location
            correct_location = False
            for location in jules_locations:
                if location.get('immediate_parent') == expected_parent:
                    correct_location = True
                    break

            if correct_location:
                return "part_in_correct_location"
            else:
                return "part_in_wrong_location"

        elif not found_in_jules_anywhere and found_in_windchill:
            if parent_exists_in_jules:
                return "part_missing_parent_exists"
            else:
                return "part_missing_parent_missing"

        elif found_in_jules_anywhere and not found_in_windchill:
            return "part_in_jules_only"

        else:
            return "part_not_found_anywhere"

    def _build_context_investigation_prompt(
        self,
        part_number: str,
        expected_parent: Optional[str],
        jules_search_results: Dict,
        parent_exists_in_jules: bool,
        jules_parent_children: Optional[List[Dict]],
        windchill_data: Optional[Dict],
        windchill_parent_data: Optional[Dict],
        scenario: str
    ) -> str:
        """Build enhanced prompt with EBOM parent context."""

        jules_status = "Found" if jules_search_results.get('found') else "Not found"
        jules_locations_str = "None"
        if jules_search_results.get('locations'):
            locations_list = []
            for loc in jules_search_results['locations']:
                parent = loc.get('immediate_parent', 'Top-level')
                parent_desc = loc.get('parent_description', '')
                locations_list.append(f"Under {parent} ({parent_desc})")
            jules_locations_str = "; ".join(locations_list)

        parent_status = "Exists in Jules" if parent_exists_in_jules else "Not found in Jules"

        children_str = "N/A"
        if jules_parent_children:
            children_str = ", ".join([f"{child['part_number']}" for child in jules_parent_children])

        windchill_status = "Found" if windchill_data else "Not found"
        windchill_parent_status = "Found" if windchill_parent_data else "Not found"

        prompt = f"""You are an expert manufacturing engineer analyzing MBOM discrepancies with EBOM context.

Part Number: {part_number}
Expected EBOM Parent: {expected_parent if expected_parent else "Not specified"}
Scenario: {scenario}

Jules MBOM Status:
- Part exists in Jules: {jules_status}
- Current locations in Jules: {jules_locations_str}
- Expected parent exists in Jules: {parent_status}
- Expected parent's children in Jules: {children_str}

Windchill EBOM Status:
- Part exists in EBOM: {windchill_status}
- Expected parent exists in EBOM: {windchill_parent_status}
- EBOM structure: {json.dumps(windchill_data, indent=2) if windchill_data else "Not found"}
- EBOM parent structure: {json.dumps(windchill_parent_data, indent=2) if windchill_parent_data else "Not found"}

Please provide:
1. Analysis of the discrepancy between EBOM and Jules MBOM
2. Specific actionable recommendations. If adding a part, specify: "Add {part_number} to {expected_parent} in Jules MBOM"
3. Priority based on impact (high/medium/low)
4. Action type: 'add_to_parent', 'move_part', 'verify', 'remove', or 'no_action'

Respond in JSON format:
{{
  "analysis": "Brief analysis explaining the discrepancy",
  "recommendations": [
    "Specific action with exact part numbers and parents"
  ],
  "priority": "high|medium|low",
  "confidence": "high|medium|low",
  "action_required": "add_to_parent|move_part|verify|remove|no_action"
}}
"""

        return prompt

    def _build_investigation_prompt(
        self,
        part_number: str,
        jules_data: Optional[Dict],
        windchill_data: Optional[Dict],
        scenario: str
    ) -> str:
        """Build the prompt for Claude investigation."""

        base_context = f"""You are an expert manufacturing engineer analyzing bill of materials discrepancies.

Part Number: {part_number}
Scenario: {scenario}

MBOM Data (Jules Manufacturing System):
{json.dumps(jules_data, indent=2) if jules_data else "NOT FOUND in Jules MBOM"}

EBOM Data (Windchill Engineering System):
{json.dumps(windchill_data, indent=2) if windchill_data else "NOT FOUND in Windchill EBOM"}

Please analyze this part and provide:
1. A brief analysis of the situation
2. Specific, actionable recommendations to fix the MBOM
3. Priority level (high/medium/low)
4. Your confidence level in the recommendations (high/medium/low)

Respond in JSON format:
{{
  "analysis": "Brief analysis of the situation",
  "recommendations": [
    "Specific action item 1",
    "Specific action item 2"
  ],
  "priority": "high|medium|low",
  "confidence": "high|medium|low"
}}
"""

        return base_context

    def _call_claude(self, prompt: str) -> Dict[str, Any]:
        """
        Call Claude API with the investigation prompt.

        Args:
            prompt: Investigation prompt

        Returns:
            Parsed response dictionary
        """
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.config.claude_max_tokens,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            # Extract text from response
            response_text = response.content[0].text

            self.logger.info(f"Claude API call successful (tokens: {response.usage.input_tokens}/{response.usage.output_tokens})")

            # Try to parse JSON response
            try:
                # Look for JSON block in response
                if "```json" in response_text:
                    json_start = response_text.find("```json") + 7
                    json_end = response_text.find("```", json_start)
                    json_text = response_text[json_start:json_end].strip()
                elif "```" in response_text:
                    json_start = response_text.find("```") + 3
                    json_end = response_text.find("```", json_start)
                    json_text = response_text[json_start:json_end].strip()
                else:
                    json_text = response_text.strip()

                return json.loads(json_text)

            except json.JSONDecodeError:
                # If JSON parsing fails, create structured response
                self.logger.warning("Failed to parse JSON from Claude response, using raw text")
                return {
                    'analysis': response_text,
                    'recommendations': ['Review the analysis and take appropriate action'],
                    'priority': 'medium',
                    'confidence': 'medium'
                }

        except Exception as e:
            self.logger.error(f"Claude API call failed: {e}")
            raise

    def _extract_parents(self, windchill_data: Optional[Dict]) -> Optional[List[str]]:
        """Extract parent part numbers from Windchill data."""
        if not windchill_data:
            return None

        parents = windchill_data.get('ebom_tree', {}).get('parent_assemblies', [])
        return [p['part_number'] for p in parents]

    def _fallback_investigation_with_context(
        self,
        part_number: str,
        expected_parent: Optional[str],
        found_in_jules_anywhere: bool,
        parent_exists_in_jules: bool,
        found_in_windchill: bool
    ) -> Dict[str, Any]:
        """
        Provide fallback investigation results with context when Claude API fails.

        Args:
            part_number: Part number
            expected_parent: Expected parent from EBOM
            found_in_jules_anywhere: Whether part exists anywhere in Jules
            parent_exists_in_jules: Whether expected parent exists in Jules
            found_in_windchill: Whether found in Windchill

        Returns:
            Basic investigation results with context
        """
        if not found_in_jules_anywhere and found_in_windchill and parent_exists_in_jules and expected_parent:
            return {
                'part_number': part_number,
                'expected_parent': expected_parent,
                'found_in_jules_anywhere': False,
                'parent_exists_in_jules': True,
                'found_in_windchill': True,
                'scenario': 'part_missing_parent_exists',
                'analysis': f'Part {part_number} is missing from Jules MBOM. Expected parent {expected_parent} exists in Jules.',
                'recommendations': [
                    f'Add part {part_number} to parent {expected_parent} in Jules MBOM per EBOM structure',
                    'Verify part specifications match EBOM',
                    'Update manufacturing routing if needed'
                ],
                'priority': 'high',
                'confidence': 'high',
                'action_required': 'add_to_parent'
            }
        elif not found_in_jules_anywhere and found_in_windchill and expected_parent:
            return {
                'part_number': part_number,
                'expected_parent': expected_parent,
                'found_in_jules_anywhere': False,
                'parent_exists_in_jules': False,
                'found_in_windchill': True,
                'scenario': 'part_missing_parent_missing',
                'analysis': f'Part {part_number} is missing from Jules MBOM. Expected parent {expected_parent} also not found in Jules.',
                'recommendations': [
                    f'Add parent assembly {expected_parent} to Jules MBOM first',
                    f'Then add part {part_number} under {expected_parent}',
                    'Verify complete EBOM structure for this assembly'
                ],
                'priority': 'high',
                'confidence': 'medium',
                'action_required': 'add_to_parent'
            }
        else:
            # Fall back to legacy investigation
            return self._fallback_investigation(
                part_number=part_number,
                found_in_jules=found_in_jules_anywhere,
                found_in_windchill=found_in_windchill
            )

    def _fallback_investigation(
        self,
        part_number: str,
        found_in_jules: bool,
        found_in_windchill: bool
    ) -> Dict[str, Any]:
        """
        Provide fallback investigation results when Claude API fails.

        Args:
            part_number: Part number
            found_in_jules: Whether found in Jules
            found_in_windchill: Whether found in Windchill

        Returns:
            Basic investigation results
        """
        if found_in_jules and found_in_windchill:
            return {
                'part_number': part_number,
                'found_in_jules': True,
                'found_in_windchill': True,
                'scenario': 'exists_in_both',
                'analysis': 'Part exists in both Jules MBOM and Windchill EBOM. No action required.',
                'recommendations': ['Verify MBOM path matches EBOM structure'],
                'priority': 'low',
                'confidence': 'high'
            }
        elif not found_in_jules and found_in_windchill:
            return {
                'part_number': part_number,
                'found_in_jules': False,
                'found_in_windchill': True,
                'scenario': 'missing_from_jules',
                'analysis': 'Part exists in Windchill EBOM but is missing from Jules MBOM. This needs to be added.',
                'recommendations': [
                    'Add part to Jules MBOM',
                    'Use Windchill EBOM structure as reference for correct parent assembly',
                    'Verify part description and specifications match EBOM'
                ],
                'priority': 'high',
                'confidence': 'high'
            }
        elif found_in_jules and not found_in_windchill:
            return {
                'part_number': part_number,
                'found_in_jules': True,
                'found_in_windchill': False,
                'scenario': 'missing_from_windchill',
                'analysis': 'Part exists in Jules MBOM but not in Windchill EBOM. This may indicate a manufacturing-specific part or data issue.',
                'recommendations': [
                    'Verify if this is a manufacturing-specific part (jigs, fixtures, etc.)',
                    'If not manufacturing-specific, check with engineering to add to EBOM',
                    'Document reason for MBOM-only existence'
                ],
                'priority': 'medium',
                'confidence': 'medium'
            }
        else:
            return {
                'part_number': part_number,
                'found_in_jules': False,
                'found_in_windchill': False,
                'scenario': 'not_in_either',
                'analysis': 'Part not found in either Jules MBOM or Windchill EBOM. This part number may be incorrect or obsolete.',
                'recommendations': [
                    'Verify part number is correct',
                    'Check for typos or alternate part numbers',
                    'Investigate if part is obsolete or superseded',
                    'Contact source system (Databricks) to verify part number'
                ],
                'priority': 'high',
                'confidence': 'high'
            }


if __name__ == "__main__":
    # Test Claude investigator
    import sys

    print("Claude Investigator Test")
    print("=" * 60)

    try:
        investigator = ClaudeInvestigator()
        print("✓ Claude investigator initialized\n")

        # Test scenarios
        test_cases = [
            {
                'part_number': 'TEST-001',
                'jules_data': {
                    'part_number': 'TEST-001',
                    'path_to_end_item': [
                        {'level': 0, 'part_number': 'TEST-001', 'description': 'Widget'},
                        {'level': 1, 'part_number': 'TEST-PARENT', 'description': 'Assembly'}
                    ]
                },
                'windchill_data': {
                    'part_number': 'TEST-001',
                    'description': 'Widget',
                    'ebom_tree': {
                        'parent_assemblies': [
                            {'part_number': 'TEST-PARENT', 'description': 'Assembly'}
                        ]
                    }
                }
            },
            {
                'part_number': 'TEST-002',
                'jules_data': None,
                'windchill_data': {
                    'part_number': 'TEST-002',
                    'description': 'Missing Part',
                    'ebom_tree': {
                        'parent_assemblies': [
                            {'part_number': 'TEST-PARENT', 'description': 'Assembly'}
                        ]
                    }
                }
            },
            {
                'part_number': 'TEST-999',
                'jules_data': None,
                'windchill_data': None
            }
        ]

        for i, test_case in enumerate(test_cases, 1):
            print(f"Test Case {i}: {test_case['part_number']}")
            print("-" * 60)

            result = investigator.investigate_part(
                part_number=test_case['part_number'],
                jules_data=test_case['jules_data'],
                windchill_data=test_case['windchill_data']
            )

            print(f"Scenario: {result['scenario']}")
            print(f"Priority: {result['priority']}")
            print(f"Confidence: {result['confidence']}")
            print(f"\nAnalysis:")
            print(f"  {result['analysis'][:200]}")
            print(f"\nRecommendations:")
            for rec in result['recommendations']:
                print(f"  • {rec}")
            print()

        print("=" * 60)
        print("✓ Claude investigator test complete!")

    except Exception as e:
        print(f"✗ Test failed: {e}")
        sys.exit(1)
