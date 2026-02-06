"""
Executor Agent for the AI Operations Assistant.

This module implements the Executor Agent, which processes execution plans
by sequentially invoking tools, handling errors with retry logic, and
aggregating results into a structured ExecutionResult.
"""

import logging
import uuid
from typing import Dict, Any, Optional
from models import ExecutionPlan, ExecutionResult, StepResult, ToolResult
from tools.registry import ToolRegistry
from tools.base import BaseTool

logger = logging.getLogger(__name__)


class ExecutorAgent:
    """
    Agent responsible for executing plans by invoking tools and aggregating results.
    
    The Executor Agent processes each step in an execution plan sequentially,
    invokes the appropriate tools from the registry, implements retry logic for
    failed API calls, and aggregates all results into a structured ExecutionResult.
    
    Example usage:
        >>> executor = ExecutorAgent(tool_registry, max_retries=2)
        >>> result = executor.execute(plan)
        >>> print(result.overall_success)
        True
        >>> print(len(result.step_results))
        2
    """
    
    def __init__(self, tool_registry: ToolRegistry, max_retries: int = 2):
        """
        Initialize the Executor Agent.
        
        Args:
            tool_registry: Registry of available tools for execution
            max_retries: Maximum number of retry attempts for failed API calls (default: 2)
        """
        self.tool_registry = tool_registry
        self.max_retries = max_retries
        self.step_data_cache: Dict[int, Dict[str, Any]] = {}
        logger.info(f"ExecutorAgent initialized with max_retries={max_retries}")
    
    def execute(self, plan: ExecutionPlan) -> ExecutionResult:
        """
        Execute all steps in the execution plan sequentially.
        
        This method processes each step in order, invokes the appropriate tool,
        handles errors with retry logic, and aggregates results. Steps with
        dependencies will have access to data from previous steps.
        
        Args:
            plan: Structured execution plan from Planner Agent
            
        Returns:
            ExecutionResult with data from all steps and overall success status
        """
        plan_id = str(uuid.uuid4())
        logger.info(f"Starting execution of plan {plan_id}: {plan.task_summary}")
        
        # Clear cache for new execution
        self.step_data_cache.clear()
        
        step_results = []
        
        # Execute each step sequentially
        for step in plan.steps:
            logger.info(f"Executing step {step.step_number}: {step.description}")
            
            # Execute step with retry logic
            step_result = self._execute_step_with_retry(step)
            step_results.append(step_result)
            
            # Cache successful step data for dependent steps
            if step_result.success and step_result.data:
                self.step_data_cache[step.step_number] = step_result.data
            
            # Log step completion
            if step_result.success:
                logger.info(f"Step {step.step_number} completed successfully")
            else:
                logger.error(f"Step {step.step_number} failed: {step_result.error}")
        
        # Determine overall success
        overall_success = all(result.success for result in step_results)
        
        logger.info(f"Plan {plan_id} execution completed. Overall success: {overall_success}")
        
        return ExecutionResult(
            plan_id=plan_id,
            step_results=step_results,
            overall_success=overall_success
        )

    def _execute_step_with_retry(self, step) -> StepResult:
        """
        Execute a single step with retry logic for failed API calls.
        
        Attempts to execute the step up to max_retries times. If all attempts
        fail, returns a StepResult with success=False and the last error message.
        
        Args:
            step: Step object from the execution plan
            
        Returns:
            StepResult indicating success or failure with data or error
        """
        last_error = None
        
        for attempt in range(1, self.max_retries + 1):
            try:
                logger.debug(f"Step {step.step_number} attempt {attempt}/{self.max_retries}")
                
                # Get the tool from registry
                tool = self.tool_registry.get_tool(step.tool_name)
                
                if tool is None:
                    error_msg = f"Tool '{step.tool_name}' not found in registry"
                    logger.error(error_msg)
                    return StepResult(
                        step_number=step.step_number,
                        success=False,
                        data=None,
                        error=error_msg
                    )
                
                # Prepare parameters, potentially enriching with data from dependent steps
                parameters = self._prepare_parameters(step)
                
                # Execute the tool
                tool_result = tool.execute(**parameters)
                
                # Convert ToolResult to StepResult
                if tool_result.success:
                    logger.debug(f"Step {step.step_number} succeeded on attempt {attempt}")
                    return StepResult(
                        step_number=step.step_number,
                        success=True,
                        data=tool_result.data,
                        error=None
                    )
                else:
                    last_error = tool_result.error
                    logger.warning(f"Step {step.step_number} attempt {attempt} failed: {last_error}")
                    
                    # If this is not the last attempt, continue to retry
                    if attempt < self.max_retries:
                        continue
                    
            except Exception as e:
                last_error = f"Unexpected error: {str(e)}"
                logger.exception(f"Step {step.step_number} attempt {attempt} raised exception")
                
                # If this is not the last attempt, continue to retry
                if attempt < self.max_retries:
                    continue
        
        # All retries exhausted
        logger.error(f"Step {step.step_number} failed after {self.max_retries} attempts")
        return StepResult(
            step_number=step.step_number,
            success=False,
            data=None,
            error=last_error or "Unknown error occurred"
        )
    
    def _prepare_parameters(self, step) -> Dict[str, Any]:
        """
        Prepare parameters for tool execution, enriching with dependent step data if needed.
        
        If the step has dependencies (depends_on field), this method will attempt to
        merge data from those previous steps into the parameters. This allows steps
        to use results from earlier steps in the plan.
        
        Args:
            step: Step object from the execution plan
            
        Returns:
            Dictionary of parameters ready for tool execution
        """
        parameters = step.parameters.copy()
        
        # If step has dependencies, merge data from those steps
        if step.depends_on:
            for dep_step_number in step.depends_on:
                if dep_step_number in self.step_data_cache:
                    dep_data = self.step_data_cache[dep_step_number]
                    # Add dependent data under a namespaced key to avoid conflicts
                    parameters[f"step_{dep_step_number}_data"] = dep_data
                    logger.debug(f"Step {step.step_number} enriched with data from step {dep_step_number}")
                else:
                    logger.warning(f"Step {step.step_number} depends on step {dep_step_number}, but no data available")
        
        return parameters
    
    def get_cached_step_data(self, step_number: int) -> Optional[Dict[str, Any]]:
        """
        Retrieve cached data from a previously executed step.
        
        This is useful for debugging or for external components that need to
        inspect intermediate results.
        
        Args:
            step_number: The step number to retrieve data for
            
        Returns:
            Dictionary of step data if available, None otherwise
        """
        return self.step_data_cache.get(step_number)
    
    def clear_cache(self) -> None:
        """
        Clear the step data cache.
        
        This should be called between executions to ensure clean state.
        """
        self.step_data_cache.clear()
        logger.debug("Step data cache cleared")
