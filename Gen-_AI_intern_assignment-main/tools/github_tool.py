"""
GitHub API tool for the AI Operations Assistant.

This module provides integration with the GitHub API for repository search,
repository details, and other GitHub-related operations.
"""

import os
import logging
from typing import Any, Dict, Optional
import httpx
from tools.base import BaseTool
from models import ToolResult

logger = logging.getLogger(__name__)


class GitHubTool(BaseTool):
    """
    Tool for interacting with the GitHub API.
    
    Supports:
    - Searching repositories by query
    - Getting repository details (stars, description, language)
    - Optional authentication via GITHUB_TOKEN environment variable
    
    Example usage:
        >>> tool = GitHubTool()
        >>> result = tool.execute(action="search_repositories", query="python", limit=5)
        >>> print(result.data)
        {'repositories': [{'name': 'django', 'stars': 75000, ...}]}
    """
    
    BASE_URL = "https://api.github.com"
    TIMEOUT = 10.0
    MAX_RETRIES = 2
    
    def __init__(self):
        """Initialize the GitHub tool with optional authentication."""
        self._token = os.getenv("GITHUB_TOKEN")
        self._headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "AI-Operations-Assistant"
        }
        if self._token:
            self._headers["Authorization"] = f"token {self._token}"
            logger.info("GitHub tool initialized with authentication token")
        else:
            logger.info("GitHub tool initialized without authentication (rate limits apply)")
            logger.debug("Set GITHUB_TOKEN environment variable to increase rate limits")
    
    @property
    def name(self) -> str:
        """Return the tool name."""
        return "github"
    
    @property
    def description(self) -> str:
        """Return the tool description for LLM-based tool selection."""
        return (
            "GitHub API tool for searching repositories and getting repository details. "
            "Actions: 'search_repositories' (params: query, limit, sort), "
            "'get_repository_details' (params: owner, repo). "
            "Returns repository information including stars, description, language, and more."
        )
    
    def execute(self, **kwargs) -> ToolResult:
        """
        Execute a GitHub API operation.
        
        Args:
            action: The action to perform ('search_repositories' or 'get_repository_details')
            **kwargs: Action-specific parameters
        
        Returns:
            ToolResult with success status and data or error message
        """
        action = kwargs.get("action")
        
        if not action:
            logger.error("GitHub tool called without 'action' parameter")
            return ToolResult(
                success=False,
                error="Missing required parameter: 'action'"
            )
        
        logger.debug(f"Executing GitHub tool action: {action}")
        
        try:
            if action == "search_repositories":
                return self.search_repositories(**kwargs)
            elif action == "get_repository_details":
                return self.get_repository_details(**kwargs)
            else:
                logger.error(f"Unknown GitHub action: {action}")
                return ToolResult(
                    success=False,
                    error=f"Unknown action: '{action}'. Supported actions: 'search_repositories', 'get_repository_details'"
                )
        except Exception as e:
            logger.exception(f"Unexpected error in GitHub tool: {e}")
            return ToolResult(
                success=False,
                error=f"Unexpected error executing GitHub tool: {str(e)}"
            )
    
    def search_repositories(self, **kwargs) -> ToolResult:
        """
        Search for repositories on GitHub.
        
        Args:
            query: Search query string (required)
            limit: Maximum number of results to return (default: 10, max: 100)
            sort: Sort field ('stars', 'forks', 'updated') (default: 'stars')
        
        Returns:
            ToolResult with list of repositories
        """
        query = kwargs.get("query")
        if not query:
            logger.error("GitHub search called without 'query' parameter")
            return ToolResult(
                success=False,
                error="Missing required parameter: 'query'"
            )
        
        limit = min(kwargs.get("limit", 10), 100)
        sort = kwargs.get("sort", "stars")
        
        logger.info(f"Searching GitHub repositories: query='{query}', limit={limit}, sort={sort}")
        
        url = f"{self.BASE_URL}/search/repositories"
        params = {
            "q": query,
            "sort": sort,
            "order": "desc",
            "per_page": limit
        }
        
        # Attempt request with retry logic
        for attempt in range(self.MAX_RETRIES):
            try:
                logger.debug(f"GitHub API request attempt {attempt + 1}/{self.MAX_RETRIES}")
                
                with httpx.Client(timeout=self.TIMEOUT) as client:
                    response = client.get(url, headers=self._headers, params=params)
                    
                    # Handle rate limiting
                    if response.status_code == 403:
                        rate_limit_remaining = response.headers.get("X-RateLimit-Remaining", "0")
                        if rate_limit_remaining == "0":
                            logger.warning("GitHub API rate limit exceeded")
                            return ToolResult(
                                success=False,
                                error="GitHub API rate limit exceeded. Please try again later or add a GITHUB_TOKEN.",
                                metadata={"rate_limit_exceeded": True}
                            )
                    
                    # Handle other errors
                    if response.status_code != 200:
                        error_msg = f"GitHub API error: {response.status_code}"
                        try:
                            error_data = response.json()
                            error_msg += f" - {error_data.get('message', '')}"
                        except:
                            pass
                        
                        logger.warning(f"GitHub API error on attempt {attempt + 1}: {error_msg}")
                        
                        if attempt < self.MAX_RETRIES - 1:
                            continue  # Retry
                        
                        return ToolResult(
                            success=False,
                            error=error_msg,
                            metadata={"status_code": response.status_code}
                        )
                    
                    # Parse successful response
                    data = response.json()
                    repositories = []
                    
                    for item in data.get("items", []):
                        repositories.append({
                            "name": item.get("name"),
                            "full_name": item.get("full_name"),
                            "owner": item.get("owner", {}).get("login"),
                            "description": item.get("description"),
                            "stars": item.get("stargazers_count"),
                            "forks": item.get("forks_count"),
                            "language": item.get("language"),
                            "url": item.get("html_url"),
                            "created_at": item.get("created_at"),
                            "updated_at": item.get("updated_at")
                        })
                    
                    logger.info(f"✓ GitHub search successful: found {len(repositories)} repositories (total: {data.get('total_count', 0)})")
                    
                    return ToolResult(
                        success=True,
                        data={
                            "repositories": repositories,
                            "total_count": data.get("total_count", 0)
                        },
                        metadata={
                            "query": query,
                            "limit": limit,
                            "sort": sort,
                            "rate_limit_remaining": response.headers.get("X-RateLimit-Remaining")
                        }
                    )
            
            except httpx.TimeoutException:
                logger.warning(f"GitHub API timeout on attempt {attempt + 1}")
                if attempt < self.MAX_RETRIES - 1:
                    continue  # Retry
                return ToolResult(
                    success=False,
                    error=f"GitHub API request timed out after {self.TIMEOUT} seconds"
                )
            
            except httpx.RequestError as e:
                logger.warning(f"GitHub API request error on attempt {attempt + 1}: {e}")
                if attempt < self.MAX_RETRIES - 1:
                    continue  # Retry
                return ToolResult(
                    success=False,
                    error=f"GitHub API request failed: {str(e)}"
                )
        
        logger.error("GitHub API request failed after all retries")
        return ToolResult(
            success=False,
            error="Failed to complete GitHub API request after retries"
        )
    
    def get_repository_details(self, **kwargs) -> ToolResult:
        """
        Get detailed information about a specific repository.
        
        Args:
            owner: Repository owner username (required)
            repo: Repository name (required)
        
        Returns:
            ToolResult with repository details
        """
        owner = kwargs.get("owner")
        repo = kwargs.get("repo")
        
        if not owner or not repo:
            return ToolResult(
                success=False,
                error="Missing required parameters: 'owner' and 'repo'"
            )
        
        url = f"{self.BASE_URL}/repos/{owner}/{repo}"
        
        # Attempt request with retry logic
        for attempt in range(self.MAX_RETRIES):
            try:
                with httpx.Client(timeout=self.TIMEOUT) as client:
                    response = client.get(url, headers=self._headers)
                    
                    # Handle rate limiting
                    if response.status_code == 403:
                        rate_limit_remaining = response.headers.get("X-RateLimit-Remaining", "0")
                        if rate_limit_remaining == "0":
                            return ToolResult(
                                success=False,
                                error="GitHub API rate limit exceeded. Please try again later or add a GITHUB_TOKEN.",
                                metadata={"rate_limit_exceeded": True}
                            )
                    
                    # Handle not found
                    if response.status_code == 404:
                        return ToolResult(
                            success=False,
                            error=f"Repository '{owner}/{repo}' not found",
                            metadata={"status_code": 404}
                        )
                    
                    # Handle other errors
                    if response.status_code != 200:
                        error_msg = f"GitHub API error: {response.status_code}"
                        try:
                            error_data = response.json()
                            error_msg += f" - {error_data.get('message', '')}"
                        except:
                            pass
                        
                        if attempt < self.MAX_RETRIES - 1:
                            continue  # Retry
                        
                        return ToolResult(
                            success=False,
                            error=error_msg,
                            metadata={"status_code": response.status_code}
                        )
                    
                    # Parse successful response
                    data = response.json()
                    
                    repository_details = {
                        "name": data.get("name"),
                        "full_name": data.get("full_name"),
                        "owner": data.get("owner", {}).get("login"),
                        "description": data.get("description"),
                        "stars": data.get("stargazers_count"),
                        "forks": data.get("forks_count"),
                        "watchers": data.get("watchers_count"),
                        "language": data.get("language"),
                        "url": data.get("html_url"),
                        "homepage": data.get("homepage"),
                        "topics": data.get("topics", []),
                        "created_at": data.get("created_at"),
                        "updated_at": data.get("updated_at"),
                        "pushed_at": data.get("pushed_at"),
                        "size": data.get("size"),
                        "open_issues": data.get("open_issues_count"),
                        "license": data.get("license", {}).get("name") if data.get("license") else None,
                        "default_branch": data.get("default_branch"),
                        "is_fork": data.get("fork"),
                        "is_archived": data.get("archived")
                    }
                    
                    return ToolResult(
                        success=True,
                        data={"repository": repository_details},
                        metadata={
                            "owner": owner,
                            "repo": repo,
                            "rate_limit_remaining": response.headers.get("X-RateLimit-Remaining")
                        }
                    )
            
            except httpx.TimeoutException:
                if attempt < self.MAX_RETRIES - 1:
                    continue  # Retry
                return ToolResult(
                    success=False,
                    error=f"GitHub API request timed out after {self.TIMEOUT} seconds"
                )
            
            except httpx.RequestError as e:
                if attempt < self.MAX_RETRIES - 1:
                    continue  # Retry
                return ToolResult(
                    success=False,
                    error=f"GitHub API request failed: {str(e)}"
                )
        
        return ToolResult(
            success=False,
            error="Failed to complete GitHub API request after retries"
        )
