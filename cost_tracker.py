"""Cost tracking for LLM API calls."""

from typing import Dict, Optional
from dataclasses import dataclass, field


# Pricing data for common LLM models (prices per 1M tokens)
# Last updated: 2026-01
MODEL_PRICING = {
    # OpenAI Models
    "gpt-4": {"input": 30.0, "output": 60.0},
    "gpt-4-turbo": {"input": 10.0, "output": 30.0},
    "gpt-4o": {"input": 5.0, "output": 15.0},
    "gpt-4o-mini": {"input": 0.15, "output": 0.6},
    "gpt-3.5-turbo": {"input": 0.5, "output": 1.5},
    
    # DeepSeek Models
    "deepseek-chat": {"input": 0.14, "output": 0.28},
    "deepseek-coder": {"input": 0.14, "output": 0.28},
    
    # Google Gemini Models
    "gemini-pro": {"input": 0.5, "output": 1.5},
    "gemini-1.5-pro": {"input": 1.25, "output": 5.0},
    "gemini-1.5-flash": {"input": 0.075, "output": 0.3},
    
    # Hugging Face is typically free or pay-per-compute-time
    # Setting a nominal $0 cost for HF models
    "meta-llama/Llama-3.2-3B-Instruct": {"input": 0.0, "output": 0.0},
    "meta-llama/Llama-3.3-70B-Instruct": {"input": 0.0, "output": 0.0},
}


@dataclass
class APICallCost:
    """Represents the cost of a single API call."""
    model: str
    input_tokens: int
    output_tokens: int
    input_cost: float
    output_cost: float
    total_cost: float
    operation: str  # "filtering" or "detailed_analysis"


@dataclass
class CostSummary:
    """Aggregated cost summary for all API calls."""
    filtering_calls: int = 0
    filtering_input_tokens: int = 0
    filtering_output_tokens: int = 0
    filtering_cost: float = 0.0
    filtering_model: str = ""
    
    detailed_calls: int = 0
    detailed_input_tokens: int = 0
    detailed_output_tokens: int = 0
    detailed_cost: float = 0.0
    detailed_model: str = ""
    
    call_details: list = field(default_factory=list)
    
    @property
    def total_calls(self) -> int:
        """Total number of API calls."""
        return self.filtering_calls + self.detailed_calls
    
    @property
    def total_input_tokens(self) -> int:
        """Total input tokens across all calls."""
        return self.filtering_input_tokens + self.detailed_input_tokens
    
    @property
    def total_output_tokens(self) -> int:
        """Total output tokens across all calls."""
        return self.filtering_output_tokens + self.detailed_output_tokens
    
    @property
    def total_tokens(self) -> int:
        """Total tokens (input + output) across all calls."""
        return self.total_input_tokens + self.total_output_tokens
    
    @property
    def total_cost(self) -> float:
        """Total cost across all API calls."""
        return self.filtering_cost + self.detailed_cost
    
    def add_call(self, call_cost: APICallCost):
        """Add a single API call to the summary."""
        self.call_details.append(call_cost)
        
        if call_cost.operation == "filtering":
            self.filtering_calls += 1
            self.filtering_input_tokens += call_cost.input_tokens
            self.filtering_output_tokens += call_cost.output_tokens
            self.filtering_cost += call_cost.total_cost
            if not self.filtering_model:
                self.filtering_model = call_cost.model
        else:  # detailed_analysis
            self.detailed_calls += 1
            self.detailed_input_tokens += call_cost.input_tokens
            self.detailed_output_tokens += call_cost.output_tokens
            self.detailed_cost += call_cost.total_cost
            if not self.detailed_model:
                self.detailed_model = call_cost.model
    
    def format_summary(self) -> str:
        """Format the cost summary as a readable string."""
        lines = []
        lines.append("\n" + "=" * 60)
        lines.append("💰 API COST SUMMARY")
        lines.append("=" * 60)
        
        if self.filtering_calls > 0:
            lines.append(f"\n📊 Filtering LLM ({self.filtering_model}):")
            lines.append(f"   Calls: {self.filtering_calls}")
            lines.append(f"   Tokens: {self.filtering_input_tokens:,} input + {self.filtering_output_tokens:,} output = {self.filtering_input_tokens + self.filtering_output_tokens:,} total")
            lines.append(f"   Cost: ${self.filtering_cost:.4f}")
        
        if self.detailed_calls > 0:
            lines.append(f"\n🔬 Detailed Analysis LLM ({self.detailed_model}):")
            lines.append(f"   Calls: {self.detailed_calls}")
            lines.append(f"   Tokens: {self.detailed_input_tokens:,} input + {self.detailed_output_tokens:,} output = {self.detailed_input_tokens + self.detailed_output_tokens:,} total")
            lines.append(f"   Cost: ${self.detailed_cost:.4f}")
        
        lines.append(f"\n📈 Total:")
        lines.append(f"   Calls: {self.total_calls}")
        lines.append(f"   Tokens: {self.total_input_tokens:,} input + {self.total_output_tokens:,} output = {self.total_tokens:,} total")
        lines.append(f"   Cost: ${self.total_cost:.4f}")
        
        lines.append("=" * 60)
        
        return "\n".join(lines)


def calculate_cost(
    model: str,
    input_tokens: int,
    output_tokens: int,
    operation: str = "filtering"
) -> APICallCost:
    """
    Calculate the cost of an API call based on token usage.
    
    Args:
        model: Model name (e.g., "gpt-4", "gpt-3.5-turbo")
        input_tokens: Number of input tokens
        output_tokens: Number of output tokens
        operation: Type of operation ("filtering" or "detailed_analysis")
    
    Returns:
        APICallCost object with cost breakdown
    """
    # Get pricing for the model (default to $0 if not found)
    pricing = MODEL_PRICING.get(model, {"input": 0.0, "output": 0.0})
    
    # Calculate costs (pricing is per 1M tokens)
    input_cost = (input_tokens / 1_000_000) * pricing["input"]
    output_cost = (output_tokens / 1_000_000) * pricing["output"]
    total_cost = input_cost + output_cost
    
    return APICallCost(
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        input_cost=input_cost,
        output_cost=output_cost,
        total_cost=total_cost,
        operation=operation
    )


def get_model_pricing_info(model: str) -> Optional[Dict[str, float]]:
    """
    Get pricing information for a model.
    
    Args:
        model: Model name
    
    Returns:
        Dictionary with input and output pricing, or None if not found
    """
    return MODEL_PRICING.get(model)
