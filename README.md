# Setup-Agent-Data

This repository contains the raw data and data processing scripts used in the research paper titled:

**Setup AGent (SAG): A Dual-Model LLM Agent for Autonomous End-to-End Java Project Configuration**

## Repository Structure

### Data
- **`logs/Log_Results/`**: Contains detailed logs for each API combination tested. Each subdirectory corresponds to a specific configuration, such as `gpt5+gpt5_1` or `o4-mini+o4-mini_3`.
- **`logs/summary/`**: Contains summary statistics and overall results for the experiments. Each CSV file corresponds to a specific configuration.
- **`project_model_success_counts.xlsx`**: An Excel file summarizing the success counts for different models and configurations.
- **`summary_combined.csv`**: A combined summary of results across all configurations.

### Scripts
- **`logs/Count success_times.py`**: Script for counting success times in the logs.
- **`logs/get_csv_result_summary_report.py`**: Script for generating summary reports from CSV files.
- **`logs/get_sum_combin.py`**: Script for combining results across multiple configurations.
- **`logs/Generation Effect Metrics.py`**: This script generates data for Table 1 in the paper, focusing on effect metrics.
- **`logs/analyze_tokens.py`**: This script generates data for Table 2 in the paper, focusing on token analysis.

## How to Read the Data
1. **Detailed Logs**: Navigate to `logs/Log_Results/` to find logs for specific API combinations. Each subdirectory contains logs for individual projects and configurations.
2. **Summary Results**: Open the CSV files in `logs/summary/` for aggregated statistics and overall performance metrics.
3. **Scripts**: Use the provided Python scripts in the `logs/` directory to process or analyze the data further.

## How to Use the Scripts
1. **Generate Table 1**: Run `logs/Generation Effect Metrics.py` to produce the data for Table 1. Ensure the required input files are in the `logs/` directory.
2. **Generate Table 2**: Run `logs/analyze_tokens.py` to produce the data for Table 2. Ensure the required input files are in the `logs/` directory.

This repository serves as a companion to the paper and provides all necessary data and tools for reproducing the results.