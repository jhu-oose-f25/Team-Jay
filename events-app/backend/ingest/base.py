"""
Base ingestion job interface and common utilities.

This module provides the foundation for all ingestion jobs, ensuring
consistent behavior across different data sources.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from datetime import datetime
import logging
import json
from dataclasses import dataclass

# Configure logging for ingestion jobs
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class IngestJobParams:
    """Parameters for ingestion jobs."""
    limit: Optional[int] = None
    since: Optional[datetime] = None
    dry_run: bool = False
    source_config: Optional[Dict[str, Any]] = None


@dataclass
class IngestResult:
    """Result of an ingestion job."""
    job_id: str
    source: str
    start_time: datetime
    end_time: datetime
    rows_inserted: int
    rows_updated: int
    rows_failed: int
    errors: List[str]
    dry_run: bool = False


class BaseIngestJob(ABC):
    """
    Abstract base class for all ingestion jobs.
    
    Each ingestion job should inherit from this class and implement
    the required methods to fetch and normalize data from a specific source.
    """
    
    def __init__(self, params: IngestJobParams):
        self.params = params
        self.job_id = f"{self.get_source_name()}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.start_time = datetime.now()
        self.errors: List[str] = []
        self.rows_inserted = 0
        self.rows_updated = 0
        self.rows_failed = 0
        
    @abstractmethod
    def get_source_name(self) -> str:
        """Return the name of the data source (e.g., 'ticketmaster', 'eventbrite')."""
        pass
    
    @abstractmethod
    def fetch_data(self) -> List[Dict[str, Any]]:
        """
        Fetch raw data from the source.
        
        Returns:
            List of raw event dictionaries from the source
        """
        pass
    
    @abstractmethod
    def normalize_event(self, raw_event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Normalize a raw event to our unified schema.
        
        Args:
            raw_event: Raw event data from the source
            
        Returns:
            Normalized event dictionary or None if event should be skipped
        """
        pass
    
    def validate_event(self, event: Dict[str, Any]) -> bool:
        """
        Validate that an event has required fields.
        
        Args:
            event: Normalized event dictionary
            
        Returns:
            True if event is valid, False otherwise
        """
        required_fields = ['title', 'start_at', 'venue_name', 'city']
        return all(field in event and event[field] for field in required_fields)
    
    def log_error(self, message: str, event_data: Optional[Dict[str, Any]] = None):
        """Log an error with optional event context."""
        error_msg = f"[{self.get_source_name()}] {message}"
        if event_data:
            error_msg += f" | Event: {event_data.get('title', 'Unknown')}"
        
        logger.error(error_msg)
        self.errors.append(error_msg)
    
    def run(self) -> IngestResult:
        """
        Execute the ingestion job.
        
        Returns:
            IngestResult with job statistics
        """
        logger.info(f"Starting ingestion job {self.job_id} for source {self.get_source_name()}")
        
        # Log job start
        self._log_job_start()
        
        try:
            # Fetch raw data
            raw_events = self.fetch_data()
            logger.info(f"Fetched {len(raw_events)} raw events from {self.get_source_name()}")
            
            if self.params.dry_run:
                logger.info("DRY RUN MODE - No data will be inserted")
                return IngestResult(
                    job_id=self.job_id,
                    source=self.get_source_name(),
                    start_time=self.start_time,
                    end_time=datetime.now(),
                    rows_inserted=0,
                    rows_updated=0,
                    rows_failed=0,
                    errors=self.errors,
                    dry_run=True
                )
            
            # Process and insert events
            for raw_event in raw_events:
                try:
                    normalized_event = self.normalize_event(raw_event)
                    if normalized_event and self.validate_event(normalized_event):
                        # Insert into staging table
                        success = self.insert_event(normalized_event)
                        if success:
                            self.rows_inserted += 1
                        else:
                            self.rows_failed += 1
                    else:
                        self.log_error("Event failed validation", raw_event)
                        self.rows_failed += 1
                        
                except Exception as e:
                    self.log_error(f"Error processing event: {str(e)}", raw_event)
                    self.rows_failed += 1
            
            logger.info(f"Job {self.job_id} completed: {self.rows_inserted} inserted, {self.rows_failed} failed")
            
        except Exception as e:
            self.log_error(f"Fatal error in job: {str(e)}")
            logger.error(f"Job {self.job_id} failed: {str(e)}")
        
        result = IngestResult(
            job_id=self.job_id,
            source=self.get_source_name(),
            start_time=self.start_time,
            end_time=datetime.now(),
            rows_inserted=self.rows_inserted,
            rows_updated=self.rows_updated,
            rows_failed=self.rows_failed,
            errors=self.errors
        )
        
        # Log job completion
        self._log_job_completion(result)
        
        return result
    
    def insert_event(self, event: Dict[str, Any]) -> bool:
        """
        Insert a normalized event into the staging table.
        
        Args:
            event: Normalized event dictionary
            
        Returns:
            True if insertion was successful, False otherwise
        """
        try:
            from backend.db import run_sql
            from sqlalchemy import text
            
            # Insert into staging_events table
            insert_query = text("""
                INSERT INTO staging_events (
                    source, external_id, title, description, start_at, end_at, url,
                    venue_name, venue_address, city, state, country, latitude, longitude,
                    distance_mi, category, subcategory, price_min, price_max, currency,
                    organizer_name, organizer_url, image_url, tags, raw_data
                ) VALUES (
                    :source, :external_id, :title, :description, :start_at, :end_at, :url,
                    :venue_name, :venue_address, :city, :state, :country, :latitude, :longitude,
                    :distance_mi, :category, :subcategory, :price_min, :price_max, :currency,
                    :organizer_name, :organizer_url, :image_url, :tags, :raw_data
                )
            """)
            
            # Convert fields for database storage
            db_event = event.copy()
            # Ensure tags is a list for PostgreSQL array
            if 'tags' not in db_event or not isinstance(db_event['tags'], list):
                db_event['tags'] = []
            # Convert raw_data to JSON string for JSONB
            if 'raw_data' in db_event and isinstance(db_event['raw_data'], dict):
                db_event['raw_data'] = json.dumps(db_event['raw_data'])
            elif 'raw_data' not in db_event:
                db_event['raw_data'] = json.dumps({})
            
            run_sql(insert_query, db_event)
            logger.info(f"Inserted event: {event['title']}")
            return True
            
        except Exception as e:
            self.log_error(f"Failed to insert event: {str(e)}", event)
            return False
    
    def _log_job_start(self):
        """Log job start to database."""
        try:
            from backend.db import run_sql
            from sqlalchemy import text
            
            insert_query = text("""
                INSERT INTO ingest_jobs (
                    job_id, source, start_time, status, params
                ) VALUES (
                    :job_id, :source, :start_time, 'running', :params
                )
            """)
            
            params_dict = {
                'limit': self.params.limit,
                'since': self.params.since.isoformat() if self.params.since else None,
                'dry_run': self.params.dry_run,
            }
            
            run_sql(insert_query, {
                'job_id': self.job_id,
                'source': self.get_source_name(),
                'start_time': self.start_time,
                'params': json.dumps(params_dict)
            })
            
        except Exception as e:
            logger.error(f"Failed to log job start: {str(e)}")
    
    def _log_job_completion(self, result: IngestResult):
        """Log job completion to database."""
        try:
            from backend.db import run_sql
            from sqlalchemy import text
            
            status = 'completed' if not result.errors else 'failed'
            
            update_query = text("""
                UPDATE ingest_jobs SET
                    end_time = :end_time,
                    status = :status,
                    rows_inserted = :rows_inserted,
                    rows_updated = :rows_updated,
                    rows_failed = :rows_failed,
                    errors = :errors,
                    updated_at = NOW()
                WHERE job_id = :job_id
            """)
            
            run_sql(update_query, {
                'job_id': self.job_id,
                'end_time': result.end_time,
                'status': status,
                'rows_inserted': result.rows_inserted,
                'rows_updated': result.rows_updated,
                'rows_failed': result.rows_failed,
                'errors': result.errors
            })
            
        except Exception as e:
            logger.error(f"Failed to log job completion: {str(e)}")
