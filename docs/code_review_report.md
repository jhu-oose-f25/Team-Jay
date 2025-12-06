# Code Review Report

## Lily's Contributions

Overall, I focused on the backend review on design and maintainability. The architecture works but some endpoints are too large and mix concerns (API handlers, bandit explanations, LLM classification). So mostly I focused on breaking common logic into helpers (filters, queries, state updates, LLM call/retry) to make the code easier to follow and test. Naming is mostly clear; comments are pretty clear. Style is consistent accross authors;

Refactored the events listing endpoint to extract duplicated filter parsing/building into a reusable context and helper functions, making it more simple and ensuring consistent behavior across count, non-score, and re-ranked code paths. Emphasized SRP/DRY/OCP by simplifying filter logic, making future filter additions safer and clearer, and keeping distance calculations tied to request coordinates.

Refactored backend/bandit.py to break up the largest hotspots: build_explanations_rich now delegates to small helpers for interest contribution detection, time-based reasons, model-attribution assembly, and final filtering, reducing branching and making the explanation pipeline easier to reason about. The LinUCB feedback update flow now uses _load_bandit_state, _fetch_event_context, and _linucb_update so update_bandit_state_from_feedback just orchestrates validation, feature build, and matrix updates, improving readability and testability of the core math.

There didnt seem to be any code smells in db.py. The methods were pretty short and it seemed well formed.

Category mapper also was simple and readable code with very low complexity.

Refactored backend/classify.py to DRY the LLM call/retry/fallback logic via LLMCallConfig and _call_llm_with_backoff; category and noise-level Ollama callers now use the shared helper with minimal parsing callbacks.
This centralizes chat-generate fallback, retry handling, and heuristic fallback, reducing duplicated code paths across classifiers.

Run_ingest is clear and simple. It doesn't seem to need changes.

## Nancy's Contributions

### Security Fix (db.py)
During our code review, we discovered that production database credentials were hardcoded in backend/db.py, creating a serious security risk. I resolved this by removing the hardcoded credentials and requiring the DATABASE_URL to be set through environment variables, with a clear error if it is missing. I also added an env.example template for secure setup guidance and updated .gitignore to prevent local environment files from being committed. This fix eliminated the vulnerability and established a secure credential management workflow for the team.

### Frontend Constants (DRY Principle)
I identified code duplication where category definitions, emojis, noise levels, and group types were defined separately in both event-card.tsx and filter-bar.tsx. To follow the DRY (Don't Repeat Yourself) principle, I created a new shared constants file at frontend/src/lib/constants.ts that serves as a single source of truth for all these values. I then refactored both components to import from this shared file, reducing over 100 lines of duplicated code. This makes future updates easier—changing a category or emoji now only requires editing one file instead of multiple components, reducing maintenance burden and preventing inconsistencies.

### Frontend Testing Setup
I established a complete frontend testing infrastructure that was previously non-existent (0 test files before). I configured Jest with React Testing Library, created jest.config.js and jest.setup.js with proper TypeScript support and Next.js mocking, and wrote three comprehensive test suites: EventCard.test.tsx (testing bookmark functionality, event rendering, and explanations), FilterBar.test.tsx (testing filter state management and user interactions), and InterestsPicker.test.tsx (testing interest selection and weight adjustments). These tests provide a foundation for maintaining code quality and preventing regressions as the frontend evolves, with tests covering critical user interactions like bookmarking events and adjusting preferences.

### Backend Test Improvements
I enhanced the quality of backend tests by adding comprehensive assertions that go beyond just checking status codes. In test_profiles_api.py, I improved tests to validate complete response structure (checking for id, created_at, username, email fields), verify UUID format correctness, validate timestamp formats (ISO 8601), and confirm that returned data matches input values. These improvements catch more potential bugs by ensuring the API returns properly formatted data with all expected fields, not just successful status codes. This makes our test suite more robust and helps prevent regressions when modifying API responses.

### Edge Case Testing
I added comprehensive edge case tests to ensure robust error handling throughout the API. Created test_edge_cases.py with 15 comprehensive tests covering profile edge cases (invalid emails, nonexistent profiles, invalid UUIDs, duplicate emails), feedback validation (ratings outside the 1-5 range, missing required fields, nonexistent profiles/events, malformed UUIDs), and event search edge cases (invalid page sizes, negative pages, invalid categories, empty results). These tests ensure the API properly validates input, returns appropriate error codes (404, 422, 400), and handles edge cases gracefully. This comprehensive error testing prevents the API from crashing or behaving unexpectedly when receiving invalid input, significantly improving overall system reliability and user experience.

### Documentation & Docstrings
I enhanced code documentation by adding comprehensive docstrings to critical functions that were previously undocumented. In backend/dedupe.py, I added detailed docstrings to get_event_aliases() explaining the duplicate detection system, get_canonical_event() describing how canonical events are identified, and _trigram_similarity() documenting the PostgreSQL pg_trgm algorithm used for fuzzy string matching with examples showing when strings are considered duplicates (similarity > 0.7). These docstrings include parameter descriptions, return value explanations, usage examples, and explain the algorithms used, making it much easier for future developers to understand the deduplication logic without having to reverse-engineer the code.

### CORS Security Configuration
I improved the CORS configuration in backend/api.py to use environment variables instead of hardcoded wildcard origins. The CORS_ORIGINS environment variable now allows configurable allowed origins, supporting both single and multiple domains via comma-separated values. This enhances security by allowing production deployments to restrict CORS to specific frontend domains while maintaining development flexibility.

