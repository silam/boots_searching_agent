
from dataclasses import dataclass, field #dataclass and field come from the built-in dataclasses module. They help you create classes that store data without writing repetitive code.
from app.core.config import Settings


class LLMClient:
    def __init__(self, settings: Settings):
        self.settings = settings    
        self.model = settings.llm_model

# LLM client and usage tracking classes
# dataclass for tracking LLM usage statistics
# 
@dataclass
class LLMUsage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    errors: list[str] = field(default_factory=list)
         