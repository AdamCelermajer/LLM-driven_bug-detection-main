# Development Notes & Thought Process

## Initial Planning

Before thinking about the architecture, I needed to decide on the fundamental approach:

**Key Decision**: Should the tool use existing static analyzers with LLM for presentation, or should the LLM do the actual detection?

After checking resources on the internet for free tools (cppcheck, clang analysis), the static analysis tools didn't yield great results for comprehensive vulnerability detection. So I decided to go with the LLM finding the errors directly.

## Early Research & Datasets

I wanted to find data and test cases to evaluate the tool and potentially use for optimization. Found several options:

- **Juliet Test Suite**: https://samate.nist.gov/SARD/test-suites/112
  - In retrospect, it wasn't ideal for this use case

## Architecture Decisions

### Model Selection

**Initial constraint**: Inference time on very large models would be too long and hard to work with

**First choice**: Gemma3:1B

- Fast inference
- Max tokens: 32k
- Problem: Needed a way to process large files

### Architecture Plan

Started with a modular architecture that could be improved upon:

- Save the model locally
- Use simple prompts with chunks of code

## Enhanced Line Numbering System

### The Problem

The original `read_file.py` had a simple line numbering system that just added sequential numbers to each line. This approach didn't work well with text chunking because:

1. When code is split into chunks, line numbers become inaccurate
2. Simple approach didn't preserve relationship between chunks and original positions
3. No support for language-specific text splitting

The line numbers were important so the LLM would know exactly which line has the problem.

### The Solution

I wanted to use LangChain's code-aware recursive splitter, but it didn't support line numbering natively. So I added line numbering post-split.

**Algorithm:**

1. Calculate character positions for each chunk
2. Map character positions to line numbers by counting characters
3. Generate accurate line numbers for each chunk
4. Return structured data with text, start_line, and end_line

This way we can read chunks with proper line numbers, and we get logical chunk boundaries from LangChain.

## Major Problems Encountered

### Problem 1: False Positives

**Issue**: We had a lot of false positives - flagging things that aren't real security issues. Needed to make results better without giving more context to the LLM.

**Root cause**: Using a 1B LLM, so high false positive rate was understandable.

**UPDATE**: The 1B model was too unreliable - too many false positives and poor accuracy. Needed a better model.

**Solution**: Used LM Studio to run Phi-4 with partial GPU offloading. Performance was way better!

### Problem 2: Static Analyzer Consideration

I considered using static analyzers as the real detection engine and making the LLM just present the answers. Tried clang and cppcheck, but they didn't yield good results. Decided to keep with pure LLM approach.

### Problem 3: Better Training Data

Now needed to think of ways to improve performance. Decided to work on evaluation and maybe fine-tuning.

**Issue with existing datasets**: Juliet was almost unusable - had lots of flagged code but not enough clean code without vulnerabilities.

Research papers also showed a lot of problems with false positives in this domain in general, where classification is more common than line-specific problem detection.

**New dataset discovery**: Found FormAI, a synthetic dataset!

The new dataset is quite nice - each file has multiple rows for each problem, so I made a quick script to merge them:

```json
{
  "filename": "FormAI_14519.c",
  "vulnerable": true,
  "code_source": "....",
  "vulnerabilities": {
    "28": "buffer overflow on scanf",
    "26": "buffer overflow on scanf"
  }
}
```

Perfect format for training!

## Fine-Tuning Attempt

In the fine-tune script, I manually curated the dataset to have proper prompt + desired output pairs.

### Training Data Example

**INPUT:**

```
Analyze this C/C++ code for security vulnerabilities. Look for: buffer overflow, integer overflow, use-after-free, format string bugs.

Code:
[... C code with potential vulnerabilities ...]

Return the vulnerabilities in JSON format:
```

**EXPECTED OUTPUT:**

```json
{
  "vulnerable": true,
  "vulnerabilities": {
    "17": "arithmetic overflow on floating-point ieee_div",
    "16": "arithmetic overflow on mul",
    "15": "arithmetic overflow on sub",
    "14": "arithmetic overflow on add",
    "12": "buffer overflow on scanf",
    "9": "buffer overflow on scanf"
  }
}
```

### Training Results

The training completed after about 1.8 hours:

```
{'loss': 0.5104, 'grad_norm': 0.627831220626831, 'learning_rate': 3.833865814696485e-06, 'epoch': 2.95}
{'loss': 0.5065, 'grad_norm': 0.501018226146698, 'learning_rate': 2.2364217252396165e-06, 'epoch': 2.97}
{'loss': 0.6299, 'grad_norm': 0.7726963758468628, 'learning_rate': 6.389776357827476e-07, 'epoch': 3.0}
{'train_runtime': 6514.7073, 'train_samples_per_second': 0.391, 'train_steps_per_second': 0.098, 'train_loss': 0.6052341251253331, 'epoch': 3.0}
```

**Result**: The results were unsatisfactory. Probably because it's a 1B model - didn't have the resources for fine-tuning Phi-4.

**Decision**: Staying with Phi-4 without fine-tuning.

## Docker Packaging

To wrap it all up, packaged everything in a nice Docker setup:

- Ollama running Phi-4
- CLI tool ready to analyze files
- Single command execution with `./analyse.sh`

## Summary: Three Main Challenges

1. **Performance on 1B model** - Solved by switching to Phi-4
2. **Chunking large files** - Solved with LangChain + custom line numbering
3. **Training data quality** - Found FormAI synthetic dataset
