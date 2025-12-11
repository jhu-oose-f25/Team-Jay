# Filter Error Fix: "Something went wrong" When Adding Filters

## Problem

When users add filters, they often see the error:
> "Something went wrong - We couldn't load the events. Please try again."

## Root Causes Identified

### 1. Missing Filter Dependencies in useEffect
**Issue**: The `useEffect` hook that reloads events when filters change was missing several filter dependencies:
- `filters.noiseLevels`
- `filters.groupTypes`
- `filters.bookmarkedOnly`
- `filters.friendsOnly`

**Impact**: When these filters changed, events wouldn't reload, or would reload with stale filter values, causing API errors.

### 2. Generic Error Messages
**Issue**: Error messages were too generic and didn't show the actual API error details.

**Impact**: Users couldn't understand what went wrong, and developers couldn't debug issues.

### 3. Backend Parameter Parsing Errors
**Issue**: Backend could crash if filter parameters were in unexpected formats (e.g., non-string values).

**Impact**: API would return 500 errors for certain filter combinations.

## Fixes Applied

### Frontend Fixes (`page.tsx`)

1. **Added Missing Dependencies**:
   ```typescript
   useEffect(() => {
     // ... reload events
   }, [
     filters.datePreset,
     filters.categories,
     filters.noiseLevels,      // ✅ Added
     filters.groupTypes,        // ✅ Added
     filters.distance,
     filters.rankBy,
     filters.bookmarkedOnly,    // ✅ Added
     filters.friendsOnly,       // ✅ Added
     profileLoading,
     loadEvents,
   ]);
   ```

2. **Improved Error Logging**:
   ```typescript
   catch (err) {
     const errorMsg = err instanceof Error 
       ? err.message 
       : "Failed to load events. Please try again.";
     setError(errorMsg); // ✅ Show actual error message
     console.error("Error loading events:", {
       error: err,
       filters: filters,  // ✅ Log filter state
       profileId: profileId,
     });
   }
   ```

3. **Better Error Display**:
   ```typescript
   <ErrorState 
     onRetry={handleRetry}
     description={error} // ✅ Show actual error message instead of generic text
   />
   ```

### API Client Fixes (`api.ts`)

1. **Extract Detailed Error Messages**:
   ```typescript
   if (!response.ok) {
     // Try to get detailed error message from response
     let errorDetail = "";
     try {
       const errorData = await response.json();
       errorDetail = errorData.detail || errorData.message || "";
     } catch {
       // Fallback to text if not JSON
     }
     
     const errorMessage = errorDetail 
       ? `API request failed (${response.status}): ${errorDetail}`
       : `API request failed: ${response.status} ${response.statusText}`;
     
     console.error("Events API error:", {
       status: response.status,
       detail: errorDetail,
       url: `${API_BASE_URL}/events?${params.toString()}`,
     });
     
     throw new Error(errorMessage);
   }
   ```

### Backend Fixes (`api.py`)

1. **Safe Parameter Parsing**:
   ```python
   def _parse_event_filter_context(...):
       # Safely parse comma-separated lists with error handling
       try:
           category_list = [cat.strip() for cat in categories.split(",") if cat.strip()] if categories else []
       except (AttributeError, ValueError) as e:
           logger.warning(f"Error parsing categories '{categories}': {e}")
           category_list = []
       
       # Same for noise_levels and group_types
   ```

## Testing

After these fixes, you should:

1. **See detailed error messages** instead of generic "Something went wrong"
2. **Events reload correctly** when all filter types change
3. **Backend handles invalid parameters** gracefully instead of crashing

## Common Error Scenarios Now Handled

### Scenario 1: Invalid Filter Format
**Before**: Generic error message
**After**: "API request failed (400): Invalid category format"

### Scenario 2: Missing Required Parameter
**Before**: Generic error message
**After**: "API request failed (400): profile_id is required when bookmarked_only is True"

### Scenario 3: Backend Database Error
**Before**: Generic error message
**After**: "API request failed (500): Database connection error..."

### Scenario 4: Network Timeout
**Before**: Generic error message
**After**: "Request timed out. The server may be slow or unavailable. Please try again."

## Debugging Tips

If you still see errors after adding filters:

1. **Check Browser Console**: Look for detailed error logs with filter state
2. **Check Network Tab**: See the actual API request and response
3. **Check Backend Logs**: Look for warnings about parameter parsing
4. **Verify Filter Values**: Ensure filters are in expected format (arrays, strings, etc.)

## Prevention

To prevent similar issues in the future:

1. **Always include all dependencies** in `useEffect` dependency arrays
2. **Log filter state** when errors occur
3. **Validate parameters** on both frontend and backend
4. **Provide detailed error messages** to help users understand what went wrong

