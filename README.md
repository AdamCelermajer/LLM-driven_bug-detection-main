# C/C++ Vulnerability Detector

An AI-powered CLI tool that analyzes C/C++ source code for security vulnerabilities using LLM-driven static analysis. Built with Microsoft's Phi-4 model running locally via Ollama, this tool provides offline vulnerability detection with detailed line-by-line analysis and fix suggestions.

## 🎯 Features

- **Local AI Analysis**: Runs completely offline using Microsoft Phi-4 model
- **Accurate Line Numbers**: Advanced chunking system maintains precise line tracking
- **Comprehensive Detection**: Identifies buffer overflows, integer overflows, use-after-free, format string bugs, and more
- **Fix Suggestions**: Provides actionable recommendations for each vulnerability
- **Docker Ready**: Fully containerized with GPU acceleration support
- **Easy to Use**: Single command analysis with structured JSON output

## 🚀 Quick Start

### Prerequisites

- Docker with GPU support (NVIDIA drivers installed)
- At least 8GB RAM and 4GB VRAM recommended

### Installation & Usage

1. **Clone and run with docker :**
   ```bash
   git clone <repository-url>
   cd vuln-detector
   ./analyse.sh path/to/your/file.c
   ```

### Example Usage

```bash
# Analyze included examples
./analyse.sh notes.cpp

# Analyze any C/C++ file
./analyse.sh /path/to/your/project/main.cpp
```

## 🏗️ Architecture

### Functional Project Structure

```
vuln-detector/
├── analyse.sh              # Docker wrapper script
├── main.py                 # Entry point
├── read_file.py           # File processing & chunking
├── llm_interface.py       # AI model communication
├── Dockerfile             # Container definition
└── requirements.txt       # Python dependencies
```

### Non-Functional Files

```
vuln-detector/
├── docker-compose.yml     # Container orchestration
├── library.c             # Example C file for testing
├── notes.cpp             # Example C++ file for testing
├── testfiles/            # Additional test cases
├── fine_tune.py          # Model fine-tuning utilities
├── evaluation/           # Evaluation and testing tools
│   ├── merge_vulnerabilities.py # Result aggregation
│   ├── show_one_example.py     # Example demonstration
│   ├── test_model.py           # Model testing framework
│   └── dataset/                # Training and evaluation datasets
└── Report.md             # Project documentation
```

### Processing Pipeline

1. **File Input** → `read_file.py` (chunks code with line numbers)
2. **AI Analysis** → `llm_interface.py` (Phi-4 model via Ollama)
3. **Vulnerability Output** → JSON format with line numbers

### Fine-Tuning

The `fine_tune.py` module enables custom model training on vulnerability datasets:

- **Purpose**: Improve detection accuracy for specific vulnerability types
- **Process**: Uses transfer learning on the base Phi-4 model
- **Datasets**: Custom vulnerability datasets in `evaluation/dataset/`
- **Output**: Fine-tuned model weights for enhanced detection

### Output Format

```json
{
  "vulnerability_type": "buffer_overflow",
  "line_number": 15,
  "code_snippet": "scanf(\"%s\", buffer);",
  "description": "Unbounded scanf can cause buffer overflow",
  "severity": "high",
  "suggested_fix": "Use scanf with width specifier: scanf(\"%99s\", buffer);"
}
```

## 📊 Technical Details

### Model Information

- **Primary Model**: Microsoft Phi-4 (4B parameters)
- **Inference**: Ollama with GPU acceleration
- **Context Window**: Up to 32k tokens with intelligent chunking

### Supported Vulnerability Types

- Buffer overflows
- Integer overflows/underflows
- Use-after-free
- Format string vulnerabilities
- Memory leaks
- Null pointer dereferences
- And more...

## 🔧 Development

For detailed information about the development process, architecture decisions, and technical challenges, see:

- **[Report.md](Report.md)**: Comprehensive development documentation
- **[thought-process.md](thought-process.md)**: Development notes and decision log

## 🤝 Contributing

Contributions are welcome! Feel free to:

- Report bugs or request features via Issues
- Submit pull requests with improvements
- Share your results and feedback

## 📝 License

This project is open source and available for educational and research purposes.

## ⚠️ Disclaimer

This tool is designed to assist in identifying potential security vulnerabilities but should not be considered a replacement for professional security audits or comprehensive static analysis tools. Always validate findings and follow security best practices.
