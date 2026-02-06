"""
Weather API tool for the AI Operations Assistant.

This module provides integration with the OpenWeatherMap API for retrieving
current weather information by city name.
"""

import os
import logging
from typing import Any, Dict
import httpx
from tools.base import BaseTool
from models import ToolResult

logger = logging.getLogger(__name__)


class WeatherTool(BaseTool):
    """
    Tool for interacting with the OpenWeatherMap API.
    
    Supports:
    - Getting current weather by city name
    - Returns temperature, conditions, humidity
    - Requires OPENWEATHER_API_KEY environment variable
    
    Example usage:
        >>> tool = WeatherTool()
        >>> result = tool.execute(city="San Francisco")
        >>> print(result.data)
        {'temperature': 72, 'conditions': 'clear sky', 'humidity': 65}
    """
    
    BASE_URL = "https://api.openweathermap.org/data/2.5"
    TIMEOUT = 10.0
    MAX_RETRIES = 2
    
    def __init__(self):
        """Initialize the Weather tool with API key from environment."""
        self._api_key = os.getenv("OPENWEATHER_API_KEY")
        if self._api_key:
            logger.info("Weather tool initialized with API key")
        else:
            logger.warning("Weather tool initialized without API key - will fail on execution")
            logger.debug("Set OPENWEATHER_API_KEY environment variable to enable weather functionality")
    
    @property
    def name(self) -> str:
        """Return the tool name."""
        return "weather"
    
    @property
    def description(self) -> str:
        """Return the tool description for LLM-based tool selection."""
        return (
            "OpenWeatherMap API tool for getting current weather information. "
            "Action: 'get_current_weather' (params: city, units). "
            "Returns temperature, weather conditions, humidity, and other weather data. "
            "Units can be 'metric' (Celsius), 'imperial' (Fahrenheit), or 'standard' (Kelvin)."
        )
    
    def execute(self, **kwargs) -> ToolResult:
        """
        Execute a weather API operation.
        
        Args:
            city: City name (required)
            units: Temperature units ('metric', 'imperial', 'standard') (optional, default: 'imperial')
        
        Returns:
            ToolResult with success status and weather data or error message
        """
        # Check if API key is configured
        if not self._api_key:
            logger.error("Weather tool called without OPENWEATHER_API_KEY configured")
            return ToolResult(
                success=False,
                error="OPENWEATHER_API_KEY environment variable is not set. Please configure your API key."
            )
        
        logger.debug(f"Executing Weather tool with params: {kwargs}")
        
        try:
            return self.get_current_weather(**kwargs)
        except Exception as e:
            logger.exception(f"Unexpected error in Weather tool: {e}")
            return ToolResult(
                success=False,
                error=f"Unexpected error executing Weather tool: {str(e)}"
            )
    
    def get_current_weather(self, **kwargs) -> ToolResult:
        """
        Get current weather for a specified city.
        
        Args:
            city: City name (required)
            units: Temperature units ('metric', 'imperial', 'standard') (optional, default: 'imperial')
        
        Returns:
            ToolResult with weather data including temperature, conditions, and humidity
        """
        city = kwargs.get("city")
        if not city:
            logger.error("Weather tool called without 'city' parameter")
            return ToolResult(
                success=False,
                error="Missing required parameter: 'city'"
            )
        
        units = kwargs.get("units", "imperial")
        if units not in ["metric", "imperial", "standard"]:
            logger.error(f"Invalid units specified: {units}")
            return ToolResult(
                success=False,
                error=f"Invalid units: '{units}'. Must be 'metric', 'imperial', or 'standard'"
            )
        
        logger.info(f"Getting weather for city: {city} (units: {units})")
        
        url = f"{self.BASE_URL}/weather"
        params = {
            "q": city,
            "appid": self._api_key,
            "units": units
        }
        
        # Attempt request with retry logic
        for attempt in range(self.MAX_RETRIES):
            try:
                logger.debug(f"Weather API request attempt {attempt + 1}/{self.MAX_RETRIES}")
                
                with httpx.Client(timeout=self.TIMEOUT) as client:
                    response = client.get(url, params=params)
                    
                    # Handle not found (invalid city)
                    if response.status_code == 404:
                        logger.warning(f"City not found: {city}")
                        return ToolResult(
                            success=False,
                            error=f"City '{city}' not found. Please check the city name and try again.",
                            metadata={"status_code": 404}
                        )
                    
                    # Handle unauthorized (invalid API key)
                    if response.status_code == 401:
                        logger.error("Invalid OpenWeatherMap API key")
                        return ToolResult(
                            success=False,
                            error="Invalid OpenWeatherMap API key. Please check your OPENWEATHER_API_KEY configuration.",
                            metadata={"status_code": 401}
                        )
                    
                    # Handle rate limiting
                    if response.status_code == 429:
                        logger.warning("OpenWeatherMap API rate limit exceeded")
                        return ToolResult(
                            success=False,
                            error="OpenWeatherMap API rate limit exceeded. Please try again later.",
                            metadata={"rate_limit_exceeded": True, "status_code": 429}
                        )
                    
                    # Handle other errors
                    if response.status_code != 200:
                        error_msg = f"OpenWeatherMap API error: {response.status_code}"
                        try:
                            error_data = response.json()
                            error_msg += f" - {error_data.get('message', '')}"
                        except:
                            pass
                        
                        logger.warning(f"Weather API error on attempt {attempt + 1}: {error_msg}")
                        
                        if attempt < self.MAX_RETRIES - 1:
                            continue  # Retry
                        
                        return ToolResult(
                            success=False,
                            error=error_msg,
                            metadata={"status_code": response.status_code}
                        )
                    
                    # Parse successful response
                    data = response.json()
                    
                    # Determine temperature unit symbol
                    temp_unit = "K"  # Kelvin (standard)
                    if units == "metric":
                        temp_unit = "°C"
                    elif units == "imperial":
                        temp_unit = "°F"
                    
                    weather_data = {
                        "city": data.get("name"),
                        "country": data.get("sys", {}).get("country"),
                        "temperature": data.get("main", {}).get("temp"),
                        "temperature_unit": temp_unit,
                        "feels_like": data.get("main", {}).get("feels_like"),
                        "temp_min": data.get("main", {}).get("temp_min"),
                        "temp_max": data.get("main", {}).get("temp_max"),
                        "conditions": data.get("weather", [{}])[0].get("description") if data.get("weather") else None,
                        "conditions_main": data.get("weather", [{}])[0].get("main") if data.get("weather") else None,
                        "humidity": data.get("main", {}).get("humidity"),
                        "pressure": data.get("main", {}).get("pressure"),
                        "wind_speed": data.get("wind", {}).get("speed"),
                        "wind_direction": data.get("wind", {}).get("deg"),
                        "cloudiness": data.get("clouds", {}).get("all"),
                        "visibility": data.get("visibility"),
                        "sunrise": data.get("sys", {}).get("sunrise"),
                        "sunset": data.get("sys", {}).get("sunset")
                    }
                    
                    logger.info(f"✓ Weather data retrieved successfully for {data.get('name')}: {weather_data['temperature']}{temp_unit}, {weather_data['conditions']}")
                    
                    return ToolResult(
                        success=True,
                        data=weather_data,
                        metadata={
                            "city": city,
                            "units": units,
                            "timestamp": data.get("dt"),
                            "timezone": data.get("timezone")
                        }
                    )
            
            except httpx.TimeoutException:
                logger.warning(f"Weather API timeout on attempt {attempt + 1}")
                if attempt < self.MAX_RETRIES - 1:
                    continue  # Retry
                return ToolResult(
                    success=False,
                    error=f"OpenWeatherMap API request timed out after {self.TIMEOUT} seconds"
                )
            
            except httpx.RequestError as e:
                logger.warning(f"Weather API request error on attempt {attempt + 1}: {e}")
                if attempt < self.MAX_RETRIES - 1:
                    continue  # Retry
                return ToolResult(
                    success=False,
                    error=f"OpenWeatherMap API request failed: {str(e)}"
                )
        
        logger.error("Weather API request failed after all retries")
        return ToolResult(
            success=False,
            error="Failed to complete OpenWeatherMap API request after retries"
        )
