"""
Base tool interface for the AI Operations Assistant.

This module defines the abstract base class that all tools must implement
to ensure consistent behavior and integration with the Executor Agent.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict
from models import ToolResult


class BaseTool(ABC):
    """
    Abstract base class for all tools in the AI Operations Assistant.
    
    All tools must implement the execute method and provide name and description
    properties for tool discovery and LLM-based tool selection.
    
    Example implementation:
        >>> class ExampleTool(BaseTool):
        ...     @property
        ...     def name(self) -> str:
        ...         return "example"
        ...     
        ...     @property
        ...     def description(self) -> str:
        ...         return "An example tool that demonstrates the interface"
        ...     
        ...     def execute(self, **kwargs) -> ToolResult:
        ...         return ToolResult(success=True, data={"result": "example"})
    """
    
    @property
    @abstractmethod
    def name(self) -> str:
        """
        Unique identifier for this tool.
        
        This name is used by the Planner Agent to select tools and by the
        Executor Agent to invoke the correct tool implementation.
        
        Returns:
            str: Lowercase, alphanumeric tool name (e.g., "github", "weather")
        """
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """
        Human-readable description of the tool's capabilities.
        
        This description is provided to the LLM during planning to help it
        select appropriate tools for each task. Should clearly explain what
        the tool does and what parameters it accepts.
        
        Returns:
            str: Clear, concise description of tool capabilities and usage
        """
        pass
    
    @abstractmethod
    def execute(self, **kwargs) -> ToolResult:
        """
        Execute the tool with the given parameters.
        
        This method performs the actual work of the tool, such as calling
        external APIs, processing data, or performing computations. It should
        handle errors gracefully and return a ToolResult indicating success
        or failure.
        
        Args:
            **kwargs: Tool-specific parameters as key-value pairs
        
        Returns:
            ToolResult: Result object containing success status, data, and any errors
            
        Raises:
            Should not raise exceptions - all errors should be captured in the
            ToolResult.error field for graceful handling by the Executor Agent
        """
        pass
    
    def __repr__(self) -> str:
        """String representation of the tool."""
        return f"{self.__class__.__name__}(name='{self.name}')"
