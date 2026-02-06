"""
Planner Agent for the AI Operations Assistant.

This module implements the Planner Agent, which converts natural language tasks
into structured execution plans by analyzing the task and selecting appropriate
tools to accomplish the user's goals.
"""

import logging
from typing import Optional
from models import ExecutionPlan
from llm.client import LLMClient
from tools.registry import ToolRegistry

logger = logging.getLogger(__name__)


class PlannerAgent:
    """
    Agent responsible for converting natural language tasks into execution plans.
    
    The Planner Agent uses an LLM to analyze user input, understand the intent,
    and generate a step-by-step execution plan with appropriate tool selections.
    
    Example usage:
        >>> planner = PlannerAgent(llm_client, tool_registry)
        >>> plan = planner.plan("Find popular Python repositories and get weather in San Francisco")
        >>> print(plan.task_summary)
        'Search for popular Python repositories on GitHub and retrieve current weather for San Francisco'
        >>> print(len(plan.steps))
        2
    """
    
    def __init__(self, llm_client: LLMClient, tool_registry: ToolRegistry):
        """
        Initialize the Planner Agent.
        
        Args:
            llm_client: LLM client for generating structured plans
            tool_registry: Registry of available tools for plan generation
        """
        self.llm_client = llm_client
        self.tool_registry = tool_registry
        logger.info("PlannerAgent initialized")
    
    def plan(self, task: str) -> ExecutionPlan:
        """
        Convert a natural language task into a structured execution plan.
        
        Args:
            task: User's natural language request describing the desired operation
            
        Returns:
            ExecutionPlan with ordered steps and tool selections
            
        Raises:
            ValueError: If the task is empty or invalid
            APIError: If LLM call fails
            ValidationError: If generated plan doesn't match schema
        """
        if not task or not task.strip():
            raise ValueError("Task cannot be empty")
        
        logger.info(f"Planning task: {task}")
        
        # Build system prompt with available tools
        system_prompt = self._build_system_prompt()
        
        # Build user prompt with task and examples
        user_prompt = self._build_user_prompt(task)
        
        # Generate structured plan using LLM
        plan = self.llm_client.generate_structured(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=ExecutionPlan
        )
        
        logger.info(f"Generated plan with {len(plan.steps)} steps")
        return plan
    
    def _build_system_prompt(self) -> str:
        """
        Build the system prompt describing the planner's role and available tools.
        
        Returns:
            System prompt string for the LLM
        """
        # Get tool descriptions from registry
        tool_descriptions = self.tool_registry.get_tool_descriptions()
        
        tools_section = "\n".join([
            f"- **{name}**: {description}"
            for name, description in tool_descriptions.items()
        ])
        
        system_prompt = f"""You are a task planning agent for an AI Operations Assistant. Your role is to analyze natural language tasks and create detailed, step-by-step execution plans.

**Available Tools:**
{tools_section}

**Your Responsibilities:**
1. Understand the user's intent from their natural language task
2. Break down the task into logical, sequential steps
3. Select the appropriate tool for each step
4. Specify the correct parameters for each tool invocation
5. Identify dependencies between steps when one step needs data from another
6. Generate a clear task summary

**Guidelines:**
- Each step should have a clear, specific description
- Use the exact tool names as listed above
- Provide all required parameters for each tool
- Number steps sequentially starting from 1
- If a step depends on data from a previous step, specify the dependency using the depends_on field
- Keep plans focused and efficient - avoid unnecessary steps
- For GitHub searches, use the 'search_repositories' action with appropriate query parameters
- For GitHub repository details, use the 'get_repository_details' action with owner and repo parameters
- For weather queries, use the 'get_current_weather' action (no explicit action parameter needed, just city)
- List all expected output fields that should be present in the final result

**Important Tool Parameter Details:**
- GitHub tool requires an 'action' parameter: either 'search_repositories' or 'get_repository_details'
- Weather tool does NOT require an 'action' parameter, just 'city' and optionally 'units'
- Always include specific, relevant parameters based on the user's request"""

        return system_prompt
    
    def _build_user_prompt(self, task: str) -> str:
        """
        Build the user prompt with the task and few-shot examples.
        
        Args:
            task: User's natural language task
            
        Returns:
            User prompt string for the LLM
        """
        user_prompt = f"""Create an execution plan for the following task:

**Task:** {task}

**Few-Shot Examples:**

Example 1:
Task: "Find the top 5 Python web frameworks on GitHub"
Plan:
{{
  "task_summary": "Search GitHub for the top 5 Python web framework repositories",
  "steps": [
    {{
      "step_number": 1,
      "description": "Search GitHub for Python web framework repositories sorted by stars",
      "tool_name": "github",
      "parameters": {{
        "action": "search_repositories",
        "query": "python web framework",
        "limit": 5,
        "sort": "stars"
      }},
      "depends_on": null
    }}
  ],
  "expected_output_fields": ["repositories", "total_count"]
}}

Example 2:
Task: "What's the weather like in Tokyo?"
Plan:
{{
  "task_summary": "Get current weather information for Tokyo",
  "steps": [
    {{
      "step_number": 1,
      "description": "Retrieve current weather data for Tokyo",
      "tool_name": "weather",
      "parameters": {{
        "city": "Tokyo",
        "units": "metric"
      }},
      "depends_on": null
    }}
  ],
  "expected_output_fields": ["city", "temperature", "conditions", "humidity"]
}}

Example 3:
Task: "Find popular machine learning repositories and tell me the weather in San Francisco"
Plan:
{{
  "task_summary": "Search for popular machine learning repositories on GitHub and get current weather for San Francisco",
  "steps": [
    {{
      "step_number": 1,
      "description": "Search GitHub for machine learning repositories sorted by popularity",
      "tool_name": "github",
      "parameters": {{
        "action": "search_repositories",
        "query": "machine learning",
        "limit": 10,
        "sort": "stars"
      }},
      "depends_on": null
    }},
    {{
      "step_number": 2,
      "description": "Get current weather information for San Francisco",
      "tool_name": "weather",
      "parameters": {{
        "city": "San Francisco",
        "units": "imperial"
      }},
      "depends_on": null
    }}
  ],
  "expected_output_fields": ["repositories", "total_count", "city", "temperature", "conditions"]
}}

Example 4:
Task: "Get details about the tensorflow/tensorflow repository"
Plan:
{{
  "task_summary": "Retrieve detailed information about the tensorflow/tensorflow repository",
  "steps": [
    {{
      "step_number": 1,
      "description": "Get detailed repository information for tensorflow/tensorflow",
      "tool_name": "github",
      "parameters": {{
        "action": "get_repository_details",
        "owner": "tensorflow",
        "repo": "tensorflow"
      }},
      "depends_on": null
    }}
  ],
  "expected_output_fields": ["repository"]
}}

Now create a plan for the given task above."""

        return user_prompt
