# scraper.py
# Downloads Table 100 ODS file from GOV.UK and extracts release date

import os
import sys
import time
import glob
import logging
import winreg
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import config
from release_tracker import ReleaseTracker

logger = logging.getLogger(__name__)


class GBRHSScraper:
    """Downloads Table 100 ODS from GOV.UK and scrapes release date"""

    def __init__(self):
        self.driver = None
        self.download_dir = None
        self.logger = logger
        self.release_date = None

    def _get_chrome_version_from_registry(self):
        """Read Chrome version from Windows registry"""
        try:
            registry_paths = [
                (winreg.HKEY_CURRENT_USER, r"Software\Google\Chrome\BLBeacon"),
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Google\Chrome\BLBeacon"),
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Google\Chrome\BLBeacon"),
            ]

            for hkey, path in registry_paths:
                try:
                    key = winreg.OpenKey(hkey, path)
                    version, _ = winreg.QueryValueEx(key, "version")
                    winreg.CloseKey(key)
                    major_version = int(version.split('.')[0])
                    self.logger.info(f"Detected Chrome version from registry: {version} (major: {major_version})")
                    return major_version
                except FileNotFoundError:
                    continue
                except Exception as e:
                    self.logger.debug(f"Could not read from {path}: {e}")
                    continue

            self.logger.warning("Could not detect Chrome version from registry")
            return None

        except Exception as e:
            self.logger.warning(f"Error reading Chrome version from registry: {e}")
            return None

    def setup_driver(self):
        """Initialize Chrome driver with download preferences"""

        self.download_dir = os.path.abspath(config.DOWNLOAD_DIR)
        os.makedirs(self.download_dir, exist_ok=True)

        chrome_options = Options()

        prefs = {
            "download.default_directory": self.download_dir,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
        }
        chrome_options.add_experimental_option("prefs", prefs)

        if config.HEADLESS_MODE:
            chrome_options.add_argument('--headless')
            chrome_options.add_argument('--disable-gpu')

        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--window-size=1920,1080')

        self.driver = webdriver.Chrome(options=chrome_options)
        self.driver.set_page_load_timeout(config.WAIT_TIMEOUT * 3)

        self.logger.info("Chrome driver initialized")
        self.logger.info(f"Download directory: {self.download_dir}")

    def navigate_to_page(self):
        """Navigate to the GOV.UK dwelling stock page"""

        self.logger.info(f"Navigating to {config.BASE_URL}")
        self.driver.get(config.BASE_URL)
        time.sleep(config.PAGE_LOAD_DELAY)
        self.logger.info("Page loaded successfully")

    def handle_cookie_consent(self):
        """Click 'Accept additional cookies' on GOV.UK cookie banner"""

        self.logger.info("Handling cookie consent...")

        try:
            wait = WebDriverWait(self.driver, config.WAIT_TIMEOUT)
            accept_button = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, config.SELECTORS['cookie_accept']))
            )

            self.logger.info("Cookie consent banner found")
            accept_button.click()
            time.sleep(1)

            try:
                hide_button = WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, config.SELECTORS['cookie_hide']))
                )
                hide_button.click()
                time.sleep(0.5)
            except TimeoutException:
                pass

            self.logger.info("Cookie consent accepted")
            return True

        except TimeoutException:
            self.logger.warning("Cookie consent banner not found (may have been accepted previously)")
            return False
        except Exception as e:
            self.logger.error(f"Error handling cookie consent: {e}")
            return False

    def extract_release_date(self):
        """Extract 'Last updated' date from page metadata."""

        self.logger.info("Extracting release date...")

        try:
            terms = self.driver.find_elements(By.CSS_SELECTOR, config.SELECTORS['metadata_term'])

            for term in terms:
                if 'last updated' in term.text.lower():
                    dd = term.find_element(By.XPATH, 'following-sibling::dd[1]')
                    raw_text = dd.text.strip()

                    date_text = raw_text.split('\n')[0].strip()
                    date_text = date_text.split('\u2014')[0].strip()
                    date_text = date_text.split('See all')[0].strip().rstrip('\u2014').rstrip('—').strip()

                    self.logger.info(f"Found release date: {date_text}")
                    self.release_date = date_text
                    return date_text

            self.logger.warning("'Last updated' metadata not found")
            return None

        except Exception as e:
            self.logger.error(f"Error extracting release date: {e}")
            return None

    def find_and_download_table(self):
        """
        Dynamically find the Table 100 link and click to trigger download.
        Matches on 'Table 100' and 'dwelling' in the link text.
        Returns path to downloaded file.
        """

        self.logger.info(f"Searching for {config.TARGET_TABLE} link...")

        try:
            links = self.driver.find_elements(By.CSS_SELECTOR, config.SELECTORS['attachment_titles'])

            self.logger.info(f"Found {len(links)} attachment links on page")

            target_link = None
            for link in links:
                link_text = link.text.strip()
                if config.TARGET_TABLE_PATTERN in link_text and 'dwelling' in link_text.lower():
                    target_link = link
                    self.logger.info(f"Found target: {link_text}")
                    self.logger.info(f"URL: {link.get_attribute('href')}")
                    break

            if not target_link:
                self.logger.error(f"{config.TARGET_TABLE} link not found on page")
                return None

            existing_files = set(glob.glob(os.path.join(self.download_dir, '*')))

            self.driver.execute_script(
                "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
                target_link
            )
            time.sleep(1)
            target_link.click()

            self.logger.info("Download triggered, waiting for file...")

            downloaded_file = self._wait_for_download(existing_files)

            if downloaded_file:
                self.logger.info(f"Downloaded: {downloaded_file}")
                return downloaded_file
            else:
                self.logger.error("Download timed out or failed")
                return None

        except Exception as e:
            self.logger.error(f"Error finding/downloading {config.TARGET_TABLE}: {e}")
            return None

    def _wait_for_download(self, existing_files, timeout=None):
        """Wait for a new file to appear in the download directory."""

        if timeout is None:
            timeout = config.DOWNLOAD_WAIT_TIME

        start_time = time.time()

        while time.time() - start_time < timeout:
            current_files = set(glob.glob(os.path.join(self.download_dir, '*')))
            new_files = current_files - existing_files

            if new_files:
                completed = [
                    f for f in new_files
                    if not f.endswith('.crdownload')
                    and not f.endswith('.tmp')
                    and os.path.getsize(f) > 1000
                ]

                if completed:
                    return completed[0]

            time.sleep(1)

        return None

    def run(self):
        """
        Single browser session pipeline:
        1. Navigate to page, handle cookies
        2. Extract release date
        3. If CHECK_RELEASE_DATE enabled: compare with tracker, skip if unchanged
        4. If new data (or check disabled / FORCE_RUN): download Table 100
        5. Close browser

        Returns dict with: status, release_date, last_known, is_new, file_path, download_dir
        """

        tracker = ReleaseTracker()

        try:
            self.setup_driver()
            self.navigate_to_page()
            self.handle_cookie_consent()

            release_date = self.extract_release_date()

            if not release_date:
                self.logger.error("Could not extract release date from page")
                return {
                    'status': 'failed_release_date',
                    'release_date': None,
                    'last_known': None,
                    'is_new': False,
                    'file_path': None,
                    'download_dir': self.download_dir
                }

            is_new = True
            last_known = None

            if config.CHECK_RELEASE_DATE:
                is_new, last_known = tracker.has_new_data(release_date)

                if not is_new and not config.FORCE_RUN:
                    self.logger.info("No new data detected - skipping download")
                    tracker.save(
                        release_date=release_date,
                        run_timestamp=config.RUN_TIMESTAMP,
                        status='skipped_no_new_data'
                    )
                    return {
                        'status': 'skipped_no_new_data',
                        'release_date': release_date,
                        'last_known': last_known,
                        'is_new': False,
                        'file_path': None,
                        'download_dir': self.download_dir
                    }

            downloaded_file = self.find_and_download_table()

            if not downloaded_file:
                self.logger.error(f"Failed to download {config.TARGET_TABLE}")
                tracker.save(
                    release_date=release_date,
                    run_timestamp=config.RUN_TIMESTAMP,
                    status='failed_download'
                )
                return {
                    'status': 'failed_download',
                    'release_date': release_date,
                    'last_known': last_known,
                    'is_new': is_new,
                    'file_path': None,
                    'download_dir': self.download_dir
                }

            return {
                'status': 'downloaded',
                'release_date': release_date,
                'last_known': last_known,
                'is_new': is_new,
                'file_path': downloaded_file,
                'download_dir': self.download_dir
            }

        finally:
            if self.driver:
                self.driver.quit()
                self.logger.info("Browser closed")


def main():
    """Test the scraper"""
    from logger_setup import setup_logging
    setup_logging()

    scraper = GBRHSScraper()
    result = scraper.run()

    print(f"\nStatus: {result['status']}")
    print(f"Release date: {result['release_date']}")
    if result['file_path']:
        print(f"Downloaded: {result['file_path']}")


if __name__ == '__main__':
    main()
