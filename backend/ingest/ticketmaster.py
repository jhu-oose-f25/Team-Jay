"""
Ticketmaster ingestion job implementation.

This module handles fetching events from the Ticketmaster API
and normalizing them to our unified schema.

Design Notes:
- Uses the Ticketmaster Discovery API v2
- Implements Template Method pattern via BaseIngestJob
- LLM classification is applied for category/noise refinement
"""
import math
import os
import logging
import requests
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from .base import BaseIngestJob, IngestJobParams
from backend.classify import classify_event_category, classify_event_noise_level

logger = logging.getLogger(__name__)

# Baltimore (JHU) coordinates for distance calculation
BALTIMORE_LAT = 39.3302
BALTIMORE_LON = -76.6219


class TicketmasterIngestJob(BaseIngestJob):
    """Ingestion job for Ticketmaster events."""
    
    def __init__(self, params: IngestJobParams):
        super().__init__(params)
        self.api_key = os.getenv('TICKETMASTER_API_KEY')
        self.base_url = 'https://app.ticketmaster.com/discovery/v2'
        
        if not self.api_key:
            raise ValueError("TICKETMASTER_API_KEY environment variable is required")
    
    def get_source_name(self) -> str:
        return 'ticketmaster'
    
    def fetch_data(self) -> List[Dict[str, Any]]:
        """Fetch events from Ticketmaster API."""
        events = []
        
        # Baltimore area parameters
        params = {
            'apikey': self.api_key,
            'city': 'Baltimore',
            'stateCode': 'MD',
            'size': min(self.params.limit or 50, 50),  # Ticketmaster max is 200
            'sort': 'date,asc',
            'classificationName': 'music,arts,theatre,sports',  # Focus on relevant categories
        }
        
        # Add date filter if specified
        if self.params.since:
            params['startDateTime'] = self.params.since.isoformat() + 'Z'
        
        try:
            response = requests.get(f"{self.base_url}/events.json", params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            events = data.get('_embedded', {}).get('events', [])
            
            logger.info(f"Fetched {len(events)} events from Ticketmaster")
            
        except requests.exceptions.RequestException as e:
            self.log_error(f"API request failed: {str(e)}")
        except Exception as e:
            self.log_error(f"Unexpected error fetching data: {str(e)}")
        
        return events
    
    def normalize_event(self, raw_event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Normalize Ticketmaster event to our schema."""
        try:
            # Extract basic info
            title = raw_event.get('name', '')
            description = raw_event.get('info', '')
            url = raw_event.get('url', '')
            
            # Extract dates
            dates = raw_event.get('dates', {})
            start_date = dates.get('start', {})
            start_at = self._parse_datetime(start_date.get('dateTime'))
            
            if not start_at:
                return None
            
            # Extract venue info
            venues = raw_event.get('_embedded', {}).get('venues', [])
            venue = venues[0] if venues else {}
            
            venue_name = venue.get('name', '')
            city = venue.get('city', {}).get('name', 'Baltimore')
            state = venue.get('state', {}).get('stateCode', 'MD')
            
            # Extract location
            location = venue.get('location', {})
            latitude = self._safe_float(location.get('latitude'))
            longitude = self._safe_float(location.get('longitude'))
            
            # Extract categories
            classifications = raw_event.get('classifications', [])
            category = self._extract_category(classifications)
            subcategory = self._extract_subcategory(classifications)
            
            # Extract pricing
            price_ranges = raw_event.get('priceRanges', [])
            price_min, price_max = self._extract_pricing(price_ranges)
            
            # Extract images
            images = raw_event.get('images', [])
            image_url = self._get_best_image(images)
            
            # Calculate distance (simplified - would need actual calculation)
            distance_mi = self._calculate_distance(latitude, longitude)

            tags = self._extract_tags(raw_event)

            # Run LLM/heuristic classifiers for category refinement
            try:
                classified_category, _, _ = classify_event_category({
                    'title': title,
                    'description': description,
                })
                if classified_category:
                    category = classified_category
                    tags.append(classified_category.lower())
                    raw_event.setdefault('_llm', {})['category'] = classified_category
            except Exception as e:
                logger.debug(f"Ticketmaster category classification failed: {e}")

            noise_level = None
            try:
                noise_level, _, _ = classify_event_noise_level({
                    'title': title,
                    'description': description,
                    'category': category,
                })
                if noise_level:
                    tags.append(f"noise:{noise_level}")
                    raw_event.setdefault('_llm', {})['noise_level'] = noise_level
            except Exception as e:
                logger.debug(f"Ticketmaster noise classification failed: {e}")
            
            normalized = {
                'source': 'ticketmaster',
                'external_id': raw_event.get('id'),
                'title': title,
                'description': description,
                'start_at': start_at,
                'end_at': self._calculate_end_time(start_at, raw_event),
                'url': url,
                'venue_name': venue_name,
                'venue_address': self._build_address(venue),
                'city': city,
                'state': state,
                'country': 'US',
                'latitude': latitude,
                'longitude': longitude,
                'distance_mi': distance_mi,
                'category': category,
                'subcategory': subcategory,
                'price_min': price_min,
                'price_max': price_max,
                'currency': 'USD',
                'organizer_name': 'Ticketmaster',
                'organizer_url': 'https://www.ticketmaster.com',
                'image_url': image_url,
                'tags': list(set(tags)),
                'raw_data': raw_event,
            }
            
            return normalized
            
        except Exception as e:
            self.log_error(f"Error normalizing event: {str(e)}", raw_event)
            return None
    
    def _parse_datetime(self, date_str: Optional[str]) -> Optional[datetime]:
        """Parse Ticketmaster datetime string."""
        if not date_str:
            return None
        
        try:
            # Ticketmaster uses ISO format
            return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        except ValueError:
            return None
    
    def _extract_category(self, classifications: List[Dict[str, Any]]) -> str:
        """Extract primary category from classifications."""
        if not classifications:
            return 'Other'
        
        primary = classifications[0]
        segment = primary.get('segment', {}).get('name', '').lower()
        genre = primary.get('genre', {}).get('name', '').lower()
        
        # Map to our categories
        if 'music' in segment:
            return 'Music'
        elif 'arts' in segment or 'theatre' in segment:
            return 'Arts'
        elif 'sports' in segment:
            return 'Sports'
        elif 'film' in segment:
            return 'Arts'
        else:
            return 'Other'
    
    def _extract_subcategory(self, classifications: List[Dict[str, Any]]) -> Optional[str]:
        """Extract subcategory from classifications."""
        if not classifications:
            return None
        
        primary = classifications[0]
        return primary.get('subGenre', {}).get('name')
    
    def _extract_pricing(self, price_ranges: List[Dict[str, Any]]) -> tuple[Optional[float], Optional[float]]:
        """Extract min and max pricing."""
        if not price_ranges:
            return None, None
        
        prices = []
        for price_range in price_ranges:
            min_price = price_range.get('min')
            max_price = price_range.get('max')
            if min_price is not None:
                prices.append(min_price)
            if max_price is not None:
                prices.append(max_price)
        
        if not prices:
            return None, None
        
        return min(prices), max(prices)
    
    def _get_best_image(self, images: List[Dict[str, Any]]) -> Optional[str]:
        """Get the best image URL from available images."""
        if not images:
            return None
        
        # Prefer larger images
        sorted_images = sorted(images, key=lambda x: x.get('width', 0), reverse=True)
        return sorted_images[0].get('url')
    
    def _calculate_distance(self, latitude: Optional[float], longitude: Optional[float]) -> Optional[float]:
        """
        Calculate approximate distance from Baltimore in miles.
        
        Uses a simplified Euclidean distance calculation. For more accuracy
        at larger distances, consider using the Haversine formula.
        
        Args:
            latitude: Event latitude
            longitude: Event longitude
            
        Returns:
            Distance in miles, or None if coordinates not provided
        """
        if not latitude or not longitude:
            return None
        
        lat_diff = abs(latitude - BALTIMORE_LAT)
        lon_diff = abs(longitude - BALTIMORE_LON)
        # Approximate miles per degree at Baltimore's latitude (~69 miles/degree)
        distance = math.sqrt(lat_diff**2 + lon_diff**2) * 69
        
        return round(distance, 2)
    
    def _safe_float(self, value: Any) -> Optional[float]:
        """Safely convert value to float."""
        if value is None:
            return None
        try:
            return float(value)
        except (ValueError, TypeError):
            return None
    
    def _calculate_end_time(self, start_at: datetime, raw_event: Dict[str, Any]) -> Optional[datetime]:
        """Calculate end time based on event type."""
        # Most events are 2-3 hours, but this is a simplification
        return start_at + timedelta(hours=2)
    
    def _build_address(self, venue: Dict[str, Any]) -> Optional[str]:
        """Build full address string."""
        address_lines = []
        
        if venue.get('address', {}).get('line1'):
            address_lines.append(venue['address']['line1'])
        
        city = venue.get('city', {}).get('name', '')
        state = venue.get('state', {}).get('stateCode', '')
        
        if city and state:
            address_lines.append(f"{city}, {state}")
        
        return ', '.join(address_lines) if address_lines else None
    
    def _extract_tags(self, raw_event: Dict[str, Any]) -> List[str]:
        """Extract relevant tags from event."""
        tags = []
        
        # Add category-based tags
        classifications = raw_event.get('classifications', [])
        for classification in classifications:
            segment = classification.get('segment', {}).get('name', '').lower()
            genre = classification.get('genre', {}).get('name', '').lower()
            
            if segment:
                tags.append(segment)
            if genre and genre != segment:
                tags.append(genre)
        
        # Add venue-based tags
        venues = raw_event.get('_embedded', {}).get('venues', [])
        for venue in venues:
            venue_type = venue.get('type', '').lower()
            if venue_type:
                tags.append(venue_type)
        
        return list(set(tags))  # Remove duplicates
