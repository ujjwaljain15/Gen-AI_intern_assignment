"""
LLM Client for structured output generation using Google Gemini API.

This module provides a unified interface to interact with Google's Gemini API,
supporting structured output generation with retry logic and error handling.
"""

import os
import time
import json
from typing import Type, TypeVar, Optional
from pydantic import BaseModel, ValidationError
from google import genai
from google.genai import types
import logging

logger = logging.getLogger(__name__)

T = TypeVar('T', bound=BaseModel)


class LLMClient:
    """
    Client for interacting with Google Gemini LLM with structured output support.
    
    Handles API calls, retries, error handling, and structured response parsing.
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_retries: int = 3,
        timeout: int = 30
    ):
        """
        Initialize the LLM client.
        
        Args:
            api_key: Google API key (defaults to GOOGLE_API_KEY env var)
            model: Model name (defaults to GEMINI_MODEL env var or gemini-2.0-flash-exp)
            temperature: Sampling temperature (defaults to GEMINI_TEMPERATURE env var or 0.7)
            max_retries: Maximum number of retry attempts for rate limits
            timeout: Request timeout in seconds
        """
        self.api_key = api_key or os.getenv('GOOGLE_API_KEY')
        if not self.api_key:
            raise ValueError("Google API key must be provided or set in GOOGLE_API_KEY environment variable")
        
        self.model_name = model or os.getenv('GEMINI_MODEL', 'gemini-2.5-flash')
        self.temperature = temperature if temperature is not None else float(os.getenv('GEMINI_TEMPERATURE', '0.7'))
        self.max_retries = max_retries
        self.timeout = timeout
        
        # Configure Gemini client
        self.client = genai.Client(api_key=self.api_key)
        
        logger.info(f"LLMClient initialized with model={self.model_name}, temperature={self.temperature}")
    
    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Type[T]
    ) -> T:
        """
        Generate structured output conforming to a Pydantic model.
        
        Uses Gemini's JSON mode to ensure the response matches the schema.
        Implements exponential backoff retry logic for rate limits.
        
        Args:
            system_prompt: System instructions for the LLM
            user_prompt: User input/query
            response_model: Pydantic model class defining the expected response structure
            
        Returns:
            Instance of response_model populated with LLM-generated data
            
        Raises:
            Exception: For non-recoverable API errors
            ValidationError: If LLM response doesn't match the schema
        """
        retry_count = 0
        last_error = None
        
        while retry_count <= self.max_retries:
            try:
                logger.debug(f"Attempting LLM call (attempt {retry_count + 1}/{self.max_retries + 1})")
                
                # Get JSON schema from Pydantic model
                schema = response_model.model_json_schema()
                schema_str = json.dumps(schema, indent=2)
                
                # Construct the full prompt with schema instructions
                full_prompt = f"""{system_prompt}

USER REQUEST:
{user_prompt}

IMPORTANT: You must respond with valid JSON that matches this exact schema:

{schema_str}

Respond ONLY with valid JSON. Do not include any explanatory text before or after the JSON."""
                
                # Make API call with JSON response format
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=full_prompt,
                    config=types.GenerateContentConfig(
                        temperature=self.temperature,
                        response_mime_type="application/json"
                    )
                )
                
                # Extract text from response
                response_text = response.text.strip()
                
                # Parse JSON
                try:
                    # Remove markdown code blocks if present
                    if response_text.startswith("```json"):
                        response_text = response_text[7:]
                    if response_text.startswith("```"):
                        response_text = response_text[3:]
                    if response_text.endswith("```"):
                        response_text = response_text[:-3]
                    response_text = response_text.strip()
                    
                    data = json.loads(response_text)
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse JSON from Gemini response: {e}")
                    logger.debug(f"Response text: {response_text}")
                    raise ValidationError(f"Invalid JSON in LLM response: {e}")
                
                # Validate and create Pydantic model instance
                result = response_model.model_validate(data)
                
                logger.info(f"Successfully generated structured output for {response_model.__name__}")
                return result
                
            except Exception as e:
                error_str = str(e).lower()
                
                # Check for rate limit errors
                if "429" in error_str or "quota" in error_str or "rate limit" in error_str:
                    last_error = e
                    retry_count += 1
                    
                    if retry_count > self.max_retries:
                        logger.error(f"Rate limit exceeded after {self.max_retries} retries")
                        raise Exception(f"Rate limit exceeded after {self.max_retries} retries: {e}")
                    
                    # Exponential backoff: 2^retry_count seconds
                    wait_time = 2 ** retry_count
                    logger.warning(f"Rate limit hit, retrying in {wait_time} seconds (attempt {retry_count}/{self.max_retries})")
                    time.sleep(wait_time)
                    continue
                
                # Check for timeout errors
                elif "timeout" in error_str or "deadline" in error_str:
                    last_error = e
                    retry_count += 1
                    
                    if retry_count > self.max_retries:
                        logger.error(f"Request timed out after {self.max_retries} retries")
                        raise Exception(f"Request timed out after {self.max_retries} retries: {e}")
                    
                    # Shorter backoff for timeouts
                    wait_time = 2 ** (retry_count - 1)
                    logger.warning(f"Request timed out, retrying in {wait_time} seconds (attempt {retry_count}/{self.max_retries})")
                    time.sleep(wait_time)
                    continue
                
                # Check for validation errors
                elif isinstance(e, ValidationError):
                    logger.error(f"LLM response doesn't match schema for {response_model.__name__}: {e}")
                    raise
                
                # All other errors
                else:
                    logger.error(f"Unexpected error in LLM client: {e}")
                    raise Exception(f"Google Gemini API error: {e}")
        
        # Should not reach here, but just in case
        if last_error:
            raise last_error
        raise Exception(f"Failed after {self.max_retries} retries")
