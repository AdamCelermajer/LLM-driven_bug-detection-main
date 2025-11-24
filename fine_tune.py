import json
import pandas as pd
import torch
from typing import Dict
from transformers import (
    AutoTokenizer, 
    AutoModelForCausalLM, 
    TrainingArguments, 
    Trainer,
    DataCollatorForLanguageModeling
)
from datasets import Dataset
import os
from tqdm import tqdm
from peft import LoraConfig, get_peft_model, TaskType, prepare_model_for_kbit_training



def create_training_data(dataset_path: str):
    """Create training data from the vulnerability dataset."""
    print(f"Loading dataset from {dataset_path}...")
    
    with open(dataset_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Use 1% of the dataset, shuffled
    import random
    random.shuffle(data)
    data = data[:int(len(data) * 0.01)]
    print(f"Using {len(data)} examples (3% of dataset)")
    
    training_data = []
    
    for item in tqdm(data, desc="Processing training data"):
        filename = item['filename']
        code_source = item['code_source']
        vulnerabilities = item['vulnerabilities']
        
        # Create the prompt
        prompt = (
            f"Analyze this C/C++ code for security vulnerabilities. Look for: buffer overflow, integer overflow, use-after-free, format string bugs.\n\n"
            f"Code:\n{code_source}\n\n"
            f"Return the vulnerabilities in JSON format:"
        )
        
        # Create the expected response as JSON
        if vulnerabilities:
            response = json.dumps({
                "vulnerable": True,
                "vulnerabilities": vulnerabilities
            }, indent=2)
        else:
            response = json.dumps({
                "vulnerable": False,
                "vulnerabilities": {}
            }, indent=2)
        
        training_data.append({
            "input": prompt,
            "output": response
        })
    
    print(f"Prepared {len(training_data)} training examples")
    return training_data

def setup_model_for_training(base_model_path="models/gemma-3-1b-it"):
    """Setup model and tokenizer for training."""
    print(f"Loading model from {base_model_path}...")
    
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
    
    model = AutoModelForCausalLM.from_pretrained(
        base_model_path,
        torch_dtype=torch.float16,
        device_map="auto",
        trust_remote_code=True,
        quantization_config=quantization_config,
        attn_implementation="eager"  # Use eager attention for Gemma3
    )
    
    model = prepare_model_for_kbit_training(model)
    
    lora_config = LoraConfig(
        r=8,
        lora_alpha=16,
        target_modules=["q_proj", "v_proj"],
        lora_dropout=0.1,
        bias="none",
        task_type=TaskType.CAUSAL_LM,
    )
    
    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()
    
    return model, tokenizer

def tokenize_function(examples, tokenizer):
    """Tokenize the input/output data for training."""
    # Combine input and output with a separator
    texts = []
    for input_text, output_text in zip(examples["input"], examples["output"]):
        # Use a clear separator between input and expected output
        combined_text = input_text + "\n\nResponse:\n" + output_text
        texts.append(combined_text)
    
    tokenized = tokenizer(
        texts,
        truncation=True,
        padding=True,  # Enable padding for batching
        max_length=10000,  # Reduced from 10k to 8k for better batching
        return_tensors=None  # Return lists, not tensors
    )
    
    # For causal LM training, labels are the same as input_ids
    # The model will learn to predict the next token in the sequence
    tokenized["labels"] = tokenized["input_ids"].copy()
    
    return tokenized

def fine_tune(dataset_path: str, output_dir: str, base_model_path="models/gemma-3-1b-it"):
    """Fine-tune the model for vulnerability detection."""
    print(f"Starting fine-tuning...")
    
    # Load and prepare training data
    training_data = create_training_data(dataset_path)
    dataset = Dataset.from_list(training_data)
    
    # Setup model and tokenizer with PEFT
    model, tokenizer = setup_model_for_training(base_model_path)
    
    # Tokenize dataset
    print("Tokenizing dataset...")
    tokenized_dataset = dataset.map(
        lambda x: tokenize_function(x, tokenizer),
        batched=True,
        remove_columns=dataset.column_names
    )
    
    # Split dataset into train and eval
    train_size = int(0.8 * len(tokenized_dataset))
    eval_size = len(tokenized_dataset) - train_size
    train_dataset, eval_dataset = torch.utils.data.random_split(
        tokenized_dataset, [train_size, eval_size]
    )
    
    # Setup training arguments
    training_args = TrainingArguments(
        output_dir=output_dir,
        num_train_epochs=2,  # Increased to 3 epochs
        per_device_train_batch_size=1,  # Reduced to 1 for memory
        per_device_eval_batch_size=1,   # Reduced to 1 for memory
        gradient_accumulation_steps=4,  # Increased to compensate for smaller batch
        warmup_steps=10,  # Reduced from 100 to 10
        learning_rate=2e-4,
        weight_decay=0.01,
        logging_dir=f"{output_dir}/logs",
        logging_steps=5,  # Reduced from 10 to 5
        save_steps=200,  # Reduced from 500 to 50
        eval_steps=1000,  # Reduced from 500 to 50
        save_strategy="steps",
        eval_strategy="steps",  # Fixed parameter name
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        fp16=True,
        dataloader_pin_memory=False,
        remove_unused_columns=False,
    )
    
    # Setup data collator
    data_collator = DataCollatorForLanguageModeling(
        tokenizer=tokenizer,
        mlm=False,
    )
    
    # Initialize trainer
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        data_collator=data_collator,
    )
    
    # Start training
    print("Starting PEFT fine-tuning...")
    trainer.train()
    
    # Save the fine-tuned model
    print(f"Saving fine-tuned model to {output_dir}...")
    trainer.save_model()
    tokenizer.save_pretrained(output_dir)
    
    print("Fine-tuning completed!")
    return output_dir

def main():
    """Main function to demonstrate usage."""
    # Configuration variables
    dataset_path = "merged_vulnerabilities.json"
    output_dir = "finetuned_model"
    base_model_path = "models/gemma-3-1b-it"
    
    # Fine-tune mode
    fine_tune(dataset_path, output_dir, base_model_path)

if __name__ == "__main__":
    main() 