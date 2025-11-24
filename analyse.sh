#!/bin/bash

# Function to display help
show_help() {
    echo "Usage: $0 <file_to_scan>"
    echo ""
    echo "Parameters:"
    echo "  file_to_scan    Path to the C/C++ file to analyze for vulnerabilities"
    echo ""
    echo "Options:"
    echo "  --help         Show this help message"
    echo ""
    echo "Example:"
    echo "  $0 library.c"
    echo "  $0 /path/to/your/file.cpp"
}

# Check if no parameters provided or --help is used
if [ $# -eq 0 ] || [ "$1" = "--help" ]; then
    show_help
    exit 0
fi

file_to_scan=$(readlink -f "$1")
name_of_file=$(basename $file_to_scan)
cd $(dirname $0)
docker build -t vuln-detector . 
docker run -it --gpus all  --rm -v "${file_to_scan}":/workspace/${name_of_file} vuln-detector /workspace/${name_of_file}