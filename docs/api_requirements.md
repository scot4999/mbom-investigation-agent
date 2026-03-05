# API Requirements and Documentation

This document outlines the requirements and expected behavior for the Jules and Windchill API integrations.

## Jules Manufacturing API

### Purpose
Query the Jules manufacturing system to traverse the MBOM (Manufacturing Bill of Materials) parent tree from a given part number up to the end item.

### Required Operations

#### 1. Get Part Information
```
GET /api/parts/{part_number}
```
**Response:**
```json
{
  "part_number": "12345",
  "description": "Widget Assembly",
  "status": "active",
  "type": "assembly",
  "parent_parts": ["67890"],
  "is_end_item": false
}
```

#### 2. Get Parent MBOM Tree
```
GET /api/mbom/parents/{part_number}
```
**Response:**
```json
{
  "part_number": "12345",
  "path_to_end_item": [
    {
      "level": 0,
      "part_number": "12345",
      "description": "Widget Assembly"
    },
    {
      "level": 1,
      "part_number": "67890",
      "description": "Main Assembly"
    },
    {
      "level": 2,
      "part_number": "99999",
      "description": "End Item",
      "is_end_item": true
    }
  ],
  "exists_in_mbom": true
}
```

### Authentication
- **Method**: API Key (Header: `X-API-Key`) OR Basic Auth (username/password)
- **Base URL**: To be provided (e.g., `https://jules.company.com/api`)

### Error Handling
- `404`: Part not found in Jules MBOM
- `401`: Authentication failed
- `500`: Server error

### Notes
- **To be completed by user**: Provide actual Jules API documentation URL
- **To be completed by user**: Provide test credentials
- **To be completed by user**: Confirm API endpoint paths and response format

---

## Windchill EBOM API

### Purpose
Query the Windchill system to retrieve the EBOM (Engineering Bill of Materials) structure for a given part number. Used to suggest where missing parts should be placed in Jules MBOM.

### Required Operations

#### 1. Get Part EBOM Structure
```
GET /api/ebom/parts/{part_number}
```
**Response:**
```json
{
  "part_number": "12345",
  "description": "Widget Assembly",
  "ebom_tree": {
    "parent_assemblies": [
      {
        "part_number": "67890",
        "description": "Main Assembly",
        "relationship": "used_in"
      }
    ],
    "child_components": [
      {
        "part_number": "11111",
        "description": "Sub-component",
        "quantity": 2
      }
    ]
  },
  "exists_in_ebom": true
}
```

#### 2. Search Part in EBOM
```
GET /api/ebom/search?part_number={part_number}
```
**Response:**
```json
{
  "found": true,
  "part_number": "12345",
  "occurrences": [
    {
      "parent_part": "67890",
      "parent_description": "Main Assembly",
      "position": "A01",
      "quantity": 1
    }
  ]
}
```

### Authentication
- **Method**: API Key (Header: `Authorization: Bearer {token}`) OR Basic Auth
- **Base URL**: To be provided (e.g., `https://windchill.company.com/api`)

### Error Handling
- `404`: Part not found in Windchill EBOM
- `401`: Authentication failed
- `500`: Server error

### Notes
- **To be completed by user**: Provide actual Windchill API documentation URL
- **To be completed by user**: Provide test credentials
- **To be completed by user**: Confirm API endpoint paths and response format

---

## Mock Data for Testing

### Sample Part Numbers
For testing without live API access, use these mock scenarios:

#### Scenario 1: Part exists in both Jules and Windchill
- Part Number: `TEST-001`
- Expected: Found in Jules MBOM with path to end item
- Expected: Found in Windchill EBOM with same structure

#### Scenario 2: Part missing from Jules, exists in Windchill
- Part Number: `TEST-002`
- Expected: Not found in Jules (404)
- Expected: Found in Windchill, used in assembly `TEST-PARENT-001`
- Action: Suggest adding to Jules under `TEST-PARENT-001`

#### Scenario 3: Part not in either system
- Part Number: `TEST-999`
- Expected: Not found in Jules (404)
- Expected: Not found in Windchill (404)
- Action: Alert that part doesn't exist in either system

---

## Integration Checklist

Before deploying to production:

### Jules API
- [ ] Obtain API documentation
- [ ] Get API credentials (key or username/password)
- [ ] Confirm base URL
- [ ] Test connection with sample part number
- [ ] Verify parent tree traversal works correctly
- [ ] Confirm handling of parts not in MBOM
- [ ] Test rate limiting and error responses

### Windchill API
- [ ] Obtain API documentation
- [ ] Get API credentials
- [ ] Confirm base URL
- [ ] Test connection with sample part number
- [ ] Verify EBOM structure retrieval
- [ ] Confirm search functionality
- [ ] Test rate limiting and error responses

### Both APIs
- [ ] Document rate limits
- [ ] Set up error monitoring
- [ ] Configure timeout values
- [ ] Test retry logic
- [ ] Verify SSL certificate handling

---

## User Action Required

**Please provide the following information:**

1. **Jules API**:
   - API documentation URL or endpoints
   - Authentication method and credentials
   - Base URL
   - Sample part numbers for testing

2. **Windchill API**:
   - API documentation URL or endpoints
   - Authentication method and credentials
   - Base URL
   - Sample part numbers for testing

3. **Test Data**:
   - A few real part numbers that should exist in Jules MBOM
   - A few part numbers that are missing from Jules but exist in Windchill
   - Expected MBOM structure for validation

**Where to add this information:**
- Update this file with actual API details
- Add credentials to `.env` file (never commit to version control)
- Share sample API responses for more accurate mock development

---

## Contact

For API access issues:
- **Jules**: Contact IT or Jules system administrator
- **Windchill**: Contact engineering IT or Windchill administrator
