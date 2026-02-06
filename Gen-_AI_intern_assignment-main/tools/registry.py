"""
Tool registry for the AI Operations Assistant.

This module provides a central registry for tool registration, discovery,
and instantiation. The Planner Agent uses this to discover available tools,
and the Executor Agent uses it to instantiate tools for execution.
"""

from typing import Dict, List, Optional, Type
from tools.base import BaseTool


class ToolRegistry:
    """
    Central registry for managing tool instances and discovery.
    
    The registry maintains a mapping of tool names to tool instances,
    allowing agents to discover available tools and retrieve them by name.
    
    Example usage:
        >>> registry = ToolRegistry()
        >>> registry.register(GitHubTool())
        >>> registry.register(WeatherTool())
        >>> 
        >>> # List all available tools
        >>> tools = registry.list_tools()
        >>> print(tools)  # ['github', 'weather']
        >>> 
        >>> # Get a specific tool
        >>> github_tool = registry.get_tool('github')
        >>> result = github_tool.execute(query="python")
    """
    
    def __init__(self):
        """Initialize an empty tool registry."""
        self._tools: Dict[str, BaseTool] = {}
    
    def register(self, tool: BaseTool) -> None:
        """
        Register a tool instance in the registry.
        
        Args:
            tool: An instance of a class that extends BaseTool
            
        Raises:
            ValueError: If a tool with the same name is already registered
            TypeError: If the provided object is not a BaseTool instance
        """
        if not isinstance(tool, BaseTool):
            raise TypeError(f"Tool must be an instance of BaseTool, got {type(tool)}")
        
        if tool.name in self._tools:
            raise ValueError(f"Tool with name '{tool.name}' is already registered")
        
        self._tools[tool.name] = tool
    
    def get_tool(self, name: str) -> Optional[BaseTool]:
        """
        Retrieve a tool by its name.
        
        Args:
            name: The unique name of the tool to retrieve
            
        Returns:
            BaseTool instance if found, None otherwise
        """
        return self._tools.get(name)
    
    def list_tools(self) -> List[str]:
        """
        Get a list of all registered tool names.
        
        Returns:
            List of tool names in alphabetical order
        """
        return sorted(self._tools.keys())
    
    def get_tool_descriptions(self) -> Dict[str, str]:
        """
        Get a mapping of tool names to their descriptions.
        
        This is useful for the Planner Agent to understand what each tool
        does when generating execution plans.
        
        Returns:
            Dictionary mapping tool names to their descriptions
        """
        return {name: tool.description for name, tool in self._tools.items()}
    
    def unregister(self, name: str) -> bool:
        """
        Remove a tool from the registry.
        
        Args:
            name: The name of the tool to remove
            
        Returns:
            True if the tool was removed, False if it wasn't registered
        """
        if name in self._tools:
            del self._tools[name]
            return True
        return False
    
    def clear(self) -> None:
        """Remove all tools from the registry."""
        self._tools.clear()
    
    def __len__(self) -> int:
        """Return the number of registered tools."""
        return len(self._tools)
    
    def __contains__(self, name: str) -> bool:
        """Check if a tool with the given name is registered."""
        return name in self._tools
    
    def __repr__(self) -> str:
        """String representation of the registry."""
        tool_names = ', '.join(self.list_tools())
        return f"ToolRegistry(tools=[{tool_names}])"


# Global registry instance for convenience
_global_registry = ToolRegistry()


def get_global_registry() -> ToolRegistry:
    """
    Get the global tool registry instance.
    
    This provides a convenient singleton registry that can be used throughout
    the application without needing to pass a registry instance around.
    
    Returns:
        The global ToolRegistry instance
    """
    return _global_registry
