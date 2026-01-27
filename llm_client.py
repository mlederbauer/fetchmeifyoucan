"""LLM client for filtering articles based on user interests."""

import json
import re
from pathlib import Path
from typing import List, Tuple, Optional

import yaml
from openai import OpenAI
from pydantic import BaseModel
from huggingface_hub import InferenceClient
from cost_tracker import calculate_cost, APICallCost


# Path to system prompt configuration
SYSTEM_PROMPT_CONFIG_PATH = Path(__file__).parent / "configs" / "system_prompt.yaml"


def _load_system_prompt_config() -> dict:
    """
    Load system prompt configuration from YAML file.

    Returns:
        Dictionary containing system prompt configuration
    """
    if SYSTEM_PROMPT_CONFIG_PATH.exists():
        with open(SYSTEM_PROMPT_CONFIG_PATH, "r") as f:
            return yaml.safe_load(f)
    return {}


def _build_filtering_prompt(
    interests_str: str,
    category_instructions: str,
    feed_name: str,
    config: dict = None
) -> str:
    """
    Build the filtering system prompt from configuration.

    Args:
        interests_str: Comma-separated user interests
        category_instructions: Category assignment instructions
        feed_name: Name of the RSS feed source
        config: Optional pre-loaded config dict

    Returns:
        Formatted system prompt string
    """
    if config is None:
        config = _load_system_prompt_config()

    filtering_config = config.get("filtering", {})
    prompt_template = filtering_config.get("system_prompt", "")
    researcher_context = filtering_config.get("researcher_context", "")

    if prompt_template:
        # Format the template with variables
        return prompt_template.format(
            researcher_context=researcher_context,
            interests=interests_str,
            category_instructions=category_instructions,
            feed_name=feed_name
        )

    # Fallback to hardcoded prompt if config not available
    return f"""You are a content filter that evaluates articles based on user interests.
User interests: {interests_str}
{category_instructions}

Determine if the article is relevant to these interests. Respond ONLY with valid JSON in this exact format:
{{"relevant": true/false, "summary": "brief summary if relevant, empty string otherwise", "categories": ["category1", "category2"], "feed_name": "{feed_name}"}}

The 'categories' field should be a list of category names that apply (can be empty if none apply).
Be strict - only mark as relevant if there's a clear connection to the stated interests."""


def _build_detailed_analysis_prompt(interests_str: str, config: dict = None) -> str:
    """
    Build the detailed analysis system prompt from configuration.

    Args:
        interests_str: Comma-separated user interests
        config: Optional pre-loaded config dict

    Returns:
        Formatted system prompt string
    """
    if config is None:
        config = _load_system_prompt_config()

    analysis_config = config.get("detailed_analysis", {})
    prompt_template = analysis_config.get("system_prompt", "")
    researcher_context = analysis_config.get("researcher_context", "")

    if prompt_template:
        return prompt_template.format(
            researcher_context=researcher_context,
            interests=interests_str
        )

    # Fallback to hardcoded prompt if config not available
    return f"""You are an expert academic reviewer creating a literature review matrix.
User interests: {interests_str}

Analyze the provided article thoroughly and provide a comprehensive literature review analysis.
Be specific and extract concrete information from the article.

Respond ONLY with valid JSON in this exact format:
{{
  "tldr": "concise summary of the article (2-3 sentences)",
  "relevance_to_interests": "explain specifically how this article relates to the user's interests",
  "contribution_type": "describe whether this is primarily theoretical, conceptual, or empirical, and explain",
  "problem_or_purpose": "what problem does this article address or what is its purpose",
  "key_findings": "main findings or results from the article",
  "methods_and_evaluations": "research methods used and how they were evaluated",
  "data_and_datasets": "datasets or data sources used, including size and characteristics if available",
  "broader_implications": "translational impact, practical applications, or broader implications of this work",
  "limitations": "limitations of the study or gaps identified"
}}

If information for a field is not available in the article, provide a brief note like "Not specified in abstract" or "Requires full text access" rather than leaving it empty."""


def _extract_json_from_response(content: str) -> str:
    """
    Extract JSON object from LLM response text.
    Handles responses wrapped in markdown code blocks.
    
    Args:
        content: LLM response text
        
    Returns:
        Extracted JSON string
    """
    # Try to extract from code blocks first
    json_match = re.search(r'```(?:json)?\s*(\{[^`]*\})\s*```', content, re.DOTALL)
    if json_match:
        return json_match.group(1).strip()
    
    # If no code block, try to find JSON object in the content
    json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', content, re.DOTALL)
    if json_match:
        return json_match.group(0).strip()
    
    return content


def _extract_token_usage(response) -> tuple:
    """
    Extract token usage from API response.
    
    Args:
        response: API response object (OpenAI or HuggingFace)
        
    Returns:
        Tuple of (input_tokens, output_tokens)
    """
    usage = getattr(response, 'usage', None)
    input_tokens = getattr(usage, 'prompt_tokens', 0) if usage else 0
    output_tokens = getattr(usage, 'completion_tokens', 0) if usage else 0
    return input_tokens, output_tokens


class ArticleRelevance(BaseModel):
    """Pydantic model for LLM response validation."""
    relevant: bool
    summary: str
    categories: List[str] = []  # List of assigned category names
    feed_name: str = ""  # Source feed name for tagging


class LiteratureReviewMatrix(BaseModel):
    """Pydantic model for detailed article analysis (literature review matrix)."""
    tldr: str
    relevance_to_interests: str
    contribution_type: str  # theoretical/conceptual/empirical
    problem_or_purpose: str
    key_findings: str
    methods_and_evaluations: str
    data_and_datasets: str
    broader_implications: str
    limitations: str


def filter_article_huggingface(
    token: str,
    model: str,
    article_title: str,
    article_abstract: str,
    user_interests: List[str],
    categories: dict = None,
    feed_name: str = ""
) -> Tuple[ArticleRelevance, Optional[APICallCost]]:
    """
    Use Hugging Face Inference API to determine if an article is relevant to user interests.
    
    Args:
        token: Hugging Face API token
        model: Hugging Face model name
        article_title: Article title
        article_abstract: Article summary/abstract
        user_interests: List of user interests
        categories: Dictionary of categories with descriptions
        feed_name: Name of the RSS feed source
        
    Returns:
        Tuple of (ArticleRelevance object, APICallCost object)
    """
    interests_str = ", ".join(user_interests)

    # Build category instructions
    category_instructions = ""
    if categories:
        category_instructions = "\n\nAvailable categories for tagging:\n"
        for cat_name, cat_info in categories.items():
            category_instructions += f"- '{cat_name}': {cat_info['description']}\n"
        category_instructions += "\nAssign a category ONLY if the article clearly matches ALL requirements in the category description. Be strict - do not assign categories based on superficial keyword matches."

    system_prompt = _build_filtering_prompt(interests_str, category_instructions, feed_name)

    user_message = f"Title: {article_title}\n\nAbstract: {article_abstract}"

    try:
        client = InferenceClient(token=token)
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ]
        
        response = client.chat_completion(
            model=model,
            messages=messages,
            temperature=0.3,
            max_tokens=500
        )
        
        content = response.choices[0].message.content
        
        # Try to extract JSON from the response
        content = _extract_json_from_response(content)
        
        data = json.loads(content)
        
        # Validate response with Pydantic
        result = ArticleRelevance(**data)
        
        # Calculate cost (Hugging Face usage info if available)
        # Note: HF Inference API may not provide usage stats; defaults to 0 tokens
        # This is acceptable as HF models are typically free (cost = $0)
        input_tokens, output_tokens = _extract_token_usage(response)
        cost = calculate_cost(model, input_tokens, output_tokens, operation="filtering")
        
        return result, cost
        
    except Exception as e:
        print(f"Error filtering article with Hugging Face: {str(e)}")
        # Return as not relevant on error
        return ArticleRelevance(relevant=False, summary="", categories=[], feed_name=feed_name), None


def filter_article(
    client: OpenAI,
    model: str,
    article_title: str,
    article_abstract: str,
    user_interests: List[str],
    categories: dict = None,
    feed_name: str = ""
) -> Tuple[ArticleRelevance, Optional[APICallCost]]:
    """
    Use LLM to determine if an article is relevant to user interests.
    
    Args:
        client: OpenAI client instance
        model: LLM model name
        article_title: Article title
        article_abstract: Article summary/abstract
        user_interests: List of user interests
        categories: Dictionary of categories with descriptions
        feed_name: Name of the RSS feed source
        
    Returns:
        Tuple of (ArticleRelevance object, APICallCost object)
    """
    interests_str = ", ".join(user_interests)

    # Build category instructions
    category_instructions = ""
    if categories:
        category_instructions = "\n\nAvailable categories for tagging:\n"
        for cat_name, cat_info in categories.items():
            category_instructions += f"- '{cat_name}': {cat_info['description']}\n"
        category_instructions += "\nAssign a category ONLY if the article clearly matches ALL requirements in the category description. Be strict - do not assign categories based on superficial keyword matches."

    system_prompt = _build_filtering_prompt(interests_str, category_instructions, feed_name)

    user_message = f"Title: {article_title}\n\nAbstract: {article_abstract}"

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            temperature=0.3,
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content
        data = json.loads(content)
        
        # Validate response with Pydantic
        result = ArticleRelevance(**data)
        
        # Calculate cost from token usage
        input_tokens, output_tokens = _extract_token_usage(response)
        cost = calculate_cost(
            model,
            input_tokens,
            output_tokens,
            operation="filtering"
        )
        
        return result, cost
        
    except Exception as e:
        print(f"Error filtering article: {str(e)}")
        # Return as not relevant on error
        return ArticleRelevance(relevant=False, summary="", categories=[], feed_name=feed_name), None


def create_llm_client(api_key: str, base_url: str) -> OpenAI:
    """
    Create OpenAI client with custom base URL for DeepSeek/Gemini.
    
    Args:
        api_key: API key for the LLM service
        base_url: Base URL for the LLM API
        
    Returns:
        OpenAI client instance
    """
    return OpenAI(api_key=api_key, base_url=base_url)


def analyze_article_detailed(
    client: OpenAI,
    model: str,
    article_title: str,
    article_abstract: str,
    article_content: str,
    user_interests: List[str]
) -> Tuple[LiteratureReviewMatrix, Optional[APICallCost]]:
    """
    Perform detailed analysis of an article to create a literature review matrix.
    
    Args:
        client: OpenAI client instance
        model: LLM model name
        article_title: Article title
        article_abstract: Article summary/abstract
        article_content: Full article text content
        user_interests: List of user interests
        
    Returns:
        Tuple of (LiteratureReviewMatrix object, APICallCost object)
    """
    interests_str = ", ".join(user_interests)

    # Combine article content for analysis
    full_text = f"Title: {article_title}\n\nAbstract: {article_abstract}\n\n"
    if article_content:
        full_text += f"Full Text: {article_content}"

    system_prompt = _build_detailed_analysis_prompt(interests_str)

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": full_text}
            ],
            temperature=0.3,
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content
        data = json.loads(content)

        # Validate response with Pydantic
        result = LiteratureReviewMatrix(**data)

        # Calculate cost from token usage
        input_tokens, output_tokens = _extract_token_usage(response)
        cost = calculate_cost(
            model,
            input_tokens,
            output_tokens,
            operation="detailed_analysis"
        )

        return result, cost

    except Exception as e:
        print(f"Error analyzing article: {str(e)}")
        # Return default analysis on error
        return LiteratureReviewMatrix(
            tldr="Analysis unavailable",
            relevance_to_interests="Could not analyze relevance",
            contribution_type="Unknown",
            problem_or_purpose="Could not determine",
            key_findings="Analysis failed",
            methods_and_evaluations="Could not extract methods",
            data_and_datasets="Could not extract data information",
            broader_implications="Analysis unavailable",
            limitations="Could not identify"
        ), None


def analyze_article_detailed_huggingface(
    token: str,
    model: str,
    article_title: str,
    article_abstract: str,
    article_content: str,
    user_interests: List[str]
) -> Tuple[LiteratureReviewMatrix, Optional[APICallCost]]:
    """
    Perform detailed analysis of an article using Hugging Face API.
    
    Args:
        token: Hugging Face API token
        model: Hugging Face model name
        article_title: Article title
        article_abstract: Article summary/abstract
        article_content: Full article text content
        user_interests: List of user interests
        
    Returns:
        Tuple of (LiteratureReviewMatrix object, APICallCost object)
    """
    interests_str = ", ".join(user_interests)

    # Combine article content for analysis
    full_text = f"Title: {article_title}\n\nAbstract: {article_abstract}\n\n"
    if article_content:
        full_text += f"Full Text: {article_content}"

    system_prompt = _build_detailed_analysis_prompt(interests_str)

    try:
        client = InferenceClient(token=token)

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": full_text}
        ]

        response = client.chat_completion(
            model=model,
            messages=messages,
            temperature=0.3,
            max_tokens=1500
        )
        
        content = response.choices[0].message.content
        
        # Try to extract JSON from the response
        content = _extract_json_from_response(content)
        
        data = json.loads(content)
        
        # Validate response with Pydantic
        result = LiteratureReviewMatrix(**data)
        
        # Calculate cost (Hugging Face usage info if available)
        # Note: HF Inference API may not provide usage stats; defaults to 0 tokens
        # This is acceptable as HF models are typically free (cost = $0)
        input_tokens, output_tokens = _extract_token_usage(response)
        cost = calculate_cost(model, input_tokens, output_tokens, operation="detailed_analysis")
        
        return result, cost
        
    except Exception as e:
        print(f"Error analyzing article with Hugging Face: {str(e)}")
        # Return default analysis on error
        return LiteratureReviewMatrix(
            tldr="Analysis unavailable",
            relevance_to_interests="Could not analyze relevance",
            contribution_type="Unknown",
            problem_or_purpose="Could not determine",
            key_findings="Analysis failed",
            methods_and_evaluations="Could not extract methods",
            data_and_datasets="Could not extract data information",
            broader_implications="Analysis unavailable",
            limitations="Could not identify"
        ), None
