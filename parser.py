# parser.py
# Parses LiveTable100 ODS file - extracts Total dwellings for England from year tabs

import re
import logging
import pandas as pd
import config

logger = logging.getLogger(__name__)


class GBRHSParser:
    """Parses Table 100 ODS: one tab per year, variable structure per tab"""

    def __init__(self):
        self.logger = logger

    def parse_ods(self, file_path):
        """
        Parse the ODS file and extract England Total from each year tab.

        Returns list of dicts: [{'year': 2024, 'value': 25617413.0}, ...]
        """

        self.logger.info(f"\nParsing ODS: {file_path}")

        ods = pd.ExcelFile(file_path, engine='odf')
        all_tabs = ods.sheet_names
        self.logger.info(f"ODS tabs: {all_tabs}")

        # Find year tabs (numeric names)
        year_tabs = self._find_year_tabs(all_tabs)

        if not year_tabs:
            self.logger.error("No year tabs found in ODS file")
            return None

        self.logger.info(f"Year tabs found: {year_tabs}")

        # Determine which tabs to parse
        if config.TARGET_TAB is None:
            # Latest year tab only
            tabs_to_parse = [year_tabs[-1]]
            self.logger.info(f"TARGET_TAB is None: parsing latest year tab '{tabs_to_parse[0]}'")
        elif str(config.TARGET_TAB).upper() == 'ALL':
            # All year tabs
            tabs_to_parse = year_tabs
            self.logger.info(f"TARGET_TAB is ALL: parsing all {len(tabs_to_parse)} year tabs")
        else:
            # Specific tab requested
            target = str(config.TARGET_TAB)
            if target in year_tabs:
                tabs_to_parse = [target]
                self.logger.info(f"TARGET_TAB set: parsing only '{target}'")
            else:
                self.logger.error(f"Configured TARGET_TAB '{target}' not found in ODS. Available: {year_tabs}")
                return None

        # Extract data from each year tab
        results = []
        for tab_name in tabs_to_parse:
            record = self._parse_year_tab(file_path, tab_name)
            if record:
                results.append(record)

        if not results:
            self.logger.error("No data extracted from any year tab")
            return None

        results.sort(key=lambda r: r['year'])

        self.logger.info(f"Extracted {len(results)} data points")
        self._validate(results)
        return results

    def _find_year_tabs(self, tab_names):
        """Find tabs that are numeric year names (e.g., '2009', '2024')"""

        year_tabs = []
        for name in tab_names:
            name_clean = str(name).strip()
            if re.match(r'^\d{4}$', name_clean):
                year_tabs.append(name_clean)

        year_tabs.sort()
        return year_tabs

    def _parse_year_tab(self, file_path, tab_name):
        """
        Dynamically scan a single year tab and extract England Total.
        Handles varying structures across years.

        Returns dict: {'year': 2024, 'value': 25617413.0} or None
        """

        self.logger.info(f"\n--- Parsing tab: {tab_name} ---")

        df = pd.read_excel(file_path, sheet_name=tab_name, engine='odf', header=None)
        self.logger.info(f"Tab shape: {df.shape}")

        # Step 1: Find header row (row containing 'Total')
        header_idx = self._find_header_row(df)
        if header_idx is None:
            self.logger.warning(f"Could not find header row in tab '{tab_name}' - skipping")
            return None

        headers = [str(v).strip() for v in df.iloc[header_idx].values]
        self.logger.info(f"Header row {header_idx}: {headers}")

        # Step 2: Find 'Total' column
        total_col_idx = self._find_total_column(headers)
        if total_col_idx is None:
            self.logger.warning(f"'Total' column not found in tab '{tab_name}' - skipping")
            return None

        self.logger.info(f"'Total' column at index {total_col_idx}")

        # Step 3: Find England row (search all columns, case-insensitive)
        england_idx = self._find_england_row(df, header_idx)
        if england_idx is None:
            self.logger.warning(f"'England' row not found in tab '{tab_name}' - skipping")
            return None

        self.logger.info(f"'England' row at index {england_idx}")

        # Step 4: Extract Total value
        raw_value = df.iloc[england_idx, total_col_idx]
        self.logger.debug(f"  Raw value: {raw_value} (type: {type(raw_value).__name__})")

        value = self._clean_value(raw_value)
        if value is None:
            self.logger.warning(f"Could not parse Total value in tab '{tab_name}': {raw_value}")
            return None

        year = int(tab_name)
        self.logger.info(f"  Year {year}: {value:,.0f}")

        return {'year': year, 'value': value}

    def _find_header_row(self, df):
        """Scan rows to find the header row containing 'Total'."""

        # Only scan first 15 rows (headers are always near the top)
        scan_limit = min(15, len(df))

        for i in range(scan_limit):
            row_values = [str(v).strip().lower() for v in df.iloc[i].values]
            if 'total' in row_values:
                return i

        return None

    def _find_total_column(self, headers):
        """Find the column index with header 'Total' (case-insensitive)."""

        for idx, h in enumerate(headers):
            if h.lower() == 'total':
                return idx

        return None

    def _find_england_row(self, df, header_idx):
        """
        Find the row containing 'England' (case-insensitive).
        Searches all columns in rows below the header.
        Only matches exact 'england', not substrings like 'New England'.
        """

        for i in range(header_idx + 1, min(header_idx + 20, len(df))):
            for j in range(min(5, df.shape[1])):
                cell = str(df.iloc[i, j]).strip()
                if cell.lower() == 'england':
                    return i

        return None

    def _clean_value(self, raw):
        """Convert raw cell value to float. Handles numbers, strings, [x] markers."""

        if pd.isna(raw):
            return None

        if isinstance(raw, (int, float)):
            return float(raw)

        raw_str = str(raw).strip()

        # Skip suppressed values like [x]
        if raw_str.startswith('[') and raw_str.endswith(']'):
            return None

        # Remove commas and try parsing
        raw_str = raw_str.replace(',', '')
        try:
            return float(raw_str)
        except ValueError:
            return None

    def _validate(self, results):
        """Basic validation on extracted data."""

        self.logger.info("Validating extracted data...")

        for record in results:
            val = record['value']
            year = record['year']

            if val < config.MIN_EXPECTED_VALUE:
                self.logger.warning(f"Year {year}: value {val:,.0f} below minimum threshold {config.MIN_EXPECTED_VALUE:,}")
            if val > config.MAX_EXPECTED_VALUE:
                self.logger.warning(f"Year {year}: value {val:,.0f} above maximum threshold {config.MAX_EXPECTED_VALUE:,}")

        self.logger.info("Validation complete")


def main():
    """Test parser against sample ODS"""
    from logger_setup import setup_logging
    setup_logging()

    import sys
    test_file = sys.argv[1] if len(sys.argv) > 1 else './Project information/LiveTable100.ods'

    parser = GBRHSParser()
    results = parser.parse_ods(test_file)

    if results:
        print(f"\nExtracted {len(results)} data points:")
        for r in results:
            print(f"  {r['year']}: {r['value']:,.0f}")
    else:
        print("\nParsing failed")


if __name__ == '__main__':
    main()
