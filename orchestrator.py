#!/usr/bin/env python3
# orchestrator.py
# Main orchestrator for GBRHS data collection

import os
import sys
from datetime import datetime
import config
from logger_setup import setup_logging
from scraper import GBRHSScraper
from parser import GBRHSParser
from file_generator import GBRHSFileGenerator
from release_tracker import ReleaseTracker
import logging

logger = logging.getLogger(__name__)


def print_banner():
    """Print a welcome banner"""
    print("\n" + "=" * 70)
    print(" GBRHS - UK Housing Stock Data Collection System")
    print(" GOV.UK Table 100 - Number of Dwellings by Tenure, England")
    print("=" * 70 + "\n")


def print_configuration():
    """Print current configuration"""
    print("Configuration:")
    print("-" * 70)
    print(f"  Source: {config.BASE_URL}")
    print(f"  Target: {config.TARGET_TABLE}")
    print(f"  Tab: {config.TARGET_TAB or 'Auto-detect (latest year)'}")
    print(f"  Area: {config.TARGET_AREA}")
    print(f"  Column: {config.TARGET_COLUMN}")
    print(f"  Output: {config.OUTPUT_DIR}")
    print(f"  Downloads: {config.DOWNLOAD_DIR}")
    print(f"  Timestamp: {config.RUN_TIMESTAMP}")
    print(f"  Release check: {config.CHECK_RELEASE_DATE}")
    print(f"  Force run: {config.FORCE_RUN}")
    print("-" * 70 + "\n")


def main():
    """Main execution flow"""

    try:
        setup_logging()

        print_banner()
        print_configuration()

        tracker = ReleaseTracker()

        # =====================================================================
        # STEP 1: Scrape release date + Download Table 100 (single session)
        # =====================================================================
        print("STEP 1: Scraping GOV.UK (release date check + download)")
        print("=" * 70)

        if config.CHECK_RELEASE_DATE:
            print("  Release date check: ENABLED")
        else:
            print("  Release date check: DISABLED (always downloads)")
        if config.FORCE_RUN:
            print("  Force run: ENABLED")

        scraper = GBRHSScraper()
        result = scraper.run()

        if result['status'] == 'failed_release_date':
            logger.error("Could not extract release date from page")
            print("\n[ERROR] Could not extract release date. Exiting.")
            sys.exit(1)

        live_release_date = result['release_date']
        last_known = result['last_known']

        print(f"\n  Live release date:   {live_release_date}")
        if last_known:
            print(f"  Stored release date: {last_known}")
        else:
            print(f"  Stored release date: (none - first run)")

        if result['status'] == 'skipped_no_new_data':
            print(f"\n[SKIP] No new data detected. Release date unchanged.")
            print(f"       Set FORCE_RUN = True or CHECK_RELEASE_DATE = False in config.py to override.")
            logger.info("No new data detected - skipping pipeline")
            print("\n" + "=" * 70 + "\n")
            return 0

        if result['status'] == 'failed_download':
            logger.error(f"Failed to download {config.TARGET_TABLE}")
            print(f"\n[ERROR] Failed to download {config.TARGET_TABLE}. Exiting.")
            sys.exit(1)

        if result['is_new']:
            if last_known:
                print(f"\n[NEW DATA] Release date changed: '{last_known}' -> '{live_release_date}'")
            else:
                print(f"\n[NEW DATA] First run - proceeding with full pipeline")
        elif config.FORCE_RUN:
            print(f"\n[FORCE] FORCE_RUN enabled - proceeding despite unchanged release date")
        elif not config.CHECK_RELEASE_DATE:
            print(f"\n[INFO] Release date check disabled - proceeding with download")

        ods_path = result['file_path']
        release_date = live_release_date

        print(f"\n[SUCCESS] Downloaded: {os.path.basename(ods_path)}")
        print(f"[INFO] Release date: {release_date}")
        logger.info(f"Downloaded: {ods_path}")
        logger.info(f"Release date: {release_date}")

        # =====================================================================
        # STEP 2: Parse ODS file
        # =====================================================================
        print("\n\nSTEP 2: Parsing ODS file")
        print("=" * 70 + "\n")
        logger.info(f"Proceeding with pipeline. Release date: {live_release_date}")

        parser = GBRHSParser()
        parsed_data = parser.parse_ods(ods_path)

        if not parsed_data:
            logger.error("No data extracted from ODS file")
            print("\n[ERROR] No data extracted from ODS file. Exiting.")
            sys.exit(1)

        print(f"[SUCCESS] Extracted {len(parsed_data)} data points\n")
        print(f"  Year range: {parsed_data[0]['year']} to {parsed_data[-1]['year']}")
        print(f"  Sample values:")
        for record in parsed_data[:3]:
            print(f"    {record['year']}: {record['value']:,.0f}")
        if len(parsed_data) > 3:
            print(f"    ...")
            for record in parsed_data[-2:]:
                print(f"    {record['year']}: {record['value']:,.0f}")

        logger.info(f"Successfully parsed {len(parsed_data)} data points")

        # =====================================================================
        # STEP 3: Generate output files
        # =====================================================================
        print("\n\nSTEP 3: Generating Excel output files")
        print("=" * 70 + "\n")

        generator = GBRHSFileGenerator()
        output_files = generator.generate_files(parsed_data, config.OUTPUT_DIR, release_date)

        # =====================================================================
        # STEP 4: Update release tracker and finalize
        # =====================================================================
        tracker.save(
            release_date=live_release_date,
            run_timestamp=config.RUN_TIMESTAMP,
            data_points=len(parsed_data),
            status='success'
        )

        print("\n" + "=" * 70)
        print(" EXECUTION COMPLETE")
        print("=" * 70 + "\n")

        print("Summary:")
        print(f"  Data points: {len(parsed_data)}")

        years = sorted([r['year'] for r in parsed_data])
        if len(years) == 1:
            print(f"  Year: {years[0]}")
        else:
            print(f"  Year range: {years[0]} to {years[-1]}")

        print(f"  Time series: {len(config.OUTPUT_COLUMNS)}")
        print(f"  Release date: {release_date}")
        if last_known and last_known != release_date:
            print(f"  Previous release date: {last_known}")
        print()

        print("Output files:")
        print(f"  DATA: {os.path.basename(output_files['data_file'])}")
        print(f"  META: {os.path.basename(output_files['meta_file'])}")
        print(f"  ZIP:  {os.path.basename(output_files['zip_file'])}")
        print()

        print(f"Output directory: {os.path.dirname(output_files['data_file'])}")
        print(f"Latest files: {config.LATEST_OUTPUT_DIR}")
        print()

        print("=" * 70 + "\n")

        logger.info("Orchestrator completed successfully")

        return 0

    except KeyboardInterrupt:
        print("\n\n[INTERRUPTED] Process interrupted by user")
        logger.warning("Process interrupted by user")
        sys.exit(130)

    except Exception as e:
        print(f"\n[ERROR] An unexpected error occurred: {e}")
        logger.exception("Unexpected error in orchestrator")
        sys.exit(1)


if __name__ == '__main__':
    sys.exit(main())
