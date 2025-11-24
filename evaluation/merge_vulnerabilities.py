import pandas as pd
import json
import os
from collections import defaultdict

def merge_vulnerabilities(input_file, output_file):
    """
    Merge multiple rows with the same filename into a single JSON structure.
    
    Expected input CSV columns:
    - Filename: name of the file
    - Line: line number where vulnerability occurs
    - Error type: type of vulnerability/error
    - Source code: source code content
    - Vulnerability type: indicates if file is vulnerable
    """
    
    print(f"Reading dataset from {input_file}...")
    
    # Read the CSV file in chunks to handle large files
    chunk_size = 10000
    merged_data = defaultdict(lambda: {
        'filename': '',
        'vulnerable': False,
        'code_source': '',
        'vulnerabilities': {}
    })
    
    # Process the CSV file in chunks
    for chunk in pd.read_csv(input_file, chunksize=chunk_size):
        print(f"Processing chunk with {len(chunk)} rows...")
        
        for _, row in chunk.iterrows():
            filename = str(row['Filename'])
            
            # Initialize if this is the first time seeing this filename
            if not merged_data[filename]['filename']:
                merged_data[filename]['filename'] = filename
                merged_data[filename]['code_source'] = str(row.get('Source code', ''))
                # Check if file is vulnerable based on Vulnerability type
                vuln_type = str(row.get('Vulnerability type', '')).lower()
                merged_data[filename]['vulnerable'] = 'vulnerable' in vuln_type and 'not vulnerable' not in vuln_type
            
            # Add vulnerability information
            line_raw = row.get('Line', 0)
            error_type = str(row.get('Error type', ''))
            
            # Handle NaN values in Line column
            if pd.isna(line_raw):
                line = 0
            else:
                line = int(line_raw)
            
            if line > 0 and error_type and error_type.strip() and error_type.lower() != 'nan':
                merged_data[filename]['vulnerabilities'][line] = error_type
    
    # Convert to list and save
    result = list(merged_data.values())
    
    print(f"Found {len(result)} unique files")
    print(f"Saving merged data to {output_file}...")
    
    # Save as JSON
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    # Also save as CSV for compatibility
    csv_output = output_file.replace('.json', '.csv')
    df_output = pd.DataFrame(result)
    df_output.to_csv(csv_output, index=False)
    
    print(f"Data saved to {output_file} and {csv_output}")
    
    # Print some statistics
    total_vulnerabilities = sum(len(item['vulnerabilities']) for item in result)
    vulnerable_files = sum(1 for item in result if item['vulnerable'])
    
    print(f"\nStatistics:")
    print(f"Total files: {len(result)}")
    print(f"Vulnerable files: {vulnerable_files}")
    print(f"Total vulnerabilities: {total_vulnerabilities}")
    
    return result

def examine_dataset_structure(input_file):
    """
    Examine the structure of the dataset to understand the columns.
    """
    print(f"Examining dataset structure from {input_file}...")
    
    # Read just the first few rows to understand structure
    df_sample = pd.read_csv(input_file, nrows=5)
    
    print("Dataset columns:")
    for col in df_sample.columns:
        print(f"  - {col}")
    
    print("\nSample data:")
    print(df_sample.head())
    
    # Count unique filenames
    unique_files = df_sample['Filename'].nunique() if 'Filename' in df_sample.columns else 0
    print(f"\nUnique filenames in sample: {unique_files}")
    
    return df_sample.columns.tolist()

if __name__ == "__main__":
    input_file = "FormAI_dataset.csv"
    output_file = "merged_vulnerabilities.json"
    
    # First, examine the dataset structure
    try:
        columns = examine_dataset_structure(input_file)
        print(f"\nDetected columns: {columns}")
        
        # Check if required columns exist
        required_columns = ['Filename']
        missing_columns = [col for col in required_columns if col not in columns]
        
        if missing_columns:
            print(f"Warning: Missing required columns: {missing_columns}")
            print("Please check your dataset structure.")
        else:
            # Proceed with merging
            merged_data = merge_vulnerabilities(input_file, output_file)
            
            # Show a sample of the merged data
            if merged_data:
                print(f"\nSample merged data:")
                sample = merged_data[0]
                print(json.dumps(sample, indent=2))
    
    except Exception as e:
        print(f"Error: {e}")
        print("Please check if the input file exists and has the correct format.") 