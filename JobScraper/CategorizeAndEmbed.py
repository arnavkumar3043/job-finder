from util.dbmanager import get_pool, close_pool
from MLModels.VectorEmbedder import VectorEmbedder
import torch
import numpy
from util.dbmanager import get_db_connection
import asyncio
import emoji

def remove_emojis(text):
    return emoji.replace_emoji(text, replace='')

class CategorizeAndEmbed(VectorEmbedder):
    """
    Future plan: use local LLM to do all classification run for a day so we get lots of training data.
    Then train ML model on top of vector embedder.
    """
    def __init__(self):
        super().__init__()
        self.category_embeddings = None
        self.seniority_embedding = None
    async def initialize(self):
        async with get_db_connection() as conn:
            self.category_embeddings=await conn.fetch("""
            Select embedding
            From job_categories
            Order by id ASC
                    """
                    )
            self.seniority_embeddings=await conn.fetch("""
                Select embedding
                From seniority_categories
                Order by id ASC
                        """
                        )
        
        self.category_embeddings =[row[0] for row in self.category_embeddings]
        self.category_embeddings = torch.tensor(numpy.array(self.category_embeddings))

        self.seniority_embeddings =[row[0] for row in self.seniority_embeddings]
        self.seniority_embeddings = torch.tensor(numpy.array(self.seniority_embeddings))

    async def categorize_and_embed(self,title,requirements):
        description_text=f"job title={title} requirements={remove_emojis(requirements)}"
        description_embedding=self.text_to_embedding(description_text)
        scores=torch.matmul(description_embedding,self.category_embeddings.T)
        category_id=torch.argmax(scores)+1
        seniority_id=torch.argmax(torch.matmul(description_embedding,self.seniority_embeddings.T))+1
        return {"category_id":category_id,"seniority_id":seniority_id,"description_embedding":description_embedding}
    
