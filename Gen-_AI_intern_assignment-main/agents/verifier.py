"""
Verifier Agent for the AI Operations Assistant.

This module implements the Verifier Agent, which validates execution results,
checks for completeness and correctness, identifies missing fields, and formats
the final output according to the VerifiedOutput schema.
"""

import logging
from typing import Dict, Any, List
from models import ExecutionResult, ExecutionPlan, VerifiedOutput
from llm.client import LLMClient

logger = logging.getLogger(__name__)


class VerifierAgent:
    """
    Agent responsible for validating and formatting execution results.
    
    The Verifier Agent uses an LLM to check the completeness and correctness
    of execution results, identifies missing or incomplete data, triggers retries
    when necessary, and formats the final output according to the VerifiedOutput schema.
    
    Example usage:
        >>> verifier = VerifierAgent(llm_client)
        >>> verified = verifier.verify(execution_result, plan, original_task)
        >>> print(verified.success)
        True
        >>> print(verified.missing_fields)
        []
    """
    
    def __init__(self, llm_client: LLMClient):
        """
        Initialize the Verifier Agent.
        
        Args:
            llm_client: LLM client for validation and formatting
        """
        self.llm_client = llm_client
        logger.info("VerifierAgent initialized")
    
    def verify(
        self,
        result: ExecutionResult,
        plan: ExecutionPlan,
        original_task: str
    ) -> VerifiedOutput:
        """
        Validate and format execution results into final output.
        
        This method checks the execution results for completeness, identifies
        missing fields, generates warnings for partial failures, and formats
        the final output according to the VerifiedOutput schema.
        
        Args:
            result: ExecutionResult from the Executor Agent
            plan: Original ExecutionPlan for context and expected fields
            original_task: Original user task string
            
        Returns:
            VerifiedOutput with validated, formatted data and metadata
        """
        logger.info(f"Verifying execution result for plan {result.plan_id}")
        
        # Build system prompt for verification
        system_prompt = self._build_system_prompt()
        
        # Build user prompt with execution details
        user_prompt = self._build_user_prompt(result, plan, original_task)
        
        # Use LLM to validate and format the output
        verified_output = self.llm_client.generate_structured(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=VerifiedOutput
        )
        
        logger.info(
            f"Verification complete. Success: {verified_output.success}, "
            f"Missing fields: {len(verified_output.missing_fields)}, "
            f"Warnings: {len(verified_output.warnings)}"
        )
        
        return verified_output

    
    def _build_system_prompt(self) -> str:
        """
        Build the system prompt describing the verifier's role and responsibilities.
        
        Returns:
            System prompt string for the LLM
        """
        system_prompt = """You are a verification agent for an AI Operations Assistant. Your role is to validate execution results, check for completeness and correctness, identify missing data, and format the final output.

**Your Responsibilities:**
1. Analyze the execution results from all steps
2. Check if all expected output fields are present and populated
3. Identify any missing or incomplete data
4. Generate warnings for partial failures or data quality issues
5. Determine overall success status based on completeness and correctness
6. Format the final output in a structured, user-friendly way
7. Include relevant metadata about the execution

**Validation Guidelines:**
- Mark success as True only if all critical data is present and valid
- If some steps failed but partial data is available, mark success as False but include the partial data
- List all expected fields that are missing in the missing_fields array
- Generate warnings for:
  - Partial failures (some steps succeeded, others failed)
  - Data quality issues (empty results, unexpected formats)
  - API rate limits or performance issues
  - Any other non-critical issues that users should be aware of
- Aggregate data from all successful steps into a coherent output structure
- Remove internal metadata (step numbers, plan IDs) from the final data
- Ensure the data structure is intuitive and matches what the user requested

**Output Formatting:**
- Organize data logically based on the original task
- Use clear, descriptive field names
- Flatten nested structures when appropriate for readability
- Include counts, summaries, or aggregations when relevant
- Preserve important details like timestamps, sources, or identifiers

**Success Criteria:**
- All expected output fields are present
- All steps completed successfully
- Data is valid and complete
- No critical errors occurred

If data is incomplete or steps failed, still provide the best possible output with clear indication of what's missing."""

        return system_prompt
    
    def _build_user_prompt(
        self,
        result: ExecutionResult,
        plan: ExecutionPlan,
        original_task: str
    ) -> str:
        """
        Build the user prompt with execution details for verification.
        
        Args:
            result: ExecutionResult from the Executor Agent
            plan: Original ExecutionPlan for context
            original_task: Original user task string
            
        Returns:
            User prompt string for the LLM
        """
        # Format step results for the prompt
        step_results_text = []
        for step_result in result.step_results:
            status = "✓ SUCCESS" if step_result.success else "✗ FAILED"
            step_results_text.append(f"Step {step_result.step_number}: {status}")
            
            if step_result.success and step_result.data:
                step_results_text.append(f"  Data: {step_result.data}")
            elif step_result.error:
                step_results_text.append(f"  Error: {step_result.error}")
        
        step_results_str = "\n".join(step_results_text)
        
        # Format expected output fields
        expected_fields_str = ", ".join(plan.expected_output_fields) if plan.expected_output_fields else "Not specified"
        
        user_prompt = f"""Verify and format the execution results for the following task:

**Original Task:** {original_task}

**Task Summary:** {plan.task_summary}

**Expected Output Fields:** {expected_fields_str}

**Execution Results:**
Overall Success: {result.overall_success}
Plan ID: {result.plan_id}

{step_results_str}

**Your Task:**
1. Analyze the execution results above
2. Check if all expected output fields are present
3. Identify any missing or incomplete data
4. Generate appropriate warnings for any issues
5. Format the final output in a clear, structured way
6. Determine the overall success status

Please provide a VerifiedOutput with:
- task: The original user task
- success: True if all expected data is present and valid, False otherwise
- data: Structured output combining all successful step results
- missing_fields: List of expected fields that are missing
- warnings: List of any issues or concerns
- metadata: Relevant execution metadata (timing, step count, etc.)"""

        return user_prompt
    
    def should_retry(self, verified_output: VerifiedOutput) -> bool:
        """
        Determine if execution should be retried based on verification results.
        
        This method checks if the verification identified missing critical data
        that could potentially be recovered through a retry.
        
        Args:
            verified_output: VerifiedOutput from verification
            
        Returns:
            True if retry is recommended, False otherwise
        """
        # Retry if there are missing fields and the execution wasn't completely successful
        should_retry = (
            not verified_output.success and
            len(verified_output.missing_fields) > 0 and
            len(verified_output.data) > 0  # Some data exists, suggesting partial success
        )
        
        if should_retry:
            logger.info(
                f"Retry recommended: {len(verified_output.missing_fields)} missing fields detected"
            )
        
        return should_retry
    
    def get_retry_steps(
        self,
        verified_output: VerifiedOutput,
        plan: ExecutionPlan
    ) -> List[int]:
        """
        Identify which steps should be retried based on missing fields.
        
        This method analyzes the missing fields and determines which steps
        from the original plan should be re-executed to obtain the missing data.
        
        Args:
            verified_output: VerifiedOutput with missing fields identified
            plan: Original ExecutionPlan
            
        Returns:
            List of step numbers that should be retried
        """
        retry_steps = []
        
        # Simple heuristic: retry steps that correspond to missing expected fields
        # In a more sophisticated implementation, this could use LLM reasoning
        # to map missing fields to specific steps
        
        for step in plan.steps:
            # Check if any expected output fields might come from this step
            for expected_field in plan.expected_output_fields:
                if expected_field in verified_output.missing_fields:
                    # Check if step description or tool name relates to the missing field
                    if (expected_field.lower() in step.description.lower() or
                        expected_field.lower() in step.tool_name.lower()):
                        if step.step_number not in retry_steps:
                            retry_steps.append(step.step_number)
                            logger.debug(
                                f"Step {step.step_number} marked for retry "
                                f"(missing field: {expected_field})"
                            )
        
        return retry_steps
