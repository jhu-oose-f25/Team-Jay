"""
Category mapping system for converting API categories to frontend categories.

This module handles the mapping from various data source categories to 
consistent frontend categories, including AI-powered classification for
complex cases.
"""

import re
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

@dataclass
class CategoryMapping:
    """Represents a mapping from source category to frontend category with confidence."""
    frontend_category: str
    confidence: float
    source: str = "mapping"

class CategoryMapper:
    """Maps categories from various sources to consistent frontend categories."""
    
    def __init__(self):
        # Define frontend categories (source of truth)
        self.frontend_categories = {
            "Music", "Arts & Theatre", "Social", "Sports", "Academic", 
            "Film", "Tech", "Volunteering", "Outdoors", "Food", "Other"
        }
        
        # Static mappings from source categories to frontend categories
        self.static_mappings = {
            # Ticketmaster mappings
            "Music": "Music",
            "Arts": "Arts & Theatre", 
            "Arts & Theatre": "Arts & Theatre",
            "Sports": "Sports",
            "Miscellaneous": "Other",
            
            # Eventbrite mappings (from ingest code)
            "103": "Music",      # Music
            "105": "Arts & Theatre",       # Arts & Theatre  
            "104": "Sports",     # Sports & Fitness
            "110": "Tech",       # Technology
            "111": "Social",     # Social
            "108": "Volunteering", # Community & Culture
            "109": "Outdoors",   # Travel & Outdoor
            
            # Baltimore City mappings
            "Social": "Social",
            
            # JHU Events - will use AI classification
            "Academic": None,  # Needs AI classification
        }
        
        # Keywords for AI-based classification
        self.classification_keywords = {
            "Film": ["film", "movie", "screening", "cinema", "documentary", "theater"],
            "Music": ["concert", "music", "band", "jazz", "orchestra", "recital", "performance"],
            "Arts & Theatre": ["art", "gallery", "exhibition", "museum", "painting", "sculpture", "theatre", "theater", "play", "drama", "musical", "stage"],
            "Academic": ["lecture", "seminar", "workshop", "conference", "research", "study"],
            "Tech": ["technology", "tech", "coding", "programming", "software", "digital"],
            "Social": ["social", "networking", "party", "gathering", "meetup"],
            "Sports": ["sports", "fitness", "athletic", "game", "match", "tournament"],
            "Volunteering": ["volunteer", "community", "service", "charity", "help"],
            "Outdoors": ["outdoor", "nature", "hiking", "park", "environmental"],
            "Food": ["food", "dining", "restaurant", "cooking", "culinary", "taste"]
        }
    
    def map_category(self, source_category: str, event_title: str = "", event_description: str = "", provider: str = "") -> CategoryMapping:
        """
        Map a source category to a frontend category.
        
        Args:
            source_category: The category from the data source
            event_title: Event title for AI classification
            event_description: Event description for AI classification  
            provider: Data source provider
            
        Returns:
            CategoryMapping with frontend category and confidence
        """
        # First try static mapping
        if source_category in self.static_mappings:
            mapped = self.static_mappings[source_category]
            if mapped is not None:
                return CategoryMapping(mapped, 1.0, "static")
        
        # For unmapped categories, use AI classification
        return self._ai_classify(event_title, event_description, provider)
    
    def _ai_classify(self, title: str, description: str, provider: str) -> CategoryMapping:
        """
        Use keyword-based classification to determine category.
        This is a simple implementation - could be enhanced with real AI.
        """
        text = f"{title} {description}".lower()
        
        # Score each category based on keyword matches
        scores = {}
        for category, keywords in self.classification_keywords.items():
            score = 0
            for keyword in keywords:
                if keyword in text:
                    score += 1
            scores[category] = score
        
        # Find best match
        if scores:
            best_category = max(scores.items(), key=lambda x: x[1])
            if best_category[1] > 0:
                confidence = min(0.9, best_category[1] / 3.0)  # Cap confidence
                return CategoryMapping(best_category[0], confidence, "ai")
        
        # Default fallback based on provider
        provider_defaults = {
            "jhu_events": "Academic",
            "ticketmaster": "Other", 
            "eventbrite": "Social",
            "baltimore_city": "Social"
        }
        
        default_category = provider_defaults.get(provider, "Other")
        return CategoryMapping(default_category, 0.3, "provider_default")
    
    def get_all_frontend_categories(self) -> List[str]:
        """Get all available frontend categories."""
        return sorted(list(self.frontend_categories))
    
    def validate_frontend_category(self, category: str) -> bool:
        """Check if a category is valid for frontend."""
        return category in self.frontend_categories

# Global instance
category_mapper = CategoryMapper()
