#!/usr/bin/env python3
"""
CLI runner for ingestion jobs.

Usage:
    python -m backend.ingest.run_ingest --source ticketmaster --limit 50 --dry-run
    python -m backend.ingest.run_ingest --source ticketmaster --since 2024-01-01
"""

import argparse
import sys
import os
from datetime import datetime
from typing import Dict, Type

# Add the backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.ingest.base import BaseIngestJob, IngestJobParams
from backend.ingest.ticketmaster import TicketmasterIngestJob
from backend.ingest.eventbrite import EventbriteIngestJob
from backend.ingest.baltimore_city import BaltimoreCityScraperJob
from backend.ingest.jhu_events import JHUEventsIngestJob


class IngestJobRegistry:
    """Registry for available ingestion jobs."""
    
    _jobs: Dict[str, Type[BaseIngestJob]] = {
        'ticketmaster': TicketmasterIngestJob,
        'eventbrite': EventbriteIngestJob,
        'baltimore_city': BaltimoreCityScraperJob,
        'jhu_events': JHUEventsIngestJob,
        # Future jobs can be added here
    }
    
    @classmethod
    def get_job_class(cls, source: str) -> Type[BaseIngestJob]:
        """Get the job class for a source."""
        if source not in cls._jobs:
            available = ', '.join(cls._jobs.keys())
            raise ValueError(f"Unknown source '{source}'. Available sources: {available}")
        
        return cls._jobs[source]
    
    @classmethod
    def list_sources(cls) -> list[str]:
        """List all available sources."""
        return list(cls._jobs.keys())


def parse_datetime(date_str: str) -> datetime:
    """Parse datetime string in various formats."""
    formats = [
        '%Y-%m-%d',
        '%Y-%m-%d %H:%M:%S',
        '%Y-%m-%dT%H:%M:%S',
        '%Y-%m-%dT%H:%M:%SZ',
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    
    raise ValueError(f"Unable to parse datetime: {date_str}")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Run ingestion jobs for various event sources',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run Ticketmaster ingestion with 50 events
  python -m backend.ingest.run_ingest --source ticketmaster --limit 50
  
  # Dry run to see what would be fetched
  python -m backend.ingest.run_ingest --source ticketmaster --dry-run
  
  # Fetch events since a specific date
  python -m backend.ingest.run_ingest --source ticketmaster --since 2024-01-01
  
  # List available sources
  python -m backend.ingest.run_ingest --list-sources
        """
    )
    
    parser.add_argument(
        '--source',
        help='Data source to ingest from'
    )
    parser.add_argument(
        '--limit',
        type=int,
        help='Maximum number of events to fetch'
    )
    parser.add_argument(
        '--since',
        help='Only fetch events since this date (YYYY-MM-DD format)'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Run without actually inserting data'
    )
    parser.add_argument(
        '--list-sources',
        action='store_true',
        help='List available data sources'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    # Handle list sources
    if args.list_sources:
        sources = IngestJobRegistry.list_sources()
        print("Available sources:")
        for source in sources:
            print(f"  - {source}")
        return 0
    
    # Validate required arguments
    if not args.source:
        parser.error("--source is required (use --list-sources to see available sources)")
    
    # Configure logging
    import logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    try:
        # Parse since date if provided
        since_date = None
        if args.since:
            since_date = parse_datetime(args.since)
        
        # Create job parameters
        params = IngestJobParams(
            limit=args.limit,
            since=since_date,
            dry_run=args.dry_run
        )
        
        # Get and run the job
        job_class = IngestJobRegistry.get_job_class(args.source)
        job = job_class(params)
        
        print(f"Starting {args.source} ingestion job...")
        if args.dry_run:
            print("DRY RUN MODE - No data will be inserted")
        
        result = job.run()
        
        # Print results
        print("\n" + "="*50)
        print("INGESTION JOB COMPLETED")
        print("="*50)
        print(f"Job ID: {result.job_id}")
        print(f"Source: {result.source}")
        print(f"Start Time: {result.start_time}")
        print(f"End Time: {result.end_time}")
        print(f"Duration: {result.end_time - result.start_time}")
        print(f"Rows Inserted: {result.rows_inserted}")
        print(f"Rows Updated: {result.rows_updated}")
        print(f"Rows Failed: {result.rows_failed}")
        print(f"Dry Run: {result.dry_run}")
        
        if result.errors:
            print(f"\nErrors ({len(result.errors)}):")
            for error in result.errors:
                print(f"  - {error}")
        
        # Return appropriate exit code
        if result.errors and not args.dry_run:
            return 1  # Error exit code
        else:
            return 0  # Success exit code
            
    except Exception as e:
        print(f"Fatal error: {str(e)}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())




## need to add llm functionality here, willl do later