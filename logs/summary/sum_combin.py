import os
import csv
import re

summary_dir = "/Users/zhaogengwu/Documents/GitHub/Setup-Agent/logs/Log_Results/summary"
output_file = os.path.join(summary_dir, "summary_combined.csv")

def extract_model_run(filename):
    # filename: {model_combo}_{run_id}.csv
    base = os.path.basename(filename)
    name, _ = os.path.splitext(base)
    parts = name.split('_')
    model_combo = '_'.join(parts[:-1])
    run_id = parts[-1]
    return model_combo, run_id

def clean_test_execution_rate(rate):
    # Handles formats like "#3.4% (76/2248)" or "80.6%"
    match = re.search(r'(\d+(\.\d+)?)%', rate)
    return match.group(1) + '%' if match else rate

rows = []
header_written = False

for fname in os.listdir(summary_dir):
    if fname.endswith('.csv') and fname != "summary_combined.csv":
        fpath = os.path.join(summary_dir, fname)
        model_combo, run_id = extract_model_run(fname)
        with open(fpath, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                row['model_combo'] = model_combo
                row['run_id'] = run_id
                row['test_execution_rate'] = clean_test_execution_rate(row.get('test_execution_rate', ''))
                # Reorder columns: insert model_combo and run_id after project_name
                cols = list(reader.fieldnames)
                idx = cols.index('project_name') + 1
                cols = cols[:idx] + ['model_combo', 'run_id'] + cols[idx:]
                # Write header once
                if not header_written:
                    with open(output_file, 'w', newline='', encoding='utf-8') as out_f:
                        writer = csv.DictWriter(out_f, fieldnames=cols)
                        writer.writeheader()
                    header_written = True
                # Write row
                with open(output_file, 'a', newline='', encoding='utf-8') as out_f:
                    writer = csv.DictWriter(out_f, fieldnames=cols)
                    writer.writerow({col: row.get(col, '') for col in cols})

print(f"Combined summary written to {output_file}")