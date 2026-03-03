# release_tracker.py
# Tracks the last known release date to detect new data availability

import os
import json
import logging
from datetime import datetime
import config

logger = logging.getLogger(__name__)


class ReleaseTracker:
    """Persists the last known release date to a JSON file."""

    def __init__(self):
        self.tracker_file = config.RELEASE_TRACKER_FILE
        self.logger = logger

    def load(self):
        """Load the tracker file. Returns dict or empty dict if not found."""

        if not os.path.exists(self.tracker_file):
            self.logger.info("No release tracker file found (first run)")
            return {}

        try:
            with open(self.tracker_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.logger.info(f"Loaded tracker: last release date = {data.get('last_release_date')}")
            return data
        except Exception as e:
            self.logger.error(f"Error loading tracker file: {e}")
            return {}

    def save(self, release_date, run_timestamp, data_points=None, status='success'):
        """Save the current release date and run info to the tracker file."""

        tracker = self.load()

        if 'history' not in tracker:
            tracker['history'] = []

        tracker['last_release_date'] = release_date
        tracker['last_run_timestamp'] = run_timestamp
        tracker['last_run_status'] = status
        tracker['last_run_datetime'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        tracker['history'].append({
            'release_date': release_date,
            'run_timestamp': run_timestamp,
            'run_datetime': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'data_points': data_points,
            'status': status
        })

        try:
            with open(self.tracker_file, 'w', encoding='utf-8') as f:
                json.dump(tracker, f, indent=2, ensure_ascii=False)
            self.logger.info(f"Tracker saved: release_date={release_date}, status={status}")
        except Exception as e:
            self.logger.error(f"Error saving tracker file: {e}")

    def has_new_data(self, live_release_date):
        """Compare the live release date against the last known one."""

        tracker = self.load()
        last_known = tracker.get('last_release_date')

        if last_known is None:
            self.logger.info("First run - no previous release date stored")
            return True, None

        if live_release_date != last_known:
            self.logger.info(f"NEW DATA DETECTED: '{last_known}' -> '{live_release_date}'")
            return True, last_known

        self.logger.info(f"No new data: release date unchanged ('{live_release_date}')")
        return False, last_known
