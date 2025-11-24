import requests
import json
import os

# Ollama server configuration
OLLAMA_HOST = os.getenv('OLLAMA_HOST', 'localhost')
OLLAMA_PORT = os.getenv('OLLAMA_PORT', '11434')
OLLAMA_URL = f"http://{OLLAMA_HOST}:{OLLAMA_PORT}/api/generate"

def analyze_code(chunks):
    all_vulnerabilities = []

    for i, chunk in enumerate(chunks):
        print(f"Processing chunk {i+1} of {len(chunks)} (lines {chunk['start_line']}-{chunk['end_line']})")
        
        prompt = (
            f"Find C/C++ security vulnerabilities: buffer overflow, integer overflow, use-after-free, format string you are sure about. \n"
            f"dont add anything else just Return a JSON array only:\n"
            f"[{{\"vulnerability_type\": \"type\", \"line_number\": <line>, \"code_snippet\": \"line\", \"description\": \"brief\"}}]\n\n"
            f"Code:\n{chunk['text']}\n\n"
            f"JSON:"
        )
        
        # Prepare request payload for Ollama
        payload = {
            "model": "phi4",  
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_ctx": 10240,
                "temperature": 0.1,
                "num_gpu": 1,
            }
        }
        
        try:
            response = requests.post(OLLAMA_URL, json=payload, timeout=120)
            response.raise_for_status()
            
            response_data = response.json()
            response_text = response_data['response']
            
            # Extract JSON from response (handle markdown code blocks)
            json_part = response_text.strip()
            
            # Extract JSON array from response
            json_start = json_part.find('[')
            json_end = json_part.rfind(']') + 1
            if json_start != -1 and json_end > json_start:
                json_part = json_part[json_start:json_end]
            else:
                print(f"No JSON array found in response for chunk {i+1}")
                continue
                    
            try:
                chunk_vulnerabilities = json.loads(json_part)
                print(f"Found {len(chunk_vulnerabilities)} vulnerabilities in chunk {i+1}")
                all_vulnerabilities.extend(chunk_vulnerabilities)
            except json.JSONDecodeError:
                print(f"Error parsing JSON for chunk {i+1}: {json_part}")
                
        except requests.exceptions.RequestException as e:
            print(f"Error connecting to Ollama: {e}")
        except json.JSONDecodeError as e:
            print(f"Error parsing response: {e}")

    return all_vulnerabilities