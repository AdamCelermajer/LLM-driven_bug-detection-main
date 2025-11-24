import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel

def load_base_model(base_model_path="models/gemma-3-1b-it"):
    """Load the base model without any fine-tuning."""
    print(f"Loading base model from {base_model_path}...")
    
    # Load tokenizer
    tokenizer = AutoTokenizer.from_pretrained(base_model_path)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    
    from transformers import BitsAndBytesConfig
    # Setup 4-bit quantization config
    quantization_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True,
        bnb_4bit_quant_type="nf4"
    )
    
    # Load base model with 4-bit quantization
    base_model = AutoModelForCausalLM.from_pretrained(
        base_model_path,
        torch_dtype=torch.float16,
        device_map="auto",
        trust_remote_code=True,
        quantization_config=quantization_config,
        attn_implementation="eager"
    )
    
    print("Base model loaded successfully!")
    return base_model, tokenizer

def load_finetuned_model(base_model_path="models/gemma-3-1b-it", adapter_path="finetuned_model"):
    """Load the base model and LoRA adapter."""
    print(f"Loading fine-tuned model from {adapter_path}...")
    
    # Load tokenizer
    tokenizer = AutoTokenizer.from_pretrained(base_model_path)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    
    from transformers import BitsAndBytesConfig
    # Setup 4-bit quantization config
    quantization_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True,
        bnb_4bit_quant_type="nf4"
    )
    
    # Load base model with 4-bit quantization
    base_model = AutoModelForCausalLM.from_pretrained(
        base_model_path,
        torch_dtype=torch.float16,
        device_map="auto",
        trust_remote_code=True,
        quantization_config=quantization_config,
        attn_implementation="eager"
    )
    
    # Load and merge LoRA adapter
    model = PeftModel.from_pretrained(base_model, adapter_path)
    
    print("Fine-tuned model loaded successfully!")
    return model, tokenizer

def ask_prompt(model, tokenizer, code_text):
    """Ask the model to analyze code for vulnerabilities."""
    # Create prompt
    prompt = (
        f"Analyze this C/C++ code for security vulnerabilities. Look for: buffer overflow, integer overflow, use-after-free, format string bugs.\n\n"
        f"Code:\n{code_text}\n\n"
        f"List any vulnerabilities found with their line numbers:"
    )
    
    # Tokenize the prompt
    inputs = tokenizer(
        prompt,
        return_tensors="pt",
        truncation=True,
        max_length=8000
    )
    
    # Move inputs to the same device as the model
    inputs = {k: v.to(model.device) for k, v in inputs.items()}
    
    # Generate response
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=500,
            temperature=0.1,
            do_sample=True,
            pad_token_id=tokenizer.eos_token_id,
            eos_token_id=tokenizer.eos_token_id
        )
    
    # Decode the response
    response_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
    generated_text = response_text[len(prompt):].strip()
    
    return generated_text

def main():
    # Configuration
    base_model_path = "models/gemma-3-1b-it"
    adapter_path = "finetuned_model"
    
    # Load both models
    print("Loading models...")
    base_model, base_tokenizer = load_base_model(base_model_path)
    finetuned_model, finetuned_tokenizer = load_finetuned_model(base_model_path, adapter_path)
    
    # Test with sample code
    sample_code = """
#include <stdio.h>
#include <string.h>

int main() {
    char buffer[10];
    char input[20];
    
    printf("Enter a string: ");
    gets(input);  
    
    strcpy(buffer, input);  
    
    int x = 2147483647;
    x = x + 1;  
    
    char* ptr = malloc(10);
    free(ptr);
    *ptr = 'A'; 
    
    printf("Value: %s", buffer);
    return 0;
}
"""
    
    print("Testing with sample code...")
    print("=" * 50)
    print(sample_code)
    print("=" * 50)
    
    # Test base model
    print("\n" + "=" * 50)
    print("BASE GEMMA-3 MODEL RESULTS:")
    print("=" * 50)
    base_response = ask_prompt(base_model, base_tokenizer, sample_code)
    print(base_response)
    
    # Test fine-tuned model
    print("\n" + "=" * 50)
    print("FINE-TUNED MODEL RESULTS:")
    print("=" * 50)
    finetuned_response = ask_prompt(finetuned_model, finetuned_tokenizer, sample_code)
    print(finetuned_response)
    
    # Interactive mode
    print("\n" + "=" * 50)
    print("Interactive mode - Enter C/C++ code (type 'quit' to exit):")
    print("=" * 50)
    
    while True:
        print("\nEnter code:")
        code_lines = []
        while True:
            line = input()
            if line.strip() == "quit":
                return
            if line.strip() == "analyze":
                break
            code_lines.append(line)
        
        if code_lines:
            code_text = "\n".join(code_lines)
            
            print("\n" + "=" * 50)
            print("BASE GEMMA-3 MODEL RESULTS:")
            print("=" * 50)
            base_response = ask_prompt(base_model, base_tokenizer, code_text)
            print(base_response)
            
            print("\n" + "=" * 50)
            print("FINE-TUNED MODEL RESULTS:")
            print("=" * 50)
            finetuned_response = ask_prompt(finetuned_model, finetuned_tokenizer, code_text)
            print(finetuned_response)

if __name__ == "__main__":
    main() 