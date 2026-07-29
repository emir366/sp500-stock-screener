# S&P 500 Fundamental Stock Screener

A fast, terminal-based stock screening tool for S&P 500 equities. Up-to-date financial and valuation data are retrieved using the `yfinance` Python library (fetching key statistics through Yahoo Finance API endpoints via `Ticker.info` after scraping active S&P 500 constituents from Wikipedia). To ensure meaningful cross-company evaluation regardless of industry differences, the screening engine groups stocks by GICS sector and calculates normalized percentile scores ($0\text{--}100$) per metric based on relative within-sector peer rank (accounting for whether lower or higher values are desirable). These individual metric percentile scores are then combined into a weighted composite score ($0\text{--}100$), dynamically re-normalized over available metrics for each ticker, providing a holistic quality-and-valuation rank. Results can be visually analyzed in terminal table views or exported to CSV.

---

## Features

- **Automated Data Fetching**: Scrapes current S&P 500 tickers from Wikipedia and queries fundamental metrics using `yfinance` API endpoints.
- **Local Caching System**: Automatically stores fetched fundamental data in a local JSON cache (`data/sp500_fundamentals.json`) valid for 24 hours. Prevents unnecessary network calls, reduces execution time for repeated queries, and supports force-refreshing via `--refresh`.
- **Soft Outlier Pre-Filtering**: Automatically filters out distressed or anomalous stocks (e.g., negative earnings with extreme debt, negative cash flows, P/E > 500) before scoring.
- **Sector-Normalized Percentile Scoring**: Calculates standardized $0\text{--}100$ percentile scores within each GICS sector to eliminate sector-specific valuation biases.
- **Weighted Composite Score**: Computes an aggregate score by summing weighted metric percentiles, dynamically adjusted if certain data points are missing for a ticker.
- **Multiple View Modes**:
  - `overall`: Top-ranked stocks based on composite score.
  - `metric`: Rank stocks by a single fundamental metric (e.g., P/E, ROE, Free Cash Flow Yield).
  - `sector`: Rank and compare stocks within a specific GICS sector.
  - `detail`: Comprehensive breakdown and score components for an individual stock ticker.
- **Rich Terminal UI**: Styled table outputs, status indicators, and color-coded scores.
- **Exporting**: Export any screener query or view directly to a CSV file.

---

## Installation

### Prerequisites
- **Python 3.9+**

### Setup

1. **Clone the Repository**:
   ```bash
   git clone https://github.com/your-username/stock-tracker.git
   cd stock-tracker
   ```

2. **Create and Activate a Virtual Environment**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

---

## Quick Start & Usage

Run the main entry point `main.py` with standard CLI arguments:

```bash
python main.py [OPTIONS]
```

### Common Usage Examples

#### 1. View Top 20 Overall Highest-Scoring Stocks
```bash
python main.py --view overall --top 20
```

#### 2. Screen Stocks with a Minimum Composite Score
Display stocks with a composite fundamental score of 80 or higher:
```bash
python main.py --threshold 80
```

#### 3. Rank Stocks by a Specific Metric
Rank stocks by Return on Equity (`roe`) or Free Cash Flow Yield (`fcf_yield`):
```bash
python main.py --view metric --metric roe --top 15
```

#### 4. Sector-Specific Screening
Filter and rank stocks within the **Technology** sector:
```bash
python main.py --view sector --sector "Technology" --top 10
```

#### 5. Combining Flags (e.g. Sector + Metric + Top N)
Rank top 10 stocks in the **Technology** sector specifically by **P/E ratio score**:
```bash
python main.py --sector "Technology" --metric pe --top 10
```

#### 6. Detailed Stock Inspection
View a deep-dive metric breakdown for a specific ticker (e.g., Apple):
```bash
python main.py --view detail --symbol AAPL
```

#### 6. Export Screened Results to CSV
```bash
python main.py --threshold 65 --export top_stocks.csv
```

#### 7. Force Refresh Cache
Ignore local 24-hour cache and re-fetch real-time data from Yahoo Finance:
```bash
python main.py --refresh
```

#### 8. Discover Available Sectors & Metrics
```bash
# List all available metrics and short-names
python main.py --list-metrics

# List all available GICS sectors
python main.py --list-sectors
```

---

## CLI Options Reference

| Argument | Description | Default |
| :--- | :--- | :--- |
| `--threshold N` | Minimum composite score to display | `60` |
| `--view MODE` | View mode: `overall`, `metric`, `sector`, `detail` | `overall` |
| `--metric NAME` | Metric to rank by (required for `metric` view) | `None` |
| `--sector NAME` | Sector to filter by (required for `sector` view) | `None` |
| `--symbol TICKER` | Ticker symbol to inspect (required for `detail` view) | `None` |
| `--top N` | Limit table output to top N results | `25` |
| `--all`   | Output all matching results  | - |
| `--refresh` | Force re-fetch data, ignoring local cache | `False` |
| `--export PATH` | Export screened results to specified CSV path | `None` |
| `--list-metrics` | Print all available metric short-names and exit | — |
| `--list-sectors` | Print all available GICS sectors and exit | — |
