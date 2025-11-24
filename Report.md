# C/C++ Vulnerability Detector - Development Report

## Project Overview

This is an LLM-driven tool designed to find security vulnerabilities in C/C++ code. The goal was to create a practical, offline solution that could detect common security issues using AI-powered static analysis.

### Project Goals

Build a CLI tool that:

- Takes C/C++ files as input (including large files)
- Outputs a structured report of security vulnerabilities with line numbers
- Runs completely offline using local LLM models
- Provides fix suggestions for identified vulnerabilities
- Includes Docker containerization for easy deployment
- Offers GPU acceleration for reasonable inference times

## Development Process & Decision Making

### Phase 1: Choosing the Approach

#### Researching Existing Solutions

I started by exploring what was already available:

- Investigated existing static analysis tools like cppcheck, clang-tidy
- Looked at open-source vulnerability detection tools
- Researched how others were using LLMs for code analysis (arxiv.org/abs/2403.18624, https://arxiv.org/abs/2408.09078)

I had two main options:

**Option 1: Use existing tools + LLM for presentation**

- Pros: Leverage proven tools, faster execution, assured results
- Cons: Limited tool availability, less control over output
- **Decision**: ❌ Rejected

**Option 2: Pure LLM detection**

- Pros: Full control, extensible, customizable output
- Cons: Higher computational cost, potential false positives
- **Decision**: ✅ Chosen

**Why I chose Option 2**:

- Free static analysis tools weren't comprehensive enough for vulnerability detection
- Wanted full control over the detection logic and output format
- Could improve the LLM over time with fine-tuning
- More interesting technical challenge

#### Selecting the Right Model

Model selection was crucial for balancing accuracy and performance:

1. **Initial Choice**: Gemma3:1B

| Model     | Size | Speed    | Accuracy    | Decision                               |
| --------- | ---- | -------- | ----------- | -------------------------------------- |
| Gemma3:1B | 1B   | Fast     | Low         | ❌ Started here, but accuracy was poor |
| Phi-4     | 4B   | Moderate | Much better | ✅ Final choice for better results     |

**What happened**:

1. **Started with Gemma3:1B**: Fast but produced too many false positives
2. **Switched to Phi-4**: Much better accuracy at acceptable speed
3. **Used Ollama**: For easy local deployment with GPU support

The 1B model was simply too small for complex security analysis. Phi-4 provided the sweet spot between accuracy and practical performance.

### Phase 2: Designing the Architecture

#### Design Goals

The architecture needed to be:

- **Modular**: Easy to develop and maintain separate components
- **Fast**: Handle large files without crashing or excessive wait times
- **Flexible**: Adaptable for future improvements
- **Simple**: One-command execution for users
- **Reliable**: Graceful error handling

#### Key Components

1. **File Processing (`read_file.py`)**

   - **Purpose**: Read files, split into chunks, track line numbers
   - **Challenge**: Maintaining accurate line numbers across chunks
   - **Solution**: Built a character-position-to-line-number mapping system
   - **Why it matters**: Users need exact line numbers for vulnerabilities

2. **LLM Interface (`llm_interface.py`)**

   - **Purpose**: Communicate with AI model and format responses
   - **Challenge**: Getting consistent, accurate JSON output
   - **Solution**: Careful prompt engineering with Phi-4
   - **Output**: Structured JSON with vulnerability details and fixes

3. **Main Orchestration (`main.py`)**

   - **Purpose**: Coordinate file reading, AI analysis, output formatting
   - **Design**: Simple entry point with error handling
   - **Why it's good**: Clean user interface regardless of errors

4. **Shell Wrapper (`analyse.sh`)**
   - **Purpose**: Provide simple CLI interface and Docker automation
   - **Design**: Single command handles everything
   - **Why it's good**: Users run `./analyse.sh file.c` and get results

### Phase 3: Technical Challenges and Solutions

#### Challenge 1: Chunking and Managing Large Files

**The Problem**:

- Large files exceeded the model's context token limit
- Needed to split into chunks without losing context
- Simple splitting broke line numbers and split mid-function
- Sequential numbering didn't work with intelligent text splitting

**The Solution**:

- Used LangChain's recursive text splitter for C/C++ code
- Built character-position-based line number calculation
- Ensured chunks split at logical boundaries (functions, statements)
- Maintained accurate absolute line numbers across all chunks

**Testing**: Validated with various file sizes to confirm line number accuracy

#### Challenge 2: Model Performance

**The Problem**:

- 1B model produced too many false positives
- Needed to balance speed with accuracy
- Initial results were not production-ready

**Attempts**:

| Attempt | Approach                     | Result                                       | Outcome            |
| ------- | ---------------------------- | -------------------------------------------- | ------------------ |
| 1       | Fine-tuned on FormAI dataset | Loss dropped to 0.51, but accuracy still low | ❌ Insufficient    |
| 2       | Better prompt engineering    | Improved but still too many false positives  | ⚠️ Partial success |
| 3       | Switched to Phi-4            | Significantly better accuracy                | ✅ Success         |

**Final Solution**: Phi-4 with optimized prompts

- **Benefit**: Much better accuracy
- **Trade-off**: Slower than 1B model, but acceptable for security analysis

#### Challenge 3: Finding Quality Training Data

**The Problem**:

- Most datasets were too broad or poorly curated
- Datasets like PrimeVul, BigVul, and Juliet were hard to use
- Needed clean, well-annotated vulnerability data
- Bad training data leads to bad model performance

**Investigation**:

- Evaluated multiple vulnerability datasets
- Analyzed annotation quality and consistency
- Explored synthetic data generation approaches

**Final Choice**: FormAI Synthetic Dataset

- **Advantages**: Clean structure, well-annotated, multiple vulnerabilities per file
- **Format**: JSON with precise vulnerability-to-line mappings
- **Benefits**: Consistent annotations suitable for training/evaluation

### Phase 4: Model Fine-Tuning Experiment

#### Preparing Training Data

The FormAI dataset provided structured vulnerability information:

```json
{
  "filename": "FormAI_14519.c",
  "vulnerable": true,
  "code_source": "...",
  "vulnerabilities": {
    "28": "buffer overflow on scanf",
    "26": "buffer overflow on scanf"
  }
}
```

**Data Preparation Steps**:

1. Cleaned and standardized JSON format
2. Validated vulnerability-to-line mappings
3. Ensured consistency across samples
4. Manually reviewed sample quality

#### The Fine-Tuning Results

**Goal**: Improve detection accuracy through targeted training

**Setup**:

- **Model**: Attempted with 1B model (limited compute resources)
- **Dataset**: FormAI synthetic vulnerability dataset
- **Training Time**: ~1.8 hours (6514 seconds)
- **Epochs**: 3.0

**Results**:

```
{'loss': 0.5104, 'grad_norm': 0.627831220626831, 'learning_rate': 3.833865814696485e-06, 'epoch': 2.95}
{'loss': 0.5065, 'grad_norm': 0.501018226146698, 'learning_rate': 2.2364217252396165e-06, 'epoch': 2.97}
{'loss': 0.6299, 'grad_norm': 0.7726963758468628, 'learning_rate': 6.389776357827476e-07, 'epoch': 3.0}
```

**Findings**:

- **Positive**: Loss decreased to 0.51, indicating learning occurred
- **Negative**: Real-world accuracy remained poor despite lower loss
- **Conclusion**: 1B models appear too small for complex security analysis
- **Action Taken**: Abandoned fine-tuning, switched focus to Phi-4 with better prompting

### Phase 5: Docker Containerization

#### Docker Design

Created a single, comprehensive Dockerfile for easy deployment:

- **Base**: Ubuntu 24.04 with Python 3
- **Model Serving**: Ollama with Phi-4 pre-loaded
- **Analysis Tools**: All Python scripts included
- **GPU Support**: NVIDIA runtime for acceleration
- **Startup Script**: Automated Ollama startup and analysis execution

**How It Works**:

1. Sets up Ubuntu with Python and dependencies
2. Installs and configures Ollama
3. Pulls Phi-4 model during build
4. Copies analysis scripts
5. Creates startup script that launches Ollama and runs analysis

**Usage**: Single `docker run` command with file mounted as volume

## Technical Implementation Details

### Output Format

Designed for both human readability and machine parsing:

```json
{
  "severity": "high",
  "line": 15,
  "code": "scanf(\"%s\", buffer);",
  "vulnerability_type": "buffer_overflow",
  "description": "Unbounded scanf can cause buffer overflow",
  "potential_attack": "Stack-based buffer overflow leading to code execution",
  "suggested_fix": "Use scanf with width specifier: scanf(\"%99s\", buffer);"
}
```

### Processing Pipeline

1. **File Input** → `read_file.py` chunks code with accurate line numbers
2. **AI Analysis** → `llm_interface.py` queries Phi-4 via Ollama
3. **Vulnerability Output** → Structured JSON with line numbers and fixes

## Future Improvements

**Immediate Enhancements**:

- Implement multi-prompt verification strategy
- Optimize fine-tuning approach for larger models
- Expand vulnerability type coverage

**Long-term Goals**:

- Performance optimization for very large codebases
- Comprehensive evaluation metrics and benchmarking
- Automated testing framework
- Integration with CI/CD pipelines

## Conclusion

This project successfully demonstrates LLM-driven vulnerability detection for C/C++ code. While challenges like model selection and training data quality required iteration, the final solution provides a practical, offline tool for security analysis. The modular architecture allows for future improvements, and the Docker containerization makes deployment straightforward.
