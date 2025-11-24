import json
from fine_tune import create_training_data

def show_one_example():
    """Show just one example from the training data."""
    try:
        # Get training data
        training_data = create_training_data("merged_vulnerabilities.json")
        
        if training_data:
            example = training_data[300]
            print(f"\n{'='*80}")
            print(f"ONE EXAMPLE FROM TRAINING DATA")
            print(f"{'='*80}")
            print(f"\nINPUT:")
            print(f"{example['input']}")
            print(f"\n{'='*80}")
            print(f"EXPECTED OUTPUT:")
            print(f"{example['output']}")
            print(f"{'='*80}")
        else:
            print("No training data found!")
            
    except FileNotFoundError:
        print("Error: merged_vulnerabilities.json not found!")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    show_one_example() 