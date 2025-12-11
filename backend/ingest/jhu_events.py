"""
Johns Hopkins University Events ingestion job implementation.

This module fetches real events from Johns Hopkins University's official events pages.
It scrapes multiple JHU event sources and normalizes them into a unified format.

Design Notes:
- Uses Template Method pattern via BaseIngestJob for consistent ingestion flow
- Each JHU subdomain has specific parsing logic due to different HTML structures
- LLM classification is used for category and noise level determination
"""

from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta, timezone
import httpx
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin, urlparse
import uuid
import math

from backend.ingest.base import BaseIngestJob, IngestJobParams, IngestResult, logger
from backend.classify import classify_event_category, classify_event_noise_level

# =============================================================================
# CONSTANTS
# =============================================================================

# Maximum events to scrape per source to avoid overloading
MAX_EVENTS_PER_SOURCE = 20
MAX_EVENTS_PEABODY = 15
MAX_EVENTS_ENGINEERING = 15
MAX_EVENTS_PUBLIC_HEALTH = 10

# JHU Campus coordinates
COORDINATES = {
    'homewood': {'lat': 39.3299, 'lon': -76.6205},      # Homewood Campus
    'peabody': {'lat': 39.2967778, 'lon': -76.6148056}, # Peabody Institute
    'washington_dc': {'lat': 38.9072, 'lon': -77.0369}, # Hopkins Bloomberg Center
    'baltimore_center': {'lat': 39.3302, 'lon': -76.6219},
}

# Common event element CSS selectors
EVENT_SELECTORS = ['.event-item', '.event', '.listing-item', 'article', '.post', '.entry']


class JHUEventsIngestJob(BaseIngestJob):
    """Ingestion job for Johns Hopkins University real events."""
    
    def __init__(self, params: IngestJobParams):
        super().__init__(params)
        
        # JHU event sources
        self.event_urls = [
            "https://hub.jhu.edu/events/",
            "https://events.jhu.edu/",
            "https://washingtondc.jhu.edu/events/upcoming-events/",
            "https://peabody.jhu.edu/events/",
            "https://publichealth.jhu.edu/events",
            "https://engineering.jhu.edu/events/",
        ]
        
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
    
    def get_source_name(self) -> str:
        return "jhu_events"

    def fetch_data(self) -> List[Dict[str, Any]]:
        """Fetch real events from Johns Hopkins University websites."""
        logger.info("Fetching real events from Johns Hopkins University...")
        
        all_events = []
        
        for url in self.event_urls:
            try:
                logger.info(f"Scraping events from {url}")
                events = self._scrape_events_from_url(url)
                all_events.extend(events)
                
                if self.params.limit and len(all_events) >= self.params.limit:
                    break
                    
            except Exception as e:
                logger.error(f"Failed to scrape {url}: {str(e)}")
                continue
        
        # Limit results if specified
        if self.params.limit:
            all_events = all_events[:self.params.limit]
        
        logger.info(f"Found {len(all_events)} real JHU events")
        return all_events

    def _scrape_events_from_url(self, url: str) -> List[Dict[str, Any]]:
        """Scrape events from a specific URL."""
        try:
            response = httpx.get(url, headers=self.headers, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            events = []
            
            # Different selectors for different JHU sites
            if "hub.jhu.edu" in url:
                events.extend(self._parse_hub_events(soup, url))
            elif "events.jhu.edu" in url:
                events.extend(self._parse_events_jhu(soup, url))
            elif "washingtondc.jhu.edu" in url:
                events.extend(self._parse_dc_events(soup, url))
            elif "peabody.jhu.edu" in url:
                events.extend(self._parse_peabody_events(soup, url))
            elif "publichealth.jhu.edu" in url:
                events.extend(self._parse_publichealth_events(soup, url))
            elif "engineering.jhu.edu" in url:
                events.extend(self._parse_engineering_events(soup, url))
            
            return events
            
        except Exception as e:
            logger.error(f"Error scraping {url}: {str(e)}")
            return []

    def _parse_hub_events(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """Parse events from hub.jhu.edu."""
        events = []
        
        # Look for event containers
        event_selectors = [
            '.event-item', '.event', '.listing-item', 
            'article', '.post', '.entry'
        ]
        
        for selector in event_selectors:
            event_elements = soup.select(selector)
            if event_elements:
                break
        
        for element in event_elements[:MAX_EVENTS_PER_SOURCE]:
            try:
                event = self._extract_event_from_element(element, base_url)
                if event:
                    events.append(event)
            except Exception as e:
                logger.debug(f"Error parsing event element: {str(e)}")
                continue
        
        return events

    def _parse_events_jhu(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """Parse events from events.jhu.edu."""
        events = []
        
        # Look for event listings
        event_elements = soup.select('.event, .event-item, .listing, article')
        
        for element in event_elements[:MAX_EVENTS_PER_SOURCE]:
            try:
                event = self._extract_event_from_element(element, base_url)
                if event:
                    events.append(event)
            except Exception as e:
                logger.debug(f"Error parsing event element: {str(e)}")
                continue
        
        return events

    def _parse_dc_events(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """Parse events from washingtondc.jhu.edu."""
        events = []
        
        # Look for event listings
        event_elements = soup.select('.event, .event-item, .post, article')
        
        for element in event_elements[:MAX_EVENTS_PER_SOURCE]:
            try:
                event = self._extract_event_from_element(element, base_url)
                if event:
                    events.append(event)
            except Exception as e:
                logger.debug(f"Error parsing event element: {str(e)}")
                continue
        
        return events

    def _parse_date_from_element(self, element) -> Optional[datetime]:
        """Parse date from element content for non-Hub events."""
        try:
            # Get element text
            element_text = element.get_text()
            
            # Look for date patterns in the element text
            date_patterns = [
                r'(\d{1,2})/(\d{1,2})/(\d{4})',  # MM/DD/YYYY
                r'(\d{1,2})-(\d{1,2})-(\d{4})',  # MM-DD-YYYY
                r'(\w+)\s+(\d{1,2}),?\s+(\d{4})',  # Month DD, YYYY
                r'(\d{1,2})\s+(\w+)\s+(\d{4})',  # DD Month YYYY
            ]
            
            for pattern in date_patterns:
                matches = re.findall(pattern, element_text)
                if matches:
                    match = matches[0]
                    try:
                        if '/' in pattern or '-' in pattern:
                            # MM/DD/YYYY or MM-DD-YYYY
                            month, day, year = int(match[0]), int(match[1]), int(match[2])
                        else:
                            # Month DD, YYYY or DD Month YYYY
                            if match[0].isdigit():
                                # DD Month YYYY
                                day, month_name, year = int(match[0]), match[1], int(match[2])
                            else:
                                # Month DD, YYYY
                                month_name, day, year = match[0], int(match[1]), int(match[2])
                            
                            # Convert month name to number
                            month_names = {
                                'january': 1, 'february': 2, 'march': 3, 'april': 4,
                                'may': 5, 'june': 6, 'july': 7, 'august': 8,
                                'september': 9, 'october': 10, 'november': 11, 'december': 12
                            }
                            month = month_names.get(month_name.lower())
                            if not month:
                                continue
                        
                        # Create datetime (default to 7:00 PM EST)
                        est_time = datetime(year, month, day, 19, 0, 0)
                        est_time = est_time.replace(tzinfo=timezone(timedelta(hours=-5)))
                        return est_time.astimezone(timezone.utc)
                        
                    except (ValueError, KeyError):
                        continue
            
            return None
            
        except Exception as e:
            logger.debug(f"Error parsing date from element: {str(e)}")
            return None

    def _extract_event_from_element(self, element, base_url: str) -> Optional[Dict[str, Any]]:
        """Extract event data from a BeautifulSoup element."""
        try:
            logger.debug(f"Starting extraction for element: {element.get_text(strip=True)[:50]}...")
            
            # Extract title - try multiple approaches
            title = None
            
            # First try standard selectors
            title_selectors = ['h1', 'h2', 'h3', '.title', '.event-title', '.post-title']
            title = self._extract_text_by_selectors(element, title_selectors)
            logger.debug(f"Title from selectors: '{title}'")
            
            # If no title found, try to extract from text content (for Peabody events)
            if not title or len(title.strip()) < 3:
                full_text = element.get_text(strip=True)
                logger.debug(f"Trying text pattern extraction from: {full_text[:100]}...")
                # Look for pattern: Date + Time + Title (e.g., "Oct2712:30 pmVocal Studies Department Recital")
                import re
                text_patterns = [
                    r'(\w{3}\d{1,2})(\d{1,2}:\d{2}\s*[ap]m)(.+)',  # 3-letter month + 1-2 digits + Time + Title
                    r'(\w{3}\d{1,2})(\d{1,2}\s*[ap]m)(.+)',  # 3-letter month + 1-2 digits + Time + Title (no minutes)
                ]
                
                for pattern in text_patterns:
                    match = re.match(pattern, full_text)
                    if match:
                        title = match.group(3).strip()
                        logger.debug(f"Title from pattern: '{title}'")
                        break
            
            if not title or len(title.strip()) < 3:
                logger.debug("Title extraction failed - returning None")
                return None
            
            logger.debug(f"Title extraction successful: '{title}'")
            
            # Extract description
            desc_selectors = ['.description', '.excerpt', '.summary', '.content', 'p']
            description = self._extract_text_by_selectors(element, desc_selectors)
            
            # Extract URL first (needed for date parsing)
            link_element = element.find('a', href=True)
            event_url = None
            if link_element:
                href = link_element['href']
                if href.startswith('http'):
                    event_url = href
                elif href.startswith('/'):
                    parsed_base = urlparse(base_url)
                    event_url = f"{parsed_base.scheme}://{parsed_base.netloc}{href}"
                else:
                    event_url = urljoin(base_url, href)
            
            # Extract date/time - prioritize URL date parsing
            event_date = None
            start_hour, start_minute = 19, 0  # Default 7:00 PM EST for Peabody events
            
            # For Peabody events, try to extract date/time from text content
            if 'peabody.jhu.edu' in base_url:
                full_text = element.get_text(strip=True)
                import re
                # Look for pattern: Date + Time + Title (e.g., "Oct2712:30 pmVocal Studies Department Recital")
                text_patterns = [
                    r'(\w{3}\d{1,2})(\d{1,2}:\d{2}\s*[ap]m)(.+)',  # 3-letter month + 1-2 digits + Time + Title
                    r'(\w{3}\d{1,2})(\d{1,2}\s*[ap]m)(.+)',  # 3-letter month + 1-2 digits + Time + Title (no minutes)
                ]
                
                for pattern in text_patterns:
                    match = re.match(pattern, full_text)
                    if match:
                        date_part = match.group(1)  # e.g., "Oct27"
                        time_part = match.group(2)  # e.g., "12:30 pm"
                        
                        # Parse the date part (e.g., "Oct27" -> October 27)
                        month_match = re.match(r'(\w{3})(\d{1,2})', date_part)
                        if month_match:
                            month_name = month_match.group(1)
                            day = int(month_match.group(2))
                            
                            # Convert month name to number
                            month_names = {
                                'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
                                'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12
                            }
                            month = month_names.get(month_name.lower())
                            if month:
                                # Use current year, but if date is in the past, use next year
                                from datetime import datetime
                                current_year = datetime.now().year
                                event_date = datetime(current_year, month, day)
                                
                                # If the date is in the past, use next year
                                if event_date < datetime.now():
                                    event_date = datetime(current_year + 1, month, day)
                                
                        
                        # Parse the time part (e.g., "12:30 pm")
                        time_match = re.match(r'(\d{1,2})(?::(\d{2}))?\s*([ap]m)', time_part, re.IGNORECASE)
                        if time_match:
                            hour = int(time_match.group(1))
                            minute = int(time_match.group(2)) if time_match.group(2) else 0
                            ampm = time_match.group(3).lower()
                            
                            # Convert to 24-hour format
                            if ampm == 'pm' and hour != 12:
                                hour += 12
                            elif ampm == 'am' and hour == 12:
                                hour = 0
                            
                            start_hour, start_minute = hour, minute
                        
                        break
                
                # For Peabody events, use the parsed date and time directly
                if event_date:
                    # Create EST datetime with parsed time, then convert to UTC
                    # EST is UTC-5, so we need timezone(timedelta(hours=-5))
                    est_time = event_date.replace(hour=start_hour, minute=start_minute, tzinfo=timezone(timedelta(hours=-5)))
                    event_date = est_time.astimezone(timezone.utc)
            
            if event_url and "hub.jhu.edu" in event_url:
                # Try to extract date from URL first (most reliable for Hub events)
                event_date = self._parse_date_from_url(event_url)
                
                # Try to fetch the full event page for detailed time/location info
                try:
                    response = httpx.get(event_url, headers=self.headers, timeout=10)
                    if response.status_code == 200:
                        page_soup = BeautifulSoup(response.content, 'html.parser')
                        
                        # Extract detailed start time information
                        time_info = self._parse_start_time_from_page(page_soup)
                        if time_info:
                            start_hour, start_minute = time_info
                            # Update event_date with correct EST time, then convert to UTC
                            if event_date:
                                # Create EST datetime
                                est_time = event_date.replace(hour=start_hour, minute=start_minute, tzinfo=timezone(timedelta(hours=-5)))
                                # Convert to UTC for storage
                                event_date = est_time.astimezone(timezone.utc)
                        
                        # Extract detailed location information
                        venue_name, city, state, address = self._parse_location_from_page(page_soup)
                        location = f"{venue_name}"
                        if address:
                            location += f", {address}"
                        location += f", {city}, {state}"
                        
                except Exception as e:
                    logger.debug(f"Error fetching detailed event page {event_url}: {str(e)}")
            else:
                # For non-Hub events (like Peabody), parse date from element content
                # Skip this for Peabody events since we already parsed the date correctly
                if 'peabody.jhu.edu' not in base_url:
                    event_date = self._parse_date_from_element(element)
                    if event_date:
                        # Set a reasonable default time for non-Peabody events (7:00 PM EST)
                        est_time = event_date.replace(hour=19, minute=0, tzinfo=timezone(timedelta(hours=-5)))
                        event_date = est_time.astimezone(timezone.utc)
            
            if not event_date:
                logger.debug("No event_date found, using fallback date parsing")
                # Fallback to parsing date text from page
                date_selectors = ['.date', '.time', '.when', '.event-date', 'time']
                date_text = self._extract_text_by_selectors(element, date_selectors)
                event_date = self._parse_date_text(date_text) if date_text else None
            
            if not event_date:
                logger.debug(f"Still no event_date, using default: {start_hour}:{start_minute:02d}")
                # Default to near future if no date found (EST time converted to UTC)
                est_time = datetime.now().replace(hour=start_hour, minute=start_minute, second=0, microsecond=0) + timedelta(days=7)
                est_time = est_time.replace(tzinfo=timezone(timedelta(hours=-5)))
                event_date = est_time.astimezone(timezone.utc)
            
            # Extract location (fallback if not set from detailed page)
            location = None
            if not location or location == "Johns Hopkins University":
                location_selectors = ['.location', '.venue', '.where', '.address']
                location = self._extract_text_by_selectors(element, location_selectors)
                if not location:
                    location = "Johns Hopkins University, Baltimore, MD"
            
            # Generate unique ID
            event_id = str(uuid.uuid4())
            
            return {
                'id': event_id,
                'title': title.strip(),
                'description': description.strip() if description else '',
                'start_time': event_date.isoformat(),
                'end_time': (event_date + timedelta(hours=2)).isoformat(),  # Default 2-hour duration
                'location': location.strip() if location else 'Johns Hopkins University, Baltimore, MD',
                'url': event_url,
                'source_url': base_url,
                'raw_html': str(element)[:500]  # Store snippet for debugging
            }
            
        except Exception as e:
            logger.error(f"Error extracting event: {str(e)}")
            logger.error(f"Element text: {element.get_text(strip=True)[:100]}...")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return None

    def _extract_text_by_selectors(self, element, selectors: List[str]) -> Optional[str]:
        """Extract text using multiple CSS selectors."""
        for selector in selectors:
            found = element.select_one(selector)
            if found:
                text = found.get_text(strip=True)
                if text and len(text) > 2:
                    return text
        return None

    def _parse_date_from_url(self, url: str) -> Optional[datetime]:
        """Extract date from JHU event URL pattern: /events/YYYY/MM/DD/"""
        try:
            # Extract date from URL pattern: /events/YYYY/MM/DD/
            date_match = re.search(r'/events/(\d{4})/(\d{2})/(\d{2})/', url)
            if date_match:
                year, month, day = date_match.groups()
                # Default to 5:00 PM EST - convert to UTC for storage
                est_time = datetime(int(year), int(month), int(day), 17, 0, 0)  # 5:00 PM EST
                # Convert EST to UTC (EST is UTC-5)
                utc_time = est_time.replace(tzinfo=timezone(timedelta(hours=-5))).astimezone(timezone.utc)
                return utc_time
            return None
        except Exception as e:
            logger.debug(f"Error parsing date from URL '{url}': {str(e)}")
            return None

    def _parse_start_time_from_page(self, soup: BeautifulSoup) -> Optional[tuple]:
        """Extract start time from JHU event page."""
        try:
            page_text = soup.get_text()
            
            # Look for time patterns like "5 - 8:30pm EST" or "6:00 PM"
            # Order matters - more specific patterns first
            time_patterns = [
                r'(\d+):(\d+)\s*-\s*(\d+):(\d+)\s*(am|pm|AM|PM)',  # "7:00 - 8:00pm" -> extract 7:00pm
                r'(\d+)\s*-\s*(\d+):(\d+)\s*(am|pm|AM|PM)',  # "7 - 8:30pm" -> extract 7:00pm
                r'(\d+)\s*-\s*(\d+)\s*(am|pm|AM|PM)',  # "7 - 8pm" -> extract 7:00pm
                r'(\d+):(\d+)\s*(am|pm|AM|PM)',  # "6:00 PM"
                r'(\d+)\s*(am|pm|AM|PM)'  # "6 PM"
            ]
            
            for pattern in time_patterns:
                matches = re.findall(pattern, page_text, re.IGNORECASE)
                if matches:
                    match = matches[0]  # Take first match
                    logger.debug(f"Time pattern match: {match}")
                    
                    # Parse start time (always the first time mentioned)
                    start_hour = int(match[0])
                    
                    # Handle different pattern types
                    if pattern == r'(\d+):(\d+)\s*-\s*(\d+):(\d+)\s*(am|pm|AM|PM)':
                        # Pattern like "7:00 - 8:00pm" -> start time is 7:00pm
                        start_minute = int(match[1]) if match[1].isdigit() else 0
                    elif pattern == r'(\d+)\s*-\s*(\d+):(\d+)\s*(am|pm|AM|PM)':
                        # Pattern like "7 - 8:30pm" -> start time is 7:00pm
                        start_minute = 0
                    elif pattern == r'(\d+)\s*-\s*(\d+)\s*(am|pm|AM|PM)':
                        # Pattern like "7 - 8pm" -> start time is 7:00pm
                        start_minute = 0
                    elif pattern == r'(\d+):(\d+)\s*(am|pm|AM|PM)':
                        # Pattern like "6:00 PM"
                        start_minute = int(match[1]) if len(match) > 1 and match[1].isdigit() else 0
                    else:
                        # Pattern like "6 PM"
                        start_minute = 0
                    
                    start_ampm = match[-1].lower()  # Last element is always am/pm
                    
                    # Convert to 24-hour format (EST time)
                    if start_ampm == 'pm' and start_hour != 12:
                        start_hour += 12
                    elif start_ampm == 'am' and start_hour == 12:
                        start_hour = 0
                    
                    logger.debug(f"Parsed EST start time: {start_hour}:{start_minute:02d}")
                    return (start_hour, start_minute)
            
            return None
        except Exception as e:
            logger.debug(f"Error parsing start time from page: {str(e)}")
            return None

    def _parse_location_from_page(self, soup: BeautifulSoup) -> tuple:
        """Extract detailed location information from JHU event page."""
        try:
            page_text = soup.get_text()
            
            # Look for specific location patterns
            venue_name = "Johns Hopkins University"
            city = "Baltimore"
            state = "MD"
            address = None
            
            # Look for building/center names
            building_patterns = [
                r'(Hopkins Bloomberg Center)',
                r'(Peabody Institute)',
                r'(Homewood Campus)',
                r'(East Baltimore Campus)',
                r'(Carey Business School)',
                r'(School of Medicine)',
                r'(Bloomberg School of Public Health)'
            ]
            
            for pattern in building_patterns:
                match = re.search(pattern, page_text, re.IGNORECASE)
                if match:
                    venue_name = match.group(1)
                    break
            
            # Look for floor/level information
            floor_match = re.search(r'(\d+(?:st|nd|rd|th)?\s+Floor[^,]*)', page_text, re.IGNORECASE)
            if floor_match:
                floor_info = floor_match.group(1)
                venue_name = f"{venue_name}, {floor_info}"
            
            # Look for address patterns
            address_patterns = [
                r'(\d+\s+[A-Za-z\s]+(?:Ave|Street|St|Avenue|Blvd|Boulevard)\.?\s*NW?)',
                r'(\d+\s+[A-Za-z\s]+(?:Ave|Street|St|Avenue|Blvd|Boulevard)\.?)'
            ]
            
            for pattern in address_patterns:
                match = re.search(pattern, page_text)
                if match:
                    address = match.group(1).strip()
                    break
            
            # Look for city/state
            city_state_patterns = [
                r'(Washington,?\s*D\.?C\.?)',
                r'(Baltimore,?\s*MD)',
                r'(Baltimore,?\s*Maryland)'
            ]
            
            for pattern in city_state_patterns:
                match = re.search(pattern, page_text, re.IGNORECASE)
                if match:
                    location = match.group(1)
                    if 'washington' in location.lower():
                        city = "Washington"
                        state = "DC"
                    elif 'baltimore' in location.lower():
                        city = "Baltimore"
                        state = "MD"
                    break
            
            return venue_name, city, state, address
            
        except Exception as e:
            logger.debug(f"Error parsing location from page: {str(e)}")
            return "Johns Hopkins University", "Baltimore", "MD", None

    def _parse_date_text(self, date_text: str) -> Optional[datetime]:
        """Parse date text into datetime object."""
        if not date_text:
            return None
        
        try:
            # Common date formats
            formats = [
                "%B %d, %Y",  # October 27, 2025
                "%B %d, %Y, %I:%M %p",  # October 27, 2025, 6:30 PM
                "%m/%d/%Y",  # 10/27/2025
                "%Y-%m-%d",  # 2025-10-27
                "%d %B %Y",  # 27 October 2025
            ]
            
            # Clean the date text
            date_text = re.sub(r'[^\w\s:,/\-]', '', date_text)
            
            for fmt in formats:
                try:
                    return datetime.strptime(date_text.strip(), fmt).replace(tzinfo=timezone.utc)
                except ValueError:
                    continue
            
            # Try to extract date with regex
            date_match = re.search(r'(\w+ \d{1,2}, \d{4})', date_text)
            if date_match:
                try:
                    return datetime.strptime(date_match.group(1), "%B %d, %Y").replace(tzinfo=timezone.utc)
                except ValueError:
                    pass
            
            # If all else fails, return a future date (clean time)
            return datetime.now(timezone.utc).replace(hour=19, minute=0, second=0, microsecond=0) + timedelta(days=14)
            
        except Exception as e:
            logger.debug(f"Error parsing date '{date_text}': {str(e)}")
            return None

    def normalize_event(self, raw_event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Normalize JHU event to our schema."""
        try:
            # Parse dates
            start_at = datetime.fromisoformat(raw_event['start_time'])
            end_at = datetime.fromisoformat(raw_event['end_time'])
            
            # Parse location - use the detailed parsing from the webpage
            location = raw_event.get('location', 'Johns Hopkins University, Baltimore, MD')
            
            # Try to extract city and state from the location string
            city = "Baltimore"
            state = "MD"
            
            # Check if location contains Washington DC indicators
            if 'washington' in location.lower() or 'dc' in location.lower() or '555 pennsylvania' in location.lower():
                city = "Washington"
                state = "DC"
            
            venue_name = "Johns Hopkins University"
            if 'hopkins bloomberg center' in location.lower():
                venue_name = "Hopkins Bloomberg Center"
            elif 'peabody' in location.lower() or 'peabody' in raw_event.get('source_url', '').lower() or 'peabody' in raw_event.get('title', '').lower():
                venue_name = "Peabody Institute"
            
            # Set coordinates based on actual location using predefined campus coordinates
            is_peabody = any('peabody' in s.lower() for s in [location, raw_event.get('source_url', ''), raw_event.get('title', '')])
            
            if city.lower() == 'washington' and state.upper() == 'DC':
                coords = COORDINATES['washington_dc']
            elif is_peabody:
                coords = COORDINATES['peabody']
            else:
                coords = COORDINATES['homewood']
            
            latitude = coords['lat']
            longitude = coords['lon']
            
            # Distance from Baltimore center
            baltimore = COORDINATES['baltimore_center']
            lat_diff = abs(latitude - baltimore['lat'])
            lon_diff = abs(longitude - baltimore['lon'])
            distance = math.sqrt(lat_diff**2 + lon_diff**2) * 69  # Rough miles
            
            # Use LLM to classify the event category
            category, category_confidence, category_model = classify_event_category({
                'title': raw_event['title'],
                'description': raw_event['description']
            })
            
            # Use LLM to classify the noise level
            noise_level, noise_confidence, noise_model = classify_event_noise_level({
                'title': raw_event['title'],
                'description': raw_event['description'],
                'category': category
            })
            
            normalized = {
                'source': self.get_source_name(),
                'external_id': raw_event['id'],
                'title': raw_event['title'],
                'description': raw_event['description'],
                'start_at': start_at,
                'end_at': end_at,
                'url': raw_event.get('url'),
                'venue_name': venue_name,
                'venue_address': location,
                'city': city,
                'state': state,
                'country': 'US',
                'latitude': latitude,
                'longitude': longitude,
                'distance_mi': round(distance, 2),
                'category': category,  # Now using LLM classification!
                'subcategory': 'University Event',
                'price_min': 0.0,  # Most JHU events are free
                'price_max': 0.0,
                'currency': 'USD',
                'organizer_name': 'Johns Hopkins University',
                'organizer_url': 'https://www.jhu.edu',
                'image_url': None,
                'tags': ['university', 'academic', 'johns-hopkins', 'baltimore'],
                'raw_data': raw_event
            }
            
            return normalized
            
        except Exception as e:
            self.log_error(f"Error normalizing JHU event: {str(e)}", raw_event)
            return None

    def _parse_location(self, location: str) -> tuple[str, str, str]:
        """Parse location string into venue, city, state."""
        if not location:
            return "Johns Hopkins University", "Baltimore", "MD"
        
        # Simple parsing - can be enhanced
        parts = [p.strip() for p in location.split(',')]
        
        if len(parts) >= 3:
            return parts[0], parts[1], parts[2]
        elif len(parts) == 2:
            return parts[0], parts[1], "MD"
        else:
            return location, "Baltimore", "MD"

    def _parse_peabody_events(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """Parse events from peabody.jhu.edu."""
        events = []
        
        # Peabody events are in article elements
        event_elements = soup.select('article')
        
        for element in event_elements[:MAX_EVENTS_PEABODY]:
            try:
                event = self._extract_event_from_element(element, base_url)
                if event:
                    events.append(event)
            except Exception as e:
                logger.debug(f"Error parsing Peabody event: {str(e)}")
                continue
        
        return events

    def _parse_publichealth_events(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """Parse events from publichealth.jhu.edu."""
        events = []
        
        # Look for event containers
        event_selectors = [
            '.event-item', '.event', '.listing-item', 
            'article', '.post', '.entry', '.event-card'
        ]
        
        event_elements = []
        for selector in event_selectors:
            elements = soup.select(selector)
            if elements:
                event_elements = elements
                break
        
        for element in event_elements[:MAX_EVENTS_PUBLIC_HEALTH]:
            try:
                event = self._extract_event_from_element(element, base_url)
                if event:
                    events.append(event)
            except Exception as e:
                logger.debug(f"Error parsing Public Health event: {str(e)}")
                continue
        
        return events

    def _parse_engineering_events(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """Parse events from engineering.jhu.edu."""
        events = []
        
        # Look for event containers
        event_selectors = [
            '.event-item', '.event', '.listing-item', 
            'article', '.post', '.entry', '.event-card'
        ]
        
        event_elements = []
        for selector in event_selectors:
            elements = soup.select(selector)
            if elements:
                event_elements = elements
                break
        
        for element in event_elements[:MAX_EVENTS_ENGINEERING]:
            try:
                event = self._extract_event_from_element(element, base_url)
                if event:
                    events.append(event)
            except Exception as e:
                logger.debug(f"Error parsing Engineering event: {str(e)}")
                continue
        
        return events
