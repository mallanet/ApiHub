# Twitter Enhanced Extraction Specification

**Date:** 2026-07-02
**Status:** Pending Implementation

## Goal
Enhance the current social media extraction logic to utilize specific `twitter-api45` endpoints for more targeted information gathering and monitoring of key accounts.

## API Endpoints (`twitter-api45.p.rapidapi.com`)

### 1. General Latest Search
- **Endpoint:** `/search.php`
- **Query Parameters:**
  - `query`: `{keywords}`
  - `search_type`: `Latest`
- **Purpose:** To find the most recent posts based on provided keywords.

### 2. Account Monitoring (Filtered Extraction)
- **Endpoint:** `/replies.php`
- **Query Parameters:**
  - `screenname`: `{account_handle}`
- **Purpose:** To extract the latest tweets/replies from a specific set of high-priority accounts.

## Target Accounts for Monitoring
The following screen names should be iterated over to fetch latest updates:
- `EscXdios`
- `theheiressbitch`
- `weplash`
- `metaverce`
- `micheeeelle13`
- `ssstormzzz`
- `iamnotkimm`

## Implementation Strategy
1. **Update `SocialExtractor`**:
   - Modify the X/Twitter configuration to support `search_type=Latest`.
   - Implement a new method `fetch_account_updates(accounts: List[str])` that calls `/replies.php` for each handle.
2. **Pipeline Integration**:
   - Ensure the data from both endpoints flows into the `CognitiveProcessor` for analysis and geocoding.
3. **Filtering**:
   - The account monitoring serves as a "filter over filter" to prioritize trusted or frequent reporters.
