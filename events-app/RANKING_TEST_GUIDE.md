# 🧪 Baltimore Events App - Ranking System Testing Guide

## 🚀 **Quick Start**

### **Current Status**
- ✅ **Backend**: Running on http://localhost:8000
- ✅ **Frontend**: Running on http://localhost:3001
- ✅ **Database**: Connected with 93 events and user profiles system

### **Access Points**
- **Main App**: http://localhost:3001
- **Ranking Tester**: http://localhost:3001/test-ranking
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/healthz

---

## 🎯 **Enhanced Ranking Features**

### **6 Ranking Options Available**
1. **Recommended (score)** - Smart algorithm based on popularity and relevance
2. **Date (Earliest First)** - Events starting soonest first
3. **Date (Latest First)** - Events starting latest first
4. **Distance (Closest First)** - Nearest events first
5. **Name (A-Z)** - Alphabetical by event name
6. **Name (Z-A)** - Reverse alphabetical by event name

### **Visual Indicators**
- Purple "Sort:" badges when custom ranking is active
- Filter count includes ranking selection
- Real-time response time measurements

---

## 🧪 **Testing Methods**

### **Method 1: Interactive Web Testing**
1. **Open Main App**: http://localhost:3001
2. **Look for "Sort by" dropdown** in the filter bar
3. **Test each ranking option**:
   - Select different ranking methods
   - Observe how events reorder
   - Check that purple badges appear for non-default rankings
4. **Test the Ranking Tester**: http://localhost:3001/test-ranking
   - Click "Test All Rankings" for comprehensive testing
   - Test individual ranking options
   - View detailed results with response times

### **Method 2: Direct API Testing**
```bash
# Test all ranking options via API
curl "http://localhost:8000/events?page=1&page_size=3&rank_by=score"
curl "http://localhost:8000/events?page=1&page_size=3&rank_by=date_asc"
curl "http://localhost:8000/events?page=1&page_size=3&rank_by=date_desc"
curl "http://localhost:8000/events?page=1&page_size=3&rank_by=distance"
curl "http://localhost:8000/events?page=1&page_size=3&rank_by=title_asc"
curl "http://localhost:8000/events?page=1&page_size=3&rank_by=title_desc"
```

### **Method 3: Automated Testing**
The Ranking Tester component provides:
- **Bulk Testing**: Test all rankings at once
- **Individual Testing**: Test specific ranking options
- **Performance Metrics**: Response time measurements
- **Success/Failure Tracking**: Visual indicators for test results
- **Quick API Links**: Direct links to test each endpoint

---

## 📊 **Expected Results**

### **Ranking Behavior**
- **Score**: Events ordered by algorithm (popularity + relevance)
- **Date Asc**: Events starting soonest first
- **Date Desc**: Events starting latest first
- **Distance**: Events ordered by proximity to Baltimore
- **Title Asc**: Alphabetical order (A-Z)
- **Title Desc**: Reverse alphabetical order (Z-A)

### **Performance Expectations**
- **Response Time**: < 500ms for most queries
- **Success Rate**: 100% for all ranking options
- **Data Consistency**: Same total count (93 events) across all rankings

### **Visual Feedback**
- **Purple Badges**: Show active ranking selection
- **Filter Count**: Includes ranking in active filter count
- **Real-time Updates**: Events reorder immediately when ranking changes

---

## 🔧 **Troubleshooting**

### **If Frontend Shows Loading States**
1. **Hard refresh browser**: Cmd+Shift+R (Mac) or Ctrl+Shift+R (Windows)
2. **Check backend status**: http://localhost:8000/healthz
3. **Clear browser cache**: Try incognito/private mode

### **If API Tests Fail**
1. **Check backend logs** for error messages
2. **Verify database connection** in backend logs
3. **Test individual endpoints** using curl commands

### **If Rankings Don't Change**
1. **Check browser console** for JavaScript errors
2. **Verify API responses** contain different event orders
3. **Test with different page sizes** to see more events

---

## 🎉 **Success Criteria**

### **✅ All Tests Pass When:**
- [ ] All 6 ranking options work without errors
- [ ] Events reorder correctly for each ranking method
- [ ] Response times are under 500ms
- [ ] Purple badges appear for non-default rankings
- [ ] Total event count remains consistent (93 events)
- [ ] Frontend updates immediately when ranking changes
- [ ] API documentation shows all ranking parameters

### **🎯 Enhanced Features Working:**
- [ ] 9 events per page display
- [ ] Total pages correctly calculated
- [ ] User profiles and interests system
- [ ] Event-interest mappings
- [ ] Performance-optimized database queries

---

## 🚀 **Next Steps**

1. **Test the main application**: http://localhost:3001
2. **Try the ranking tester**: http://localhost:3001/test-ranking
3. **Experiment with different filters** and ranking combinations
4. **Check the API documentation**: http://localhost:8000/docs

**Your enhanced Baltimore Events App with comprehensive ranking system is ready!** 🎉
