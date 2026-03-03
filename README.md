# GBRHS RunBook

Automated data collection pipeline for **UK Housing Stock** (Table 100) from GOV.UK.

Scrapes the Ministry of Housing, Communities and Local Government statistical data sets, parses the ODS spreadsheet (one tab per year with varying structures), and produces standardised DATA/META Excel output files.

## Data Source

- **Page**: [Live tables on dwelling stock (including vacants)](https://www.gov.uk/government/statistical-data-sets/live-tables-on-dwelling-stock-including-vacants)
- **Table**: 100 - Number of dwellings by tenure and district, England
- **Tabs**: Year-based (2009, 2010, ..., 2024) - each tab has different column structures
- **Area**: England (national total)
- **Value**: Total column (sum of all tenure types)
- **Format**: ODS (OpenDocument Spreadsheet)

## Pipeline Steps

1. **Scrape** - Opens Chrome, navigates to GOV.UK, accepts cookies, extracts the release date, checks for new data, and downloads the Table 100 ODS file (single browser session)
2. **Parse** - Reads the ODS file, dynamically scans each year tab (header row, Total column, England row all found by scanning - no hardcoding), extracts one Total value per year
3. **Generate** - Produces timestamped `DATA.xlsx`, `META.xlsx`, and `.zip` output files
4. **Track** - Updates `release_tracker.json` with run history

## Requirements

- Python 3.9+
- Google Chrome (detected automatically via Windows Registry)

### Python packages

```
selenium
pandas
odfpy
openpyxl
```

Install with:

```bash
pip install selenium pandas odfpy openpyxl
```

## Usage

```bash
python orchestrator.py
```

## Configuration

All settings are in `config.py`:

| Setting | Default | Description |
|---|---|---|
| `TARGET_TAB` | `None` | `None` = latest year tab only. `'ALL'` = every year tab. `'2023'` = that specific tab |
| `CHECK_RELEASE_DATE` | `True` | Compare live release date against tracker before downloading |
| `FORCE_RUN` | `False` | Force full pipeline even if release date is unchanged |
| `HEADLESS_MODE` | `False` | Run Chrome in headless mode (no visible browser window) |

## Output Structure

```
output/
  20260227_120000/
    GBRHS_DATA_20260227_120000.xlsx
    GBRHS_META_20260227_120000.xlsx
    GBRHS_20260227_120000.zip
  latest/
    GBRHS_DATA_latest.xlsx
    GBRHS_META_latest.xlsx
    GBRHS_latest.zip
```

## Project Structure

```
orchestrator.py      - Main entry point, runs the full pipeline
config.py            - All configuration settings and selectors
scraper.py           - Selenium-based GOV.UK scraper and downloader
parser.py            - ODS file parser (dynamic per-tab structure discovery)
file_generator.py    - Excel DATA/META file and ZIP generator
release_tracker.py   - Persistent release date tracking (JSON)
logger_setup.py      - Dual console + file logging setup
```

## Time Series

| Code | Description |
|---|---|
| `GOVUK.GBR.GBRHSTOT.L.A` | Total Number of Dwellings, England |

## Dynamic Parsing

The parser handles year tabs with varying structures:
- **2009-2011**: 9 columns, "ENGLAND" (uppercase), different column names
- **2012-2022**: 8 columns, header at row 3, "England" in Area column
- **2023-2024**: 8 columns, header at row 4 (extra metadata rows)

No positions are hardcoded - the parser scans each tab for the header row (containing "Total"), finds the Total column index, and locates the England row by case-insensitive match.
