# file_generator.py
# Generate Excel DATA and META files for GBRHS dataset

import os
import shutil
import zipfile
import logging
from datetime import datetime
from openpyxl import Workbook
import config

logger = logging.getLogger(__name__)


class GBRHSFileGenerator:
    """Generates Excel DATA and META files in the required format"""

    def __init__(self):
        self.logger = logger

    def create_data_file(self, data_records, output_path):
        """
        Create the DATA Excel file.

        Layout:
          Row 1: [empty] | CODE_1
          Row 2: [empty] | DESC_1
          Row 3+: YEAR   | VALUE_1
        """

        self.logger.info(f"Creating DATA file with {len(data_records)} records")

        wb = Workbook()
        ws = wb.active
        ws.title = 'DATA'

        # Row 1: Codes
        for col_idx, col_info in enumerate(config.OUTPUT_COLUMNS):
            ws.cell(row=1, column=col_idx + 2, value=col_info['code'])

        # Row 2: Descriptions
        for col_idx, col_info in enumerate(config.OUTPUT_COLUMNS):
            ws.cell(row=2, column=col_idx + 2, value=col_info['description'])

        # Sort data records by year
        data_records.sort(key=lambda x: x['year'])

        # Data rows (starting from row 3)
        for row_idx, record in enumerate(data_records, start=3):
            ws.cell(row=row_idx, column=1, value=record['year'])

            for col_idx, col_info in enumerate(config.OUTPUT_COLUMNS):
                ws.cell(row=row_idx, column=col_idx + 2, value=record['value'])

        wb.save(output_path)
        self.logger.info(f"DATA file saved: {output_path}")
        return output_path

    def create_meta_file(self, output_path, release_date=None):
        """Create the META Excel file with metadata for all time series."""

        self.logger.info("Creating META file")

        wb = Workbook()
        ws = wb.active
        ws.title = 'META'

        # Header row
        for col_idx, col_name in enumerate(config.METADATA_COLUMNS, start=1):
            ws.cell(row=1, column=col_idx, value=col_name)

        # Data rows - one for each time series
        for row_idx, col_info in enumerate(config.OUTPUT_COLUMNS, start=2):
            row_data = {
                'CODE': col_info['code'],
                'DESCRIPTION': col_info['description'],
                'FREQUENCY': config.METADATA_DEFAULTS['FREQUENCY'],
                'MULTIPLIER': col_info['multiplier'],
                'AGGREGATION_TYPE': config.METADATA_DEFAULTS['AGGREGATION_TYPE'],
                'UNIT_TYPE': config.METADATA_DEFAULTS['UNIT_TYPE'],
                'DATA_TYPE': config.METADATA_DEFAULTS['DATA_TYPE'],
                'DATA_UNIT': config.METADATA_DEFAULTS['DATA_UNIT'],
                'SEASONALLY_ADJUSTED': config.METADATA_DEFAULTS['SEASONALLY_ADJUSTED'],
                'ANNUALIZED': config.METADATA_DEFAULTS['ANNUALIZED'],
                'PROVIDER_MEASURE_URL': config.METADATA_DEFAULTS['PROVIDER_MEASURE_URL'],
                'PROVIDER': config.METADATA_DEFAULTS['PROVIDER'],
                'SOURCE': config.METADATA_DEFAULTS['SOURCE'],
                'SOURCE_DESCRIPTION': config.METADATA_DEFAULTS['SOURCE_DESCRIPTION'],
                'COUNTRY': config.METADATA_DEFAULTS['COUNTRY'],
                'DATASET': config.METADATA_DEFAULTS['DATASET']
            }

            for col_idx, col_name in enumerate(config.METADATA_COLUMNS, start=1):
                ws.cell(row=row_idx, column=col_idx, value=row_data.get(col_name, ''))

        wb.save(output_path)
        self.logger.info(f"META file saved: {output_path}")
        return output_path

    def create_zip_file(self, data_file, meta_file, zip_path):
        """Create a ZIP file containing the DATA and META files."""

        self.logger.info(f"Creating ZIP file: {zip_path}")

        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            zipf.write(data_file, os.path.basename(data_file))
            zipf.write(meta_file, os.path.basename(meta_file))

        self.logger.info(f"ZIP file created: {zip_path}")
        return zip_path

    def generate_files(self, parsed_data, output_dir, release_date=None):
        """Generate DATA, META, and ZIP files from parsed data."""

        os.makedirs(output_dir, exist_ok=True)

        timestamp = config.RUN_TIMESTAMP
        data_filename = config.DATA_FILE_PATTERN.format(timestamp=timestamp)
        meta_filename = config.META_FILE_PATTERN.format(timestamp=timestamp)
        zip_filename = config.ZIP_FILE_PATTERN.format(timestamp=timestamp)

        data_path = os.path.join(output_dir, data_filename)
        meta_path = os.path.join(output_dir, meta_filename)
        zip_path = os.path.join(output_dir, zip_filename)

        self.create_data_file(parsed_data, data_path)
        self.create_meta_file(meta_path, release_date)
        self.create_zip_file(data_path, meta_path, zip_path)

        # Copy to 'latest' folder
        latest_dir = config.LATEST_OUTPUT_DIR
        os.makedirs(latest_dir, exist_ok=True)

        latest_data = os.path.join(latest_dir, "GBRHS_DATA_latest.xlsx")
        latest_meta = os.path.join(latest_dir, "GBRHS_META_latest.xlsx")
        latest_zip = os.path.join(latest_dir, "GBRHS_latest.zip")

        shutil.copy2(data_path, latest_data)
        shutil.copy2(meta_path, latest_meta)
        shutil.copy2(zip_path, latest_zip)

        self.logger.info("Files also copied to 'latest' folder")

        return {
            'data_file': data_path,
            'meta_file': meta_path,
            'zip_file': zip_path,
        }
