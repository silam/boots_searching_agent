
from dataclasses import dataclass, field
import time #dataclass and field come from the built-in dataclasses module. They help you create classes that store data without writing repetitive code.
from app.core.config import Settings
import json
import re

class LLMClient:
    def __init__(self, settings: Settings):
        self.settings = settings    
        self.model = settings.llm_model
        self.client = None
        if settings.anthropic_api_key:
            from anthropic import Anthropic
            self.client = Anthropic(api_key=settings.anthropic_api_key,
                                    timeout=settings.llm_timeout_s, max_retries=2)

    @property
    def available(self) -> bool:
        return self.client is not None

    def complete(self, system: str, user: str, usage: LLMUsage, max_tokens: int | None = None) -> str | None:
        t0 = time.perf_counter()
        if not self.client:
            return None
        try:
            resp = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens or self.settings.llm_max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
        except Exception as e:  # network, rate limit, bad key ... never crash the search
            usage.errors.append(type(e).__name__)
            return None
        finally:
            usage.latency_ms += (time.perf_counter() - t0) * 1000
        usage.calls += 1
        usage.input_tokens += resp.usage.input_tokens
        usage.output_tokens += resp.usage.output_tokens
        usage.cost_usd += (resp.usage.input_tokens * self.settings.llm_input_cost_per_mtok
                           + resp.usage.output_tokens * self.settings.llm_output_cost_per_mtok) / 1e6
        
        print(f"####### LLM usage response: {usage}")
        return "".join(block.text for block in resp.content if block.type == "text")

    # Completes the user input and attempts to parse the response as JSON. 
    # Returns a dictionary if successful, None otherwise.
    def complete_json(self, system: str, user: str, usage: LLMUsage) -> dict | None:
        # Attempt to complete the user input and parse it as JSON.
        # Call the complete method to get the LLM's response as text.
        # Get the LLM's response as text.
        # If the response is empty, return None.
        text = self.complete(system, user, usage, max_tokens=3000)

        # print(f"LLM response text: {text}")
        # print(f"LLM usage before parsing JSON: {usage}")
        if not text:
            return None

        # Extract the first JSON object from the LLM response text.
        match = re.search(r"\{.*\}", text, re.S)  
        try:
            return json.loads(match.group()) if match else None
        except json.JSONDecodeError:
            usage.errors.append("JSONDecodeError")
            return None

            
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
         