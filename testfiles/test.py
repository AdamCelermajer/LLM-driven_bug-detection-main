from langchain.text_splitter import RecursiveCharacterTextSplitter, Language

def read_raw_code(file_path):
    try:
        with open(file_path, 'r') as file:
            return file.read()
    except FileNotFoundError:
        return None

def read_code_as_lines(file_path):
    try:
        with open(file_path, 'r') as file:
            return file.readlines()
    except FileNotFoundError:
        return []

def add_line_numbers_to_chunks(chunks, original_lines):
    numbered_chunks = []
    current_pos = 0

    for chunk in chunks:
        chunk_len = len(chunk)
        start_pos = current_pos
        end_pos = start_pos + chunk_len

        char_count = 0
        start_line = 0
        end_line = 0
        for i, line in enumerate(original_lines):
            char_count += len(line)
            if char_count > start_pos and start_line == 0:
                start_line = i + 1
            if char_count >= end_pos:
                end_line = i + 1
                break
        if end_line == 0:
            end_line = len(original_lines)

        chunk_lines = chunk.split('\n')
        numbered_chunk_lines = [
            f"{start_line + i}: {line.rstrip()}" for i, line in enumerate(chunk_lines)
            if line.rstrip()
        ]
        numbered_chunk = '\n'.join(numbered_chunk_lines)

        numbered_chunks.append({
            "text": numbered_chunk,
            "start_line": start_line,
            "end_line": end_line
        })

        current_pos = end_pos

    return numbered_chunks

# File path
file_path = "notes.cpp"

# Read raw code and lines
raw_code = read_raw_code(file_path)
original_lines = read_code_as_lines(file_path)

if raw_code:
    try:
        # Use language-specific splitter for C++
        splitter = RecursiveCharacterTextSplitter.from_language(
            language=Language.CPP,
            chunk_size=500,
            chunk_overlap=50
        )
    except (AttributeError, ValueError):
        print("C++ language splitting not supported. Using generic splitter.")
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50,
            separators=["\n\n", "\n", "}", ";", " "],
            keep_separator=True
        )
    # Split the code
    chunks = splitter.split_text(raw_code)
    # Add line numbers to chunks
    numbered_chunks = add_line_numbers_to_chunks(chunks, original_lines)
    # Print results
    for i, chunk_data in enumerate(numbered_chunks):
        print(f"Chunk {i+1} (Lines {chunk_data['start_line']}-{chunk_data['end_line']}):\n{chunk_data['text']}\n{'-'*50}")
else:
    print("File not found.")
