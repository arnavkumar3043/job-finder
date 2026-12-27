from pathlib import Path
import torch
import torch.nn.functional as F
from transformers import AutoTokenizer, AutoModel
from markdownify import markdownify as md
import re

class VectorEmbedder:
    def __init__(self):
        self.model_name = "BAAI/bge-base-en-v1.5"
        
        # 1. Locate the absolute directory containing this specific script file
        script_dir = Path(__file__).resolve().parent
        
        # 2. Define the local model directory inside that script folder
        self.local_dir = script_dir / "local_models" / "bge-base-classifier"
        
        # 3. Check if directory exists and is populated (pathlib handles directory checks and creation cleanly)
        if self.local_dir.exists() and any(self.local_dir.iterdir()):
            print(f"Loading embedding system locally from script directory: '{self.local_dir}'...")
            # We convert the Path object to a string since HuggingFace prefers string paths
            self.tokenizer = AutoTokenizer.from_pretrained(str(self.local_dir))
            self.model = AutoModel.from_pretrained(str(self.local_dir))
        else:
            print(f"Local files not found. Downloading {self.model_name} to script directory...")
            self.local_dir.mkdir(parents=True, exist_ok=True)
            
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.model = AutoModel.from_pretrained(self.model_name)
            
            # Save right into our absolute script subfolder
            self.tokenizer.save_pretrained(str(self.local_dir))
            self.model.save_pretrained(str(self.local_dir))
            print("Successfully saved model and tokenizer locally!")
        self.model.eval()
    def text_to_embedding(self, text):
        # Handle list input by wrapping single strings. Removed prompt input
        if isinstance(text, str):
            texts = [text]
        else:
            texts = text
                
        encoded_input = self.tokenizer(texts, padding=True, truncation=True, return_tensors='pt')
        
        with torch.no_grad():
            model_output = self.model(**encoded_input)
        
        # Extract embeddings (usually the CLS token or mean pooling)
        # Assumes shape [batch_size, sequence_length, hidden_dim]
        embedding = model_output[0][:, 0]
        
        # Normalize across the hidden dimension
        normalized_embeddings = F.normalize(embedding, p=2, dim=1) #makes norm of all vectors

        if isinstance(text, str):
            return normalized_embeddings.squeeze()
        return normalized_embeddings   

if __name__=="__main__":
    x=VectorEmbedder()