# config.py
# Configuration for GBRHS (UK Housing Stock) data collection pipeline

from datetime import datetime

# =====================================================================
# Source configuration
# =====================================================================
BASE_URL = 'https://www.gov.uk/government/statistical-data-sets/live-tables-on-dwelling-stock-including-vacants'

# Target table to find and download
TARGET_TABLE = 'Table 100'
TARGET_TABLE_PATTERN = 'Table 100'

# Target tab within the ODS file
# Set to None to auto-detect the latest year tab only
# Set to 'ALL' to parse every year tab
# Set to a specific year string (e.g., '2023') to target that tab only
TARGET_TAB = None

# Target area row to extract
TARGET_AREA = 'England'

# Target value column (case-insensitive match in header row)
TARGET_COLUMN = 'Total'

# =====================================================================
# CSS selectors for GOV.UK page
# =====================================================================
SELECTORS = {
    'cookie_accept': 'button[data-accept-cookies="true"]',
    'cookie_hide': 'button[data-hide-cookie-banner="true"]',
    'attachment_titles': 'h2.gem-c-attachment__title a.govuk-link',
    'metadata_term': 'dt.gem-c-metadata__term',
}

# =====================================================================
# Output configuration
# =====================================================================
OUTPUT_COLUMNS = [
    {
        'code': 'GOVUK.GBR.GBRHSTOT.L.A',
        'description': 'Total Number of Dwellings, England',
        'multiplier': 1,
    },
]

METADATA_COLUMNS = [
    'CODE', 'DESCRIPTION', 'FREQUENCY', 'MULTIPLIER',
    'AGGREGATION_TYPE', 'UNIT_TYPE', 'DATA_TYPE', 'DATA_UNIT',
    'SEASONALLY_ADJUSTED', 'ANNUALIZED',
    'PROVIDER_MEASURE_URL', 'PROVIDER', 'SOURCE',
    'SOURCE_DESCRIPTION', 'COUNTRY', 'DATASET'
]

METADATA_DEFAULTS = {
    'FREQUENCY': 'A',
    'AGGREGATION_TYPE': 'POINT_IN_TIME',
    'UNIT_TYPE': 'NUMBER',
    'DATA_TYPE': 'LEVEL',
    'DATA_UNIT': 'UNITS',
    'SEASONALLY_ADJUSTED': 'NO',
    'ANNUALIZED': 'NO',
    'PROVIDER_MEASURE_URL': BASE_URL,
    'PROVIDER': 'GOV.UK',
    'SOURCE': 'Ministry of Housing, Communities and Local Government',
    'SOURCE_DESCRIPTION': 'Live tables on dwelling stock (including vacants) - Table 100',
    'COUNTRY': 'GBR',
    'DATASET': 'GBRHS'
}

FILE_PREFIX = 'GBRHS'

# File name patterns
DATA_FILE_PATTERN = 'GBRHS_DATA_{timestamp}.xlsx'
META_FILE_PATTERN = 'GBRHS_META_{timestamp}.xlsx'
ZIP_FILE_PATTERN = 'GBRHS_{timestamp}.zip'

# =====================================================================
# Run settings
# =====================================================================
RUN_TIMESTAMP = datetime.now().strftime('%Y%m%d_%H%M%S')

# Folder paths
OUTPUT_DIR = f'./output/{RUN_TIMESTAMP}'
LATEST_OUTPUT_DIR = './output/latest'
DOWNLOAD_DIR = f'./downloads/{RUN_TIMESTAMP}'
LOG_DIR = f'./logs/{RUN_TIMESTAMP}'

USE_TIMESTAMPED_FOLDERS = True

# =====================================================================
# Browser settings
# =====================================================================
HEADLESS_MODE = False
WAIT_TIMEOUT = 15
PAGE_LOAD_DELAY = 3
DOWNLOAD_WAIT_TIME = 30

# =====================================================================
# Release date tracking
# =====================================================================
RELEASE_TRACKER_FILE = './release_tracker.json'

# Enable/disable release date check before downloading
CHECK_RELEASE_DATE = True

# Force full pipeline even if release date hasn't changed
FORCE_RUN = False

# =====================================================================
# Logging
# =====================================================================
LOG_LEVEL = 'DEBUG'
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
LOG_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'
LOG_TO_CONSOLE = True
LOG_TO_FILE = True
LOG_FILE_PATTERN = 'gbrhs_{timestamp}.log'

DEBUG_MODE = False

# =====================================================================
# Validation
# =====================================================================
MIN_EXPECTED_VALUE = 1_000_000
MAX_EXPECTED_VALUE = 50_000_000
