# Fundamental Stock Screener

A Python-based systematic stock screening and ranking engine combining fundamental filters, price-based metrics, multi-factor scoring, shortlist generation, and lightweight historical backtesting.

## Overview

The Fundamental Stock Screener is designed to reduce a broad equity universe into a smaller set of securities that satisfy predefined fundamental and quantitative criteria.

The system downloads and caches historical market data, retrieves company fundamentals, applies fundamental filters, evaluates price and risk characteristics, ranks qualifying securities using a weighted multi-factor model, and generates a final research shortlist.

A lightweight backtesting module is also included to evaluate the historical behavior of the screening methodology against the S&P 500 benchmark.

This project represents an earlier stage in the development of my systematic investment research workflow and helped establish concepts later extended into more advanced investment and portfolio systems.

---

## System Workflow

```text
Stock Universe
      |
      v
Market Data Collection
      |
      v
Fundamental Data
      |
      v
Fundamental Filters
      |
      v
Price & Risk Metrics
      |
      v
Multi-Factor Ranking
      |
      v
Shortlist Generation
      |
      v
Backtest-Lite
      |
      v
CSV / Summary Outputs
```

---

## Core Features

### Universe Management

The screener loads a configurable stock universe and automatically validates securities based on available market data.

The data pipeline includes:

- Configurable ticker universe
- Historical price retrieval
- Local market-data caching
- Download retry handling
- Automatic removal of securities with unavailable price data
- Cleaned and rejected universe reporting

This allows the system to continue operating even when individual securities fail to download.

---

### Fundamental Screening

The screener retrieves company-level fundamental information and applies configurable screening rules before securities enter the ranking stage.

The fundamental layer can evaluate metrics such as:

- Market capitalization
- Price-to-earnings ratio
- Free cash flow
- Current market price
- 52-week high
- Distance from 52-week high

Screening thresholds are managed through `app_config.py`, allowing the investment rules to be modified without changing the core screening modules.

---

### Price & Risk Metrics

For securities that pass the fundamental screen, the system calculates quantitative market metrics including:

- 12-month return
- 6-month return
- 3-month return
- 1-month return
- Annualized volatility
- Maximum drawdown
- Average dollar trading volume
- Historical-data coverage

Completeness checks prevent securities with insufficient historical data from entering the final ranking process.

---

## Multi-Factor Ranking

Qualifying securities are ranked using a weighted scoring framework.

The ranking model combines three primary components:

- **Momentum score**
- **Valuation score**
- **Risk score**

These components are combined into a total score used to rank the surviving securities.

The scoring weights are configurable through `app_config.py`, allowing the ranking methodology to be adjusted without rewriting the ranking engine.

---

## Shortlist Generation

After ranking, the system generates a final research shortlist.

Additional constraints can be applied to the ranked securities, including:

- Maximum volatility
- Maximum drawdown
- Minimum trailing return
- Minimum average dollar volume
- Maximum shortlist size

This separates the broader ranked universe from the smaller group of securities intended for further investment research.

---

## Backtest-Lite

The project includes a lightweight historical backtesting module.

The backtest evaluates the screening methodology using historical price data and compares portfolio behavior against SPY as the market benchmark.

Generated backtest outputs include:

- Portfolio equity history
- Trade history
- Backtest summary

The backtest is intended as a research diagnostic rather than a production-grade trading simulation.

---

## Output Files

The system automatically generates several analytical and diagnostic files.

Primary outputs include:

```text
outputs/
|-- final.csv
|-- final_shortlist.csv
|-- summary.txt
|-- backtest_equity.csv
|-- backtest_trades.csv
`-- backtest_summary.txt
```

Additional diagnostic outputs include:

- `fundamentals.csv`
- `metrics.csv`
- `ranked.csv`
- `shortlist.csv`
- `universe_cleaned.txt`
- `universe_removed.txt`
- `price_download_failures.csv` when download failures occur

These files make it possible to inspect each major stage of the screening pipeline independently.

---

## Project Structure

```text
Fundamental-stock-screener/
|-- app_config.py
|-- main.py
|-- README.md
|-- Requirements.txt
|-- data/
|   `-- universe.txt
|-- screener/
|   |-- __init__.py
|   |-- backtest.py
|   |-- data_loader.py
|   |-- filters.py
|   |-- fundamentals.py
|   |-- metrics.py
|   |-- ranker.py
|   |-- shortlist.py
|   `-- universe.py
`-- outputs/
```

---

## Technology Stack

- **Python** — screening, ranking, and backtesting logic
- **pandas** — tabular and time-series data processing
- **NumPy** — numerical calculations
- **yFinance** — market and fundamental data
- **CSV / text outputs** — analytical reporting and diagnostics

---

## Running the Project

### 1. Clone the repository

```bash
git clone https://github.com/Khushpyfinance/Fundamental-stock-screener.git
cd Fundamental-stock-screener
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r Requirements.txt
```

### 5. Configure the screener

Screening parameters, factor weights, data settings, and shortlist constraints can be modified in:

```text
app_config.py
```

The stock universe can be modified in:

```text
data/universe.txt
```

### 6. Run the screener

```bash
python main.py
```

The generated screening, ranking, and backtesting results will be written to the `outputs/` directory.

---

## Current Status

Fundamental Stock Screener V2 is complete as a systematic screening and ranking research tool.

The current version includes:

- Market-data retrieval and caching
- Fundamental screening
- Historical-data validation
- Momentum analysis
- Valuation scoring
- Risk scoring
- Multi-factor security ranking
- Configurable shortlist generation
- Download-failure handling
- Lightweight historical backtesting
- Structured analytical outputs

---

## Scope & Evolution

This project was developed as an early systematic-investing research engine.

Its primary purpose is security screening and ranking rather than full portfolio construction, execution, or portfolio management.

Concepts explored in this project — including systematic filtering, multi-factor ranking, risk controls, and investment-universe reduction — provided a foundation for later investment research systems.

Potential extensions could include:

- Expanded fundamental factors
- Quality and profitability scoring
- Sector-relative ranking
- More rigorous historical factor testing
- Transaction-cost modeling
- Walk-forward testing
- Portfolio construction
- Interactive reporting

---

## Disclaimer

This project is intended for educational and research purposes only.

Nothing in this repository constitutes investment advice or a recommendation to buy or sell securities.