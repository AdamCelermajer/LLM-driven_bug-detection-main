from langchain.text_splitter import RecursiveCharacterTextSplitter, Language
import os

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

def get_file_extension(file_path):
    """Extract file extension and determine if it's C or CPP"""
    _, ext = os.path.splitext(file_path)
    ext = ext.lower()
    if ext in ['.c', '.cpp']:
        return ext
    return None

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

def read_code_file_with_lines(file_path):
    file_ext = get_file_extension(file_path)
    if not file_ext:
        return None
    
    raw_code = read_raw_code(file_path)
    original_lines = read_code_as_lines(file_path)

    if not raw_code:
        return None

    language2 = Language.CPP if file_ext == '.cpp' else Language.C
    try:
        splitter = RecursiveCharacterTextSplitter.from_language(
            language=language2,
            chunk_size=7000,
            chunk_overlap=100
        )
    except (AttributeError, ValueError):
        # Fallback to generic splitter
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=50,
            separators=["\n\n", "\n", "}", ";", " "],
            keep_separator=True
        )
    
    chunks = splitter.split_text(raw_code)
    numbered_chunks = add_line_numbers_to_chunks(chunks, original_lines)
    
    return numbered_chunks