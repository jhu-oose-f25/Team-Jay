Refactored backend/api.py to reduce duplication and clarify responsibilities: event filtering now flows through a shared EventFilterContext, and combined search uses a CombinedSearchContext with helper mappers so SQL construction and row-to-model mapping live in one place. Nearby search reuses a mapper helper. Profile creation delegates email/username generation, uniqueness checks, and bandit-state initialization to dedicated helpers, tightening SRP. Interest updates now resolve IDs and apply changes via helpers inside a transaction, shrinking endpoint complexity. Removed duplicate get_following_activity logic by extracting a shared query helper and retaining a single route implementation. Overall, the endpoint logic is flatter, DRYer, and easier to extend or test.









