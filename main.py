import argparse
from read_file import read_code_file_with_lines
from llm_interface import analyze_code

def main():
    import sys
    
    if len(sys.argv) != 2:
        print("🔍 C/C++ Vulnerability Detector")
        print("=" * 40)
        print("Usage: python main.py <file_path>")
        print("Example: python main.py library.c")
        print("=" * 40)
        return
    
    file_path = sys.argv[1]
    
    try:
        chunks = read_code_file_with_lines(file_path)
        if not chunks:
            print("Error: Could not read the file.")
            return

        print("🔍 Analyzing code for security vulnerabilities...")
        print("=" * 60)
        
        vulnerabilities = analyze_code(chunks)
        
        if vulnerabilities:
            for result in vulnerabilities:
                print(result)
        else:
            print("No vulnerabilities found.")
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    main()