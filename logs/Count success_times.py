import pandas as pd
import os

def count_success_times():
    """
    Reads the summary_combined.csv file and generates a table counting
    the number of successful builds for each project and model combination.
    """
    # Define file paths
    input_csv = 'logs\\summary_combined.csv'
    output_csv = 'logs\\project_model_success_counts.csv'
    output_excel = 'logs\\project_model_success_counts.xlsx'

    # Check if the input file exists
    if not os.path.exists(input_csv):
        print(f"Error: Input file '{input_csv}' not found.")
        return

    # Read the CSV file
    try:
        df = pd.read_csv(input_csv)
    except Exception as e:
        print(f"Error reading CSV file: {e}")
        return

    # Ensure required columns exist
    required_columns = ['project_name', 'model_combo', 'build_success']
    if not all(col in df.columns for col in required_columns):
        print(f"Error: CSV file must contain the columns: {required_columns}")
        return

    # Filter for successful builds
    success_df = df[df['build_success'] == True]

    # Create a pivot table to count successes
    # We use pivot_table with aggfunc='size' which is equivalent to count
    success_counts = success_df.pivot_table(
        index='project_name',
        columns='model_combo',
        values='build_success',
        aggfunc='size',  # Count occurrences
        fill_value=0
    )

    # Add a 'Total' column for the sum of successes per project
    success_counts['Total'] = success_counts.sum(axis=1)

    # Add a 'Total' row for the sum of successes per model
    total_row = success_counts.sum().to_frame('Total').T
    success_counts = pd.concat([success_counts, total_row])

    # Save the resulting table to CSV and Excel
    try:
        success_counts.to_csv(output_csv)
        success_counts.to_excel(output_excel)
        print(f"Successfully created success count table: '{output_csv}' and '{output_excel}'")
        print("\nPreview of the generated table:")
        print(success_counts)
    except Exception as e:
        print(f"Error saving output file: {e}")

if __name__ == '__main__':
    count_success_times()
