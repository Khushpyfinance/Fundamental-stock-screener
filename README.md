Fundamental Stock Screener
Overview

This project is a Python-based fundamental stock screener that filters publicly traded equities using a rule-based framework built around valuation, profitability, and financial health metrics.

The objective is to apply fundamental analysis concepts to systematically narrow a broad stock universe, supporting idea generation and structured deductive reasoning. The screener is intentionally designed for ranking and filtering, not prediction.

What This Project Does:

The screener:
Retrieves fundamental financial data for a defined universe of equities
Applies configurable, rule-based screening criteria
Filters companies using predefined valuation, profitability, and balance-sheet metrics
Produces a shortlist suitable for further qualitative and quantitative analysis

This tool supports financial research, not automated investment decisions.

Metrics and Screening Criteria:

The screener evaluates companies using the following categories:

Valuation Metrics:
Price-to-Earnings (P/E) – Screens out extremely expensive or loss-making firms
Price-to-Book (P/B) – Used as a rough balance-sheet anchor
Earnings-based constraints – Ensures valuation ratios are meaningful

Profitability & Quality Metrics:
Return on Equity (ROE) – Measures effectiveness of equity capital usage
Profit margins (net or operating) – Confirms operational profitability
Positive earnings constraint – Excludes structurally unprofitable firms

Financial Health / Balance Sheet Metrics:
Debt-related ratios – Controls leverage risk
Equity sanity checks – Avoids impaired capital structures
Basic solvency conditions – Screens out structurally distressed firms

Logical Filters:
Data availability checks – Excludes incomplete records
Consistency checks – Prevents invalid ratio calculations
Deterministic thresholds – Identical inputs yield identical outputs

Intended Use

This project is intended for:
Educational exploration of fundamental analysis
Personal research and disciplined idea generation
Demonstrating how finance and accounting concepts translate into code

Limitations:
Operates on static financial snapshots (no time-series modeling)
Sensitive to selected thresholds and data quality
No risk modeling, backtesting, or portfolio construction

Independent judgment and further analysis are required.

Possible Future Improvements:
Improved data validation and error handling
Time-aware screening and historical comparisons
Backtesting and portfolio construction modules

Disclaimer:
This project is provided for educational and research purposes only and does not constitute investment advice.