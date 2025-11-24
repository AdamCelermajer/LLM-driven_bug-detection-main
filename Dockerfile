FROM ubuntu:24.04

# Prevent interactive prompts during package installation
ENV DEBIAN_FRONTEND=noninteractive

# Install system dependencies including Python
RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    python3-venv \
    gcc \
    g++ \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Ollama
RUN curl -fsSL https://ollama.ai/install.sh | sh

# Create symbolic link for python command
RUN ln -s /usr/bin/python3 /usr/bin/python

# Create directory for Ollama data
RUN mkdir -p /root/.ollama

# Start Ollama server and pull phi4 model in one RUN command
RUN ollama serve & sleep 10 && ollama pull phi4

# Set working directory
WORKDIR /workspace

# Copy requirements first for better caching
COPY requirements.txt .

# Install additional system dependencies for Python packages
RUN apt-get update && apt-get install -y \
    python3-dev \
    build-essential python3-pip \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies via APT
RUN apt-get update && apt-get install -y \
    python3-requests

RUN pip install langchain --break-system-packages

# Copy only necessary application files
COPY main.py .
COPY llm_interface.py .
COPY read_file.py .
COPY library.c .
COPY notes.cpp .

# Make the script executable
RUN chmod +x main.py

# Expose port for potential web interface (if needed later)
EXPOSE 8000

# Expose Ollama port
EXPOSE 11434

# Define volume for Ollama data
VOLUME /root/.ollama

# Create startup script
RUN echo '#!/bin/bash\n\
    # Start Ollama server\n\
    ollama serve &>/dev/null &\n\
    sleep 5\n\
    # Run the main application\n\
    python3 main.py $1' > /workspace/start.sh && chmod +x /workspace/start.sh

# Default command
ENTRYPOINT ["/workspace/start.sh"] 