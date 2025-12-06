"""
Baltimore City events scraper implementation.

This module handles scraping events from Baltimore City government websites
and normalizing them to our unified schema.

Design Notes:
- Uses BeautifulSoup for HTML parsing
- Implements Template Method pattern via BaseIngestJob
- Applies LLM classification for category and noise level refinement
"""

import re
import logging
import requests
from bs4 import BeautifulSoup
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from .base import BaseIngestJob, IngestJobParams
from backend.classify import classify_event_category, classify_event_noise_level

logger = logging.getLogger(__name__)


class BaltimoreCityScraperJob(BaseIngestJob):
    """Scraper job for Baltimore City events."""
    
    def __init__(self, params: IngestJobParams):
        super().__init__(params)
        self.base_urls = [
            'https://www.baltimorecity.gov/events',
            'https://www.baltimorecity.gov/calendar',
            'https://www.baltimorecity.gov/news',
        ]
    
    def get_source_name(self) -> str:
        return 'baltimore_city'
    
    def fetch_data(self) -> List[Dict[str, Any]]:
        """Scrape events from Baltimore City websites."""
        events = []
        
        for url in self.base_urls:
            try:
                page_events = self._scrape_page(url)
                events.extend(page_events)
                
                # Limit total events if specified
                if self.params.limit and len(events) >= self.params.limit:
                    events = events[:self.params.limit]
                    break
                    
            except Exception as e:
                self.log_error(f"Error scraping {url}: {str(e)}")
        
        logger.info(f"Scraped {len(events)} events from Baltimore City websites")
        return events
    
    def _scrape_page(self, url: str) -> List[Dict[str, Any]]:
        """Scrape a single page for events."""
        events = []
        
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for common event patterns
            event_selectors = [
                '.event-item',
                '.calendar-event',
                '.news-item',
                '.event',
                '[class*="event"]',
                '[class*="calendar"]',
            ]
            
            for selector in event_selectors:
                elements = soup.select(selector)
                for element in elements:
                    event_data = self._extract_event_from_element(element, url)
                    if event_data:
                        events.append(event_data)
            
        except requests.exceptions.RequestException as e:
            self.log_error(f"Failed to fetch {url}: {str(e)}")
        except Exception as e:
            self.log_error(f"Error parsing {url}: {str(e)}")
        
        return events
    
    def _extract_event_from_element(self, element, base_url: str) -> Optional[Dict[str, Any]]:
        """Extract event data from a DOM element."""
        try:
            # Extract title
            title_selectors = ['h1', 'h2', 'h3', '.title', '.event-title', 'a']
            title = self._extract_text_by_selectors(element, title_selectors)
            
            if not title or len(title.strip()) < 5:
                return None
            
            # Extract description
            desc_selectors = ['.description', '.content', '.summary', 'p']
            description = self._extract_text_by_selectors(element, desc_selectors)
            
            # Extract date
            date_text = self._extract_date_from_element(element)
            start_at = self._parse_date(date_text)
            
            if not start_at:
                return None
            
            # Extract location
            location_selectors = ['.location', '.venue', '.address', '.where']
            location = self._extract_text_by_selectors(element, location_selectors)
            
            # Extract link
            link_element = element.find('a')
            url = None
            if link_element and link_element.get('href'):
                href = link_element['href']
                if href.startswith('http'):
                    url = href
                elif href.startswith('/'):
                    url = f"https://www.baltimorecity.gov{href}"
                else:
                    url = f"{base_url}/{href}"
            
            return {
                'title': title.strip(),
                'description': description.strip() if description else '',
                'start_at': start_at.isoformat() if start_at else None,  # Convert to ISO string for raw_data
                'location': location.strip() if location else 'Baltimore, MD',
                'url': url,
                'source_url': base_url,
                'raw_html': str(element)[:1000],  # Store first 1000 chars for debugging
                'scraped_at': datetime.now().isoformat(),  # Add timestamp for debugging
            }
            
        except Exception as e:
            self.log_error(f"Error extracting event from element: {str(e)}")
            return None
    
    def _extract_text_by_selectors(self, element, selectors: List[str]) -> Optional[str]:
        """Extract text using multiple CSS selectors."""
        for selector in selectors:
            found = element.select_one(selector)
            if found:
                text = found.get_text(strip=True)
                if text:
                    return text
        return None
    
    def _extract_date_from_element(self, element) -> Optional[str]:
        """Extract date text from element."""
        # Look for date patterns
        date_selectors = ['.date', '.event-date', '.calendar-date', 'time']
        
        for selector in date_selectors:
            date_element = element.select_one(selector)
            if date_element:
                # Check for datetime attribute first
                datetime_attr = date_element.get('datetime')
                if datetime_attr:
                    return datetime_attr
                
                # Otherwise get text content
                date_text = date_element.get_text(strip=True)
                if date_text:
                    return date_text
        
        # Look for date patterns in all text
        all_text = element.get_text()
        date_patterns = [
            r'\b\d{1,2}/\d{1,2}/\d{4}\b',  # MM/DD/YYYY
            r'\b\d{1,2}-\d{1,2}-\d{4}\b',  # MM-DD-YYYY
            r'\b\w+ \d{1,2}, \d{4}\b',     # Month DD, YYYY
            r'\b\d{4}-\d{2}-\d{2}\b',     # YYYY-MM-DD
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, all_text)
            if match:
                return match.group()
        
        return None
    
    def _parse_date(self, date_text: Optional[str]) -> Optional[datetime]:
        """Parse various date formats."""
        if not date_text:
            return None
        
        # Common date formats
        formats = [
            '%m/%d/%Y',
            '%m-%d-%Y',
            '%Y-%m-%d',
            '%B %d, %Y',
            '%b %d, %Y',
            '%d %B %Y',
            '%d %b %Y',
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(date_text.strip(), fmt)
            except ValueError:
                continue
        
        # Try to extract date from ISO format
        iso_match = re.search(r'\d{4}-\d{2}-\d{2}', date_text)
        if iso_match:
            try:
                return datetime.fromisoformat(iso_match.group())
            except ValueError:
                pass
        
        return None
    
    def normalize_event(self, raw_event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Normalize scraped event to our schema."""
        try:
            title = raw_event.get('title', '')
            description = raw_event.get('description', '')
            start_at_str = raw_event.get('start_at')
            location = raw_event.get('location', 'Baltimore, MD')
            url = raw_event.get('url')
            
            if not start_at_str:
                return None
            
            # Parse ISO string back to datetime
            try:
                start_at = datetime.fromisoformat(start_at_str)
            except (ValueError, TypeError):
                return None
            
            # Parse location
            venue_name, city, state = self._parse_location(location)
            
            # Determine category using LLM if available, fallback to heuristics
            category = self._categorize_event(title, description)
            
            # Try to refine category with LLM
            try:
                llm_category, _, _ = classify_event_category({
                    'title': title,
                    'description': description
                })
                if llm_category:
                    category = llm_category
            except Exception as e:
                logger.debug(f"LLM category classification failed: {e}")

            # Determine noise level
            noise_level = None
            try:
                noise_level, _, _ = classify_event_noise_level({
                    'title': title,
                    'description': description,
                    'category': category
                })
            except Exception as e:
                logger.debug(f"LLM noise classification failed: {e}")
            
            tags = self._extract_tags(title, description)
            if noise_level:
                tags.append(f"noise:{noise_level}")
            
            normalized = {
                'source': 'baltimore_city',
                'external_id': self._generate_external_id(raw_event),
                'title': title,
                'description': description,
                'start_at': start_at,
                'end_at': start_at + timedelta(hours=2),  # Assume 2-hour events
                'url': url,
                'venue_name': venue_name,
                'venue_address': location,
                'city': city,
                'state': state,
                'country': 'US',
                'latitude': None,  # Would need geocoding
                'longitude': None,
                'distance_mi': 0.0,  # Assume Baltimore City events are in Baltimore
                'category': category,
                'subcategory': None,
                'price_min': 0.0,  # Assume free city events
                'price_max': 0.0,
                'currency': 'USD',
                'organizer_name': 'Baltimore City',
                'organizer_url': 'https://www.baltimorecity.gov',
                'image_url': None,
                'tags': tags,
                'raw_data': raw_event,
            }
            
            # Add LLM metadata if available
            if noise_level:
                normalized.setdefault('raw_data', {}).setdefault('_llm', {})['noise_level'] = noise_level
            
            return normalized
            
        except Exception as e:
            self.log_error(f"Error normalizing scraped event: {str(e)}", raw_event)
            return None
    
    def _parse_location(self, location: str) -> tuple[str, str, str]:
        """Parse location string into venue, city, state."""
        if not location:
            return 'Baltimore', 'Baltimore', 'MD'
        
        # Simple parsing - could be improved
        if 'Baltimore' in location:
            city = 'Baltimore'
            state = 'MD'
        else:
            city = 'Baltimore'
            state = 'MD'
        
        # Extract venue name (everything before city/state)
        venue_parts = location.split(',')
        venue_name = venue_parts[0].strip() if venue_parts else location
        
        return venue_name, city, state
    
    def _categorize_event(self, title: str, description: str) -> str:
        """Categorize event using simple keyword matching."""
        text = f"{title} {description}".lower()
        
        # Simple keyword-based categorization
        if any(word in text for word in ['music', 'concert', 'band', 'jazz', 'blues']):
            return 'Music'
        elif any(word in text for word in ['art', 'museum', 'gallery', 'exhibition', 'theater']):
            return 'Arts'
        elif any(word in text for word in ['sport', 'fitness', 'run', 'walk', 'race']):
            return 'Sports'
        elif any(word in text for word in ['volunteer', 'community', 'service', 'charity']):
            return 'Volunteering'
        elif any(word in text for word in ['tech', 'computer', 'digital', 'innovation']):
            return 'Tech'
        elif any(word in text for word in ['outdoor', 'park', 'nature', 'environment']):
            return 'Outdoors'
        else:
            return 'Social'
    
    def _generate_external_id(self, raw_event: Dict[str, Any]) -> str:
        """Generate a unique external ID for the event."""
        title = raw_event.get('title', '')
        start_at = raw_event.get('start_at')
        
        if start_at and isinstance(start_at, datetime):
            return f"baltimore_{start_at.strftime('%Y%m%d')}_{hash(title) % 10000}"
        else:
            return f"baltimore_{hash(title) % 100000}"
    
    def _extract_tags(self, title: str, description: str) -> List[str]:
        """Extract tags from event title and description."""
        text = f"{title} {description}".lower()
        tags = []
        
        # Common tags
        tag_keywords = {
            'free': ['free', 'no cost', 'complimentary'],
            'family': ['family', 'kids', 'children'],
            'outdoor': ['outdoor', 'outside', 'park'],
            'indoor': ['indoor', 'inside', 'venue'],
            'educational': ['learn', 'education', 'workshop', 'class'],
            'networking': ['networking', 'meet', 'connect'],
        }
        
        for tag, keywords in tag_keywords.items():
            if any(keyword in text for keyword in keywords):
                tags.append(tag)
        
        return tags
