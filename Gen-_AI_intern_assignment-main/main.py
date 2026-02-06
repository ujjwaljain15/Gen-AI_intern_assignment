"""
AI Operations Assistant - Main Entry Point

This module provides the main orchestration for the AI Operations Assistant,
including FastAPI endpoints and CLI interface for processing natural language tasks.
"""

import os
import logging
import sys
import uuid
from typing import Dict, Any, Optional
from contextlib import asynccontextmanager, contextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import click

from agents.planner import PlannerAgent
from agents.executor import ExecutorAgent
from agents.verifier import VerifierAgent
from llm.client import LLMClient
from tools.registry import ToolRegistry
from tools.github_tool import GitHubTool
from tools.weather_tool import WeatherTool
from models import VerifiedOutput

# Load environment variables
load_dotenv()

# Configure logging with request ID support
log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
logging.basicConfig(
    level=getattr(logging, log_level),
    format='%(asctime)s - [%(request_id)s] - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

# Add custom filter for request ID
class RequestIdFilter(logging.Filter):
    """Filter to add request_id to log records."""
    
    def filter(self, record):
        if not hasattr(record, 'request_id'):
            record.request_id = 'N/A'
        return True

# Apply filter to root logger
for handler in logging.root.handlers:
    handler.addFilter(RequestIdFilter())

logger = logging.getLogger(__name__)

# Global instances (initialized in lifespan)
llm_client = None
tool_registry = None
planner_agent = None
executor_agent = None
verifier_agent = None


def initialize_components():
    """
    Initialize all components of the AI Operations Assistant.
    
    This function sets up the LLM client, tool registry, and all agents.
    It should be called once during application startup.
    
    Raises:
        ValueError: If required environment variables are missing
        Exception: For other initialization failures
    """
    global llm_client, tool_registry, planner_agent, executor_agent, verifier_agent
    
    logger.info("Initializing AI Operations Assistant components...")
    
    # Validate required environment variables
    missing_vars = []
    if not os.getenv('GOOGLE_API_KEY'):
        missing_vars.append('GOOGLE_API_KEY')
    if not os.getenv('OPENWEATHER_API_KEY'):
        missing_vars.append('OPENWEATHER_API_KEY')
    
    if missing_vars:
        error_msg = (
            f"Missing required environment variables: {', '.join(missing_vars)}. "
            f"Please set them in your .env file. See .env.example for reference."
        )
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    # Initialize LLM client
    try:
        llm_client = LLMClient()
        logger.info("✓ LLM client initialized successfully")
    except ValueError as e:
        logger.error(f"✗ Failed to initialize LLM client: {e}")
        raise ValueError(f"LLM client initialization failed. Please check your GOOGLE_API_KEY in .env file. Error: {e}")
    except Exception as e:
        logger.error(f"✗ Failed to initialize LLM client: {e}")
        raise
    
    # Initialize tool registry and register tools
    tool_registry = ToolRegistry()
    registered_tools = []
    failed_tools = []
    
    try:
        github_tool = GitHubTool()
        tool_registry.register(github_tool)
        registered_tools.append('github')
        logger.info("✓ GitHub tool registered")
    except Exception as e:
        failed_tools.append(('github', str(e)))
        logger.warning(f"✗ Failed to register GitHub tool: {e}. GitHub functionality will be unavailable.")
    
    try:
        weather_tool = WeatherTool()
        tool_registry.register(weather_tool)
        registered_tools.append('weather')
        logger.info("✓ Weather tool registered")
    except ValueError as e:
        failed_tools.append(('weather', str(e)))
        logger.warning(f"✗ Failed to register Weather tool: {e}. Weather functionality will be unavailable.")
    except Exception as e:
        failed_tools.append(('weather', str(e)))
        logger.warning(f"✗ Failed to register Weather tool: {e}. Weather functionality will be unavailable.")
    
    if not registered_tools:
        error_msg = "No tools were successfully registered. Cannot proceed without any tools."
        logger.error(error_msg)
        raise RuntimeError(error_msg)
    
    # Initialize agents
    planner_agent = PlannerAgent(llm_client, tool_registry)
    executor_agent = ExecutorAgent(tool_registry, max_retries=int(os.getenv('MAX_RETRIES', '2')))
    verifier_agent = VerifierAgent(llm_client)
    
    logger.info(
        f"✓ All components initialized successfully. "
        f"Registered tools: {', '.join(registered_tools)} "
        f"({len(registered_tools)}/{len(registered_tools) + len(failed_tools)})"
    )
    
    if failed_tools:
        logger.warning(f"Some tools failed to initialize: {', '.join([t[0] for t in failed_tools])}")


@contextmanager
def request_context(request_id: Optional[str] = None):
    """
    Context manager for request ID tracking in logs.
    
    Args:
        request_id: Optional request ID, generates one if not provided
    """
    if request_id is None:
        request_id = str(uuid.uuid4())[:8]
    
    # Store old factory
    old_factory = logging.getLogRecordFactory()
    
    # Create new factory that adds request_id
    def record_factory(*args, **kwargs):
        record = old_factory(*args, **kwargs)
        record.request_id = request_id
        return record
    
    # Set new factory
    logging.setLogRecordFactory(record_factory)
    
    try:
        yield request_id
    finally:
        # Restore old factory
        logging.setLogRecordFactory(old_factory)


def process_task(task: str, request_id: Optional[str] = None) -> VerifiedOutput:
    """
    Process a natural language task through the complete agent pipeline.
    
    Pipeline stages:
    1. Planner Agent: Convert task to execution plan
    2. Executor Agent: Execute plan steps and invoke tools
    3. Verifier Agent: Validate results and format output
    
    Args:
        task: Natural language task from the user
        request_id: Optional request ID for tracking (auto-generated if not provided)
        
    Returns:
        VerifiedOutput with structured results
        
    Raises:
        ValueError: If task is empty or invalid
        Exception: For any errors during pipeline execution
    """
    with request_context(request_id) as req_id:
        # Validate input
        if not task or not task.strip():
            logger.error("Empty task provided")
            raise ValueError("Task cannot be empty. Please provide a valid natural language task.")
        
        if len(task) > 5000:
            logger.error(f"Task too long: {len(task)} characters")
            raise ValueError("Task is too long. Please limit your task to 5000 characters or less.")
        
        logger.info(f"[REQUEST START] Processing task: '{task[:100]}{'...' if len(task) > 100 else ''}'")
        
        try:
            # Stage 1: Planning
            logger.info("=" * 60)
            logger.info("STAGE 1/3: PLANNING")
            logger.info("=" * 60)
            logger.info("Analyzing task and generating execution plan...")
            
            plan = planner_agent.plan(task)
            
            logger.info(f"✓ Plan generated successfully")
            logger.info(f"  - Steps: {len(plan.steps)}")
            logger.info(f"  - Summary: {plan.task_summary}")
            logger.info(f"  - Expected outputs: {', '.join(plan.expected_output_fields)}")
            
            for step in plan.steps:
                logger.info(f"  - Step {step.step_number}: {step.description} (tool: {step.tool_name})")
            
        except ValueError as e:
            logger.error(f"✗ Planning failed - Invalid input: {e}")
            raise ValueError(f"Failed to generate execution plan: {str(e)}")
        except Exception as e:
            logger.error(f"✗ Planning failed - Unexpected error: {e}", exc_info=True)
            raise Exception(f"Failed to generate execution plan. This may be due to LLM API issues. Error: {str(e)}")
        
        try:
            # Stage 2: Execution
            logger.info("")
            logger.info("=" * 60)
            logger.info("STAGE 2/3: EXECUTION")
            logger.info("=" * 60)
            logger.info(f"Executing {len(plan.steps)} step(s)...")
            
            execution_result = executor_agent.execute(plan)
            
            successful_steps = sum(1 for r in execution_result.step_results if r.success)
            failed_steps = len(execution_result.step_results) - successful_steps
            
            if execution_result.overall_success:
                logger.info(f"✓ Execution completed successfully")
                logger.info(f"  - All {len(execution_result.step_results)} steps succeeded")
            else:
                logger.warning(f"⚠ Execution completed with failures")
                logger.warning(f"  - Successful steps: {successful_steps}/{len(execution_result.step_results)}")
                logger.warning(f"  - Failed steps: {failed_steps}/{len(execution_result.step_results)}")
                
                for result in execution_result.step_results:
                    if not result.success:
                        logger.warning(f"  - Step {result.step_number} failed: {result.error}")
            
        except Exception as e:
            logger.error(f"✗ Execution failed - Unexpected error: {e}", exc_info=True)
            raise Exception(f"Failed to execute plan. This may be due to API connectivity issues. Error: {str(e)}")
        
        try:
            # Stage 3: Verification
            logger.info("")
            logger.info("=" * 60)
            logger.info("STAGE 3/3: VERIFICATION")
            logger.info("=" * 60)
            logger.info("Validating results and formatting output...")
            
            verified_output = verifier_agent.verify(execution_result, plan, task)
            
            if verified_output.success:
                logger.info(f"✓ Verification completed successfully")
                logger.info(f"  - All expected data present")
                logger.info(f"  - Output fields: {len(verified_output.data)}")
            else:
                logger.warning(f"⚠ Verification completed with issues")
                if verified_output.missing_fields:
                    logger.warning(f"  - Missing fields: {', '.join(verified_output.missing_fields)}")
                if verified_output.warnings:
                    logger.warning(f"  - Warnings: {len(verified_output.warnings)}")
                    for warning in verified_output.warnings:
                        logger.warning(f"    • {warning}")
            
        except Exception as e:
            logger.error(f"✗ Verification failed - Unexpected error: {e}", exc_info=True)
            raise Exception(f"Failed to verify results. This may be due to LLM API issues. Error: {str(e)}")
        
        logger.info("")
        logger.info("=" * 60)
        logger.info(f"[REQUEST END] Task processing completed - Success: {verified_output.success}")
        logger.info("=" * 60)
        
        return verified_output


# FastAPI Application Setup

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for FastAPI application.
    
    Handles startup and shutdown events.
    """
    # Startup
    logger.info("=" * 60)
    logger.info("Starting AI Operations Assistant API...")
    logger.info("=" * 60)
    
    try:
        initialize_components()
        logger.info("✓ API ready to accept requests")
        logger.info(f"✓ Log level: {log_level}")
        logger.info(f"✓ Max retries: {os.getenv('MAX_RETRIES', '2')}")
        logger.info(f"✓ API timeout: {os.getenv('API_TIMEOUT', '10')}s")
    except Exception as e:
        logger.error(f"✗ Failed to start API: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("=" * 60)
    logger.info("Shutting down AI Operations Assistant API...")
    logger.info("=" * 60)


app = FastAPI(
    title="AI Operations Assistant",
    description="Multi-agent system for processing natural language tasks with real API integrations",
    version="1.0.0",
    lifespan=lifespan
)

# Mount static files for web UI
app.mount("/static", StaticFiles(directory="static"), name="static")


# Serve the web UI at root
from fastapi.responses import FileResponse

@app.get("/")
async def read_root():
    """Serve the web UI."""
    return FileResponse("static/index.html")


class TaskRequest(BaseModel):
    """Request model for task processing endpoint."""
    task: str = Field(..., description="Natural language task to process", min_length=1)


class HealthResponse(BaseModel):
    """Response model for health check endpoint."""
    status: str = Field(..., description="Health status")
    tools: list[str] = Field(..., description="List of registered tools")


@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.
    
    Returns the current status of the API and list of registered tools.
    """
    return HealthResponse(
        status="healthy",
        tools=tool_registry.list_tools() if tool_registry else []
    )


@app.post("/api/task", response_model=VerifiedOutput)
async def process_task_endpoint(request: TaskRequest, req: Request):
    """
    Process a natural language task.
    
    Accepts a task in natural language and returns structured results
    after processing through the Planner, Executor, and Verifier agents.
    
    Args:
        request: TaskRequest containing the natural language task
        req: FastAPI Request object for extracting request metadata
        
    Returns:
        VerifiedOutput with structured results
        
    Raises:
        HTTPException: For validation errors or processing failures
    """
    # Generate request ID for tracking
    request_id = str(uuid.uuid4())[:8]
    
    try:
        result = process_task(request.task, request_id=request_id)
        return result
        
    except ValueError as e:
        logger.warning(f"[{request_id}] Invalid task request: {e}")
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Invalid Request",
                "message": str(e),
                "request_id": request_id,
                "help": "Please provide a valid natural language task between 1 and 5000 characters."
            }
        )
        
    except Exception as e:
        logger.error(f"[{request_id}] Task processing failed: {e}", exc_info=True)
        
        # Provide helpful error messages based on error type
        error_message = str(e)
        help_message = "Please try again. If the problem persists, check your API keys and network connection."
        
        if "API key" in error_message or "authentication" in error_message.lower():
            help_message = "Please check your GOOGLE_API_KEY in the .env file."
        elif "rate limit" in error_message.lower():
            help_message = "API rate limit exceeded. Please wait a moment and try again."
        elif "timeout" in error_message.lower():
            help_message = "Request timed out. Please try again or simplify your task."
        elif "connection" in error_message.lower():
            help_message = "Network connection error. Please check your internet connection."
        
        raise HTTPException(
            status_code=500,
            detail={
                "error": "Processing Failed",
                "message": error_message,
                "request_id": request_id,
                "help": help_message
            }
        )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler for unhandled errors.
    """
    request_id = str(uuid.uuid4())[:8]
    logger.error(f"[{request_id}] Unhandled exception: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "message": "An unexpected error occurred. Please try again later.",
            "request_id": request_id,
            "help": "If this error persists, please check the server logs for more details."
        }
    )


# CLI Interface

@click.command()
@click.argument('task', required=False)
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose logging')
def cli(task: str, verbose: bool):
    """
    AI Operations Assistant CLI
    
    Process natural language tasks from the command line.
    
    Example:
        python main.py "Find popular Python repositories and get weather in San Francisco"
    """
    # Set logging level
    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Verbose logging enabled")
    
    # If no task provided, prompt for input
    if not task:
        task = click.prompt("Enter your task")
    
    # Generate request ID for CLI
    request_id = str(uuid.uuid4())[:8]
    
    try:
        # Initialize components
        click.echo("=" * 80)
        click.echo("AI Operations Assistant - CLI Mode")
        click.echo("=" * 80)
        click.echo()
        click.echo("Initializing components...")
        
        initialize_components()
        
        click.echo()
        
        # Process task
        click.echo(f"Task: {task}")
        click.echo(f"Request ID: {request_id}")
        click.echo("-" * 80)
        
        result = process_task(task, request_id=request_id)
        
        # Display results
        click.echo()
        click.echo("=" * 80)
        click.echo("RESULTS")
        click.echo("=" * 80)
        click.echo()
        
        click.echo(f"Task: {result.task}")
        click.echo(f"Success: {'✓ Yes' if result.success else '✗ No'}")
        click.echo()
        
        if result.data:
            click.echo("Data:")
            import json
            click.echo(json.dumps(result.data, indent=2))
            click.echo()
        
        if result.missing_fields:
            click.echo(f"Missing Fields: {', '.join(result.missing_fields)}")
            click.echo()
        
        if result.warnings:
            click.echo("Warnings:")
            for warning in result.warnings:
                click.echo(f"  ⚠ {warning}")
            click.echo()
        
        if result.metadata:
            click.echo("Metadata:")
            import json
            click.echo(json.dumps(result.metadata, indent=2))
        
        click.echo()
        click.echo("=" * 80)
        
        # Exit with appropriate code
        sys.exit(0 if result.success else 1)
        
    except ValueError as e:
        click.echo()
        click.echo("=" * 80)
        click.echo("ERROR: Invalid Input", err=True)
        click.echo("=" * 80)
        click.echo(f"✗ {e}", err=True)
        click.echo()
        click.echo("Please provide a valid task and try again.", err=True)
        sys.exit(1)
        
    except Exception as e:
        click.echo()
        click.echo("=" * 80)
        click.echo("ERROR: Processing Failed", err=True)
        click.echo("=" * 80)
        click.echo(f"✗ {e}", err=True)
        click.echo()
        
        # Provide helpful hints based on error type
        error_str = str(e).lower()
        if "api key" in error_str or "google_api_key" in error_str:
            click.echo("Hint: Please check your GOOGLE_API_KEY in the .env file.", err=True)
        elif "openweather" in error_str:
            click.echo("Hint: Please check your OPENWEATHER_API_KEY in the .env file.", err=True)
        elif "rate limit" in error_str:
            click.echo("Hint: API rate limit exceeded. Please wait a moment and try again.", err=True)
        elif "connection" in error_str or "network" in error_str:
            click.echo("Hint: Please check your internet connection.", err=True)
        else:
            click.echo("Hint: Check the logs above for more details.", err=True)
        
        click.echo()
        
        if verbose:
            click.echo("Full traceback:", err=True)
            import traceback
            traceback.print_exc()
        else:
            click.echo("Run with --verbose flag for detailed error information.", err=True)
        
        sys.exit(1)


if __name__ == "__main__":
    cli()
