
    

from app.core.config import Settings


class LLMClient:
    def __init__(self, settings: Settings):
        self.settings = settings    
        self.model = settings.llm_model

         