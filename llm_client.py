"""LLM client for filtering articles based on user interests."""

import json
import re
from typing import List
from openai import OpenAI
from pydantic import BaseModel
from huggingface_hub import InferenceClient


class ArticleRelevance(BaseModel):
    """Pydantic model for LLM response validation."""
    relevant: bool
    summary: str
    categories: List[str] = []  # List of assigned category names
    feed_name: str = ""  # Source feed name for tagging


def filter_article_huggingface(
    token: str,
    model: str,
    article_title: str,
    article_abstract: str,
    user_interests: List[str],
    categories: dict = None,
    feed_name: str = ""
) -> ArticleRelevance:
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
        ArticleRelevance object with relevant flag, summary, categories, and feed name
    """
    interests_str = ", ".join(user_interests)
    
    # Build category instructions
    category_instructions = ""
    if categories:
        category_instructions = "\n\nAvailable categories for tagging:\n"
        for cat_name, cat_info in categories.items():
            category_instructions += f"- '{cat_name}': {cat_info['description']}\n"
        category_instructions += "\nAssign a category ONLY if the article clearly matches ALL requirements in the category description. Be strict - do not assign categories based on superficial keyword matches."
    
    system_prompt = f"""You are a content filter that evaluates articles based on user interests.
User interests: {interests_str}
{category_instructions}

Determine if the article is relevant to these interests. Respond ONLY with valid JSON in this exact format:
{{"relevant": true/false, "summary": "brief summary if relevant, empty string otherwise", "categories": ["category1", "category2"], "feed_name": "{feed_name}"}}

The 'categories' field should be a list of category names that apply (can be empty if none apply).
Be strict - only mark as relevant if there's a clear connection to the stated interests."""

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
        # Some models may wrap JSON in markdown code blocks
        # First, try to extract from code blocks
        json_match = re.search(r'```(?:json)?\s*(\{[^`]*\})\s*```', content, re.DOTALL)
        if json_match:
            content = json_match.group(1).strip()
        else:
            # If no code block, try to find JSON object in the content
            # Look for a JSON object containing required fields
            json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', content, re.DOTALL)
            if json_match:
                content = json_match.group(0).strip()
        
        data = json.loads(content)
        
        # Validate response with Pydantic
        result = ArticleRelevance(**data)
        return result
        
    except Exception as e:
        print(f"Error filtering article with Hugging Face: {str(e)}")
        # Return as not relevant on error
        return ArticleRelevance(relevant=False, summary="", categories=[], feed_name=feed_name)


def filter_article(
    client: OpenAI,
    model: str,
    article_title: str,
    article_abstract: str,
    user_interests: List[str],
    categories: dict = None,
    feed_name: str = ""
) -> ArticleRelevance:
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
        ArticleRelevance object with relevant flag, summary, categories, and feed name
    """
    interests_str = ", ".join(user_interests)
    
    # Build category instructions
    category_instructions = ""
    if categories:
        category_instructions = "\n\nAvailable categories for tagging:\n"
        for cat_name, cat_info in categories.items():
            category_instructions += f"- '{cat_name}': {cat_info['description']}\n"
        category_instructions += "\nAssign a category ONLY if the article clearly matches ALL requirements in the category description. Be strict - do not assign categories based on superficial keyword matches."
    
    system_prompt = f"""You are a content filter that evaluates articles based on user interests.
User interests: {interests_str}
{category_instructions}

Determine if the article is relevant to these interests. Respond ONLY with valid JSON in this exact format:
{{"relevant": true/false, "summary": "brief summary if relevant, empty string otherwise", "categories": ["category1", "category2"], "feed_name": "{feed_name}"}}

The 'categories' field should be a list of category names that apply (can be empty if none apply).
Be strict - only mark as relevant if there's a clear connection to the stated interests."""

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
        return result
        
    except Exception as e:
        print(f"Error filtering article: {str(e)}")
        # Return as not relevant on error
        return ArticleRelevance(relevant=False, summary="", categories=[], feed_name=feed_name)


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
