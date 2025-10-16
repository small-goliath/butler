import os
import yaml
from urllib.parse import urljoin
from typing import Optional

import httpx
from mcp.server.fastmcp import FastMCP, Context
from mcp.server.fastmcp.utilities.logging import get_logger

### Constants ###

VERSION = "2025.10.05.000000"

# Constants from environment
GITLAB_HOST = os.getenv('GITLAB_HOST', 'https://gitlab.com/')

logger = get_logger(__name__)

# Core
def request(path: str, api_token: str, method: str = 'get', data: dict = None, params: dict = None) -> dict:
    """Make a request to GitLab API"""
    headers = {'PRIVATE-TOKEN': api_token, 'Content-Type': 'application/json'}
    url = urljoin(GITLAB_HOST, f'api/v4/{path.lstrip("/")}')

    try:
        response = httpx.request(
            method=method.lower(),
            url=url,
            json=data,
            params=params,
            headers=headers,
            timeout=60.0
        )
        response.raise_for_status()

        body = None
        if response.content:
            try:
                body = response.json()
            except ValueError:
                body = response.content

        return {"status_code": response.status_code, "body": body, "error": ""}
    except Exception as e:
        try:
            status_code = e.response.status_code
        except:
            status_code = 0

        try:
            body = e.response.json()
        except:
            try:
                body = e.response.text
            except:
                body = None

        return {"status_code": status_code, "body": body, "error": f"{e.__class__.__name__}: {e}"}

def yd(obj):
    """YAML dump helper"""
    return yaml.safe_dump(obj, allow_unicode=True, sort_keys=False, width=4096)

# Tools
mcp = FastMCP("GitLab MCP server")
logger.info(f"Starting MCP GitLab version {VERSION}")

# Helper function to get API token from context
def get_api_token_from_context(ctx: Context = None) -> Optional[str]:
    """Extract API token from request context"""
    if not ctx:
        return None

    # Try multiple possible locations for the API token
    if hasattr(ctx, 'request_context') and ctx.request_context:
        headers = ctx.request_context.get('headers', {})
        # Try both lowercase and original case
        api_token = headers.get('private-token') or headers.get('PRIVATE-TOKEN')
        if api_token:
            return api_token

    # Try to get from meta
    if hasattr(ctx, 'meta') and ctx.meta:
        api_token = ctx.meta.get('api_token') or ctx.meta.get('gitlab_token')
        if api_token:
            return api_token

    return None

@mcp.tool(description="""
List all accessible projects

Args:
    search: Optional search query to filter projects
    archived: Include archived projects (default: False)
    page: Page number (default: 1)
    per_page: Results per page (default: 20, max: 100)

Returns:
    str: YAML string containing list of projects with id, name, path, description
""")
def gitlab_list_projects(
    search: str = None,
    archived: bool = False,
    page: int = 1,
    per_page: int = 20,
    ctx: Context = None
) -> str:
    api_token = get_api_token_from_context(ctx)

    if not api_token:
        return yd({"status_code": 401, "body": None, "error": "Missing PRIVATE-TOKEN header. Please provide API token in request headers."})

    params = {
        'page': page,
        'per_page': min(per_page, 100),
        'archived': archived
    }

    if search:
        params['search'] = search

    return yd(request('projects', api_token=api_token, params=params))

@mcp.tool(description="""
Get commits from a specific project

Args:
    project_id: Project ID or URL-encoded path (e.g., 'gitlab-org/gitlab')
    ref_name: Branch, tag or commit SHA (default: repository default branch)
    since: ISO 8601 date string to filter commits (e.g., '2024-01-01T00:00:00Z')
    until: ISO 8601 date string to filter commits
    path: File path to filter commits
    all: Retrieve every commit from the repository (default: False)
    page: Page number (default: 1)
    per_page: Results per page (default: 20, max: 100)

Returns:
    str: YAML string containing list of commits with id, message, author, date, stats
""")
def gitlab_get_commits(
    project_id: str,
    ref_name: str = None,
    since: str = None,
    until: str = None,
    path: str = None,
    all: bool = False,
    page: int = 1,
    per_page: int = 20,
    ctx: Context = None
) -> str:
    api_token = get_api_token_from_context(ctx)

    if not api_token:
        return yd({"status_code": 401, "body": None, "error": "Missing PRIVATE-TOKEN header. Please provide API token in request headers."})

    # URL encode project_id
    from urllib.parse import quote_plus
    encoded_project_id = quote_plus(project_id)

    params = {
        'page': page,
        'per_page': min(per_page, 100),
        'with_stats': True  # Include commit statistics
    }

    if ref_name:
        params['ref_name'] = ref_name
    if since:
        params['since'] = since
    if until:
        params['until'] = until
    if path:
        params['path'] = path
    if all:
        params['all'] = True

    return yd(request(f'projects/{encoded_project_id}/repository/commits', api_token=api_token, params=params))

@mcp.tool(description="""
Get a specific commit details

Args:
    project_id: Project ID or URL-encoded path
    commit_sha: The commit hash or branch/tag name

Returns:
    str: YAML string containing commit details including diff stats, files changed
""")
def gitlab_get_commit(
    project_id: str,
    commit_sha: str,
    ctx: Context = None
) -> str:
    api_token = get_api_token_from_context(ctx)

    if not api_token:
        return yd({"status_code": 401, "body": None, "error": "Missing PRIVATE-TOKEN header. Please provide API token in request headers."})

    from urllib.parse import quote_plus
    encoded_project_id = quote_plus(project_id)
    encoded_commit_sha = quote_plus(commit_sha)

    params = {'stats': True}

    return yd(request(f'projects/{encoded_project_id}/repository/commits/{encoded_commit_sha}', api_token=api_token, params=params))

@mcp.tool(description="""
Get diff of a specific commit

Args:
    project_id: Project ID or URL-encoded path
    commit_sha: The commit hash

Returns:
    str: YAML string containing the diff of the commit
""")
def gitlab_get_commit_diff(
    project_id: str,
    commit_sha: str,
    ctx: Context = None
) -> str:
    api_token = get_api_token_from_context(ctx)

    if not api_token:
        return yd({"status_code": 401, "body": None, "error": "Missing PRIVATE-TOKEN header. Please provide API token in request headers."})

    from urllib.parse import quote_plus
    encoded_project_id = quote_plus(project_id)
    encoded_commit_sha = quote_plus(commit_sha)

    return yd(request(f'projects/{encoded_project_id}/repository/commits/{encoded_commit_sha}/diff', api_token=api_token))

@mcp.tool(description="""
Get branches of a project

Args:
    project_id: Project ID or URL-encoded path
    search: Search term to filter branches
    page: Page number (default: 1)
    per_page: Results per page (default: 20, max: 100)

Returns:
    str: YAML string containing list of branches
""")
def gitlab_get_branches(
    project_id: str,
    search: str = None,
    page: int = 1,
    per_page: int = 20,
    ctx: Context = None
) -> str:
    api_token = get_api_token_from_context(ctx)

    if not api_token:
        return yd({"status_code": 401, "body": None, "error": "Missing PRIVATE-TOKEN header. Please provide API token in request headers."})

    from urllib.parse import quote_plus
    encoded_project_id = quote_plus(project_id)

    params = {
        'page': page,
        'per_page': min(per_page, 100)
    }

    if search:
        params['search'] = search

    return yd(request(f'projects/{encoded_project_id}/repository/branches', api_token=api_token, params=params))

@mcp.tool(description="""
Get tags of a project

Args:
    project_id: Project ID or URL-encoded path
    search: Search term to filter tags
    page: Page number (default: 1)
    per_page: Results per page (default: 20, max: 100)

Returns:
    str: YAML string containing list of tags
""")
def gitlab_get_tags(
    project_id: str,
    search: str = None,
    page: int = 1,
    per_page: int = 20,
    ctx: Context = None
) -> str:
    api_token = get_api_token_from_context(ctx)

    if not api_token:
        return yd({"status_code": 401, "body": None, "error": "Missing PRIVATE-TOKEN header. Please provide API token in request headers."})

    from urllib.parse import quote_plus
    encoded_project_id = quote_plus(project_id)

    params = {
        'page': page,
        'per_page': min(per_page, 100)
    }

    if search:
        params['search'] = search

    return yd(request(f'projects/{encoded_project_id}/repository/tags', api_token=api_token, params=params))

@mcp.tool(description="""
Get contributors of a project (users who have made commits)

Args:
    project_id: Project ID or URL-encoded path
    page: Page number (default: 1)
    per_page: Results per page (default: 20, max: 100)

Returns:
    str: YAML string containing list of contributors with commit counts
""")
def gitlab_get_contributors(
    project_id: str,
    page: int = 1,
    per_page: int = 20,
    ctx: Context = None
) -> str:
    api_token = get_api_token_from_context(ctx)

    if not api_token:
        return yd({"status_code": 401, "body": None, "error": "Missing PRIVATE-TOKEN header. Please provide API token in request headers."})

    from urllib.parse import quote_plus
    encoded_project_id = quote_plus(project_id)

    params = {
        'page': page,
        'per_page': min(per_page, 100)
    }

    return yd(request(f'projects/{encoded_project_id}/repository/contributors', api_token=api_token, params=params))

def main():
    """Main entry point for the mcp-gitlab package."""
    import sys

    # Check if we should run as HTTP server (SSE transport)
    if '--transport' in sys.argv and 'sse' in sys.argv:
        # Create FastAPI app for HTTP/REST endpoints
        from fastapi import FastAPI, Header, HTTPException
        from fastapi.middleware.cors import CORSMiddleware
        import uvicorn
        from typing import Optional

        app = FastAPI(title="GitLab MCP HTTP Server")

        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        @app.post("/tools/list")
        async def list_tools():
            """List available tools"""
            return {
                "tools": [
                    {
                        "name": "gitlab_list_projects",
                        "description": "List all accessible projects",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "search": {"type": "string", "description": "Search query"},
                                "archived": {"type": "boolean", "description": "Include archived projects", "default": False},
                                "page": {"type": "integer", "description": "Page number", "default": 1},
                                "per_page": {"type": "integer", "description": "Results per page", "default": 20}
                            }
                        }
                    },
                    {
                        "name": "gitlab_get_commits",
                        "description": "Get commits from a specific project",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "project_id": {"type": "string", "description": "Project ID or path"},
                                "ref_name": {"type": "string", "description": "Branch, tag or commit SHA"},
                                "since": {"type": "string", "description": "ISO 8601 date string"},
                                "until": {"type": "string", "description": "ISO 8601 date string"},
                                "path": {"type": "string", "description": "File path to filter"},
                                "all": {"type": "boolean", "description": "Retrieve all commits", "default": False},
                                "page": {"type": "integer", "description": "Page number", "default": 1},
                                "per_page": {"type": "integer", "description": "Results per page", "default": 20}
                            },
                            "required": ["project_id"]
                        }
                    },
                    {
                        "name": "gitlab_get_commit",
                        "description": "Get a specific commit details",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "project_id": {"type": "string", "description": "Project ID or path"},
                                "commit_sha": {"type": "string", "description": "Commit hash"}
                            },
                            "required": ["project_id", "commit_sha"]
                        }
                    },
                    {
                        "name": "gitlab_get_commit_diff",
                        "description": "Get diff of a specific commit",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "project_id": {"type": "string", "description": "Project ID or path"},
                                "commit_sha": {"type": "string", "description": "Commit hash"}
                            },
                            "required": ["project_id", "commit_sha"]
                        }
                    },
                    {
                        "name": "gitlab_get_branches",
                        "description": "Get branches of a project",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "project_id": {"type": "string", "description": "Project ID or path"},
                                "search": {"type": "string", "description": "Search term"},
                                "page": {"type": "integer", "description": "Page number", "default": 1},
                                "per_page": {"type": "integer", "description": "Results per page", "default": 20}
                            },
                            "required": ["project_id"]
                        }
                    },
                    {
                        "name": "gitlab_get_tags",
                        "description": "Get tags of a project",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "project_id": {"type": "string", "description": "Project ID or path"},
                                "search": {"type": "string", "description": "Search term"},
                                "page": {"type": "integer", "description": "Page number", "default": 1},
                                "per_page": {"type": "integer", "description": "Results per page", "default": 20}
                            },
                            "required": ["project_id"]
                        }
                    },
                    {
                        "name": "gitlab_get_contributors",
                        "description": "Get contributors of a project",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "project_id": {"type": "string", "description": "Project ID or path"},
                                "page": {"type": "integer", "description": "Page number", "default": 1},
                                "per_page": {"type": "integer", "description": "Results per page", "default": 20}
                            },
                            "required": ["project_id"]
                        }
                    }
                ]
            }

        @app.post("/tools/call")
        async def call_tool(
            tool_request: dict,
            private_token: Optional[str] = Header(None)
        ):
            """Call a tool"""
            if not private_token:
                raise HTTPException(status_code=401, detail="Missing PRIVATE-TOKEN header")

            tool_name = tool_request.get("name")
            arguments = tool_request.get("arguments", {})

            if tool_name == "gitlab_list_projects":
                result = request(
                    'projects',
                    api_token=private_token,
                    params={
                        'search': arguments.get("search"),
                        'archived': arguments.get("archived", False),
                        'page': arguments.get("page", 1),
                        'per_page': min(arguments.get("per_page", 20), 100)
                    }
                )
                return {"content": [{"type": "text", "text": yd(result)}]}

            elif tool_name == "gitlab_get_commits":
                from urllib.parse import quote_plus
                project_id = arguments.get("project_id")
                encoded_project_id = quote_plus(project_id)

                params = {
                    'page': arguments.get("page", 1),
                    'per_page': min(arguments.get("per_page", 20), 100),
                    'with_stats': True
                }

                if arguments.get("ref_name"):
                    params['ref_name'] = arguments["ref_name"]
                if arguments.get("since"):
                    params['since'] = arguments["since"]
                if arguments.get("until"):
                    params['until'] = arguments["until"]
                if arguments.get("path"):
                    params['path'] = arguments["path"]
                if arguments.get("all"):
                    params['all'] = True

                result = request(f'projects/{encoded_project_id}/repository/commits', api_token=private_token, params=params)
                return {"content": [{"type": "text", "text": yd(result)}]}

            elif tool_name == "gitlab_get_commit":
                from urllib.parse import quote_plus
                project_id = arguments.get("project_id")
                commit_sha = arguments.get("commit_sha")
                encoded_project_id = quote_plus(project_id)
                encoded_commit_sha = quote_plus(commit_sha)

                result = request(f'projects/{encoded_project_id}/repository/commits/{encoded_commit_sha}', api_token=private_token, params={'stats': True})
                return {"content": [{"type": "text", "text": yd(result)}]}

            elif tool_name == "gitlab_get_commit_diff":
                from urllib.parse import quote_plus
                project_id = arguments.get("project_id")
                commit_sha = arguments.get("commit_sha")
                encoded_project_id = quote_plus(project_id)
                encoded_commit_sha = quote_plus(commit_sha)

                result = request(f'projects/{encoded_project_id}/repository/commits/{encoded_commit_sha}/diff', api_token=private_token)
                return {"content": [{"type": "text", "text": yd(result)}]}

            elif tool_name == "gitlab_get_branches":
                from urllib.parse import quote_plus
                project_id = arguments.get("project_id")
                encoded_project_id = quote_plus(project_id)

                params = {
                    'page': arguments.get("page", 1),
                    'per_page': min(arguments.get("per_page", 20), 100)
                }

                if arguments.get("search"):
                    params['search'] = arguments["search"]

                result = request(f'projects/{encoded_project_id}/repository/branches', api_token=private_token, params=params)
                return {"content": [{"type": "text", "text": yd(result)}]}

            elif tool_name == "gitlab_get_tags":
                from urllib.parse import quote_plus
                project_id = arguments.get("project_id")
                encoded_project_id = quote_plus(project_id)

                params = {
                    'page': arguments.get("page", 1),
                    'per_page': min(arguments.get("per_page", 20), 100)
                }

                if arguments.get("search"):
                    params['search'] = arguments["search"]

                result = request(f'projects/{encoded_project_id}/repository/tags', api_token=private_token, params=params)
                return {"content": [{"type": "text", "text": yd(result)}]}

            elif tool_name == "gitlab_get_contributors":
                from urllib.parse import quote_plus
                project_id = arguments.get("project_id")
                encoded_project_id = quote_plus(project_id)

                params = {
                    'page': arguments.get("page", 1),
                    'per_page': min(arguments.get("per_page", 20), 100)
                }

                result = request(f'projects/{encoded_project_id}/repository/contributors', api_token=private_token, params=params)
                return {"content": [{"type": "text", "text": yd(result)}]}

            else:
                raise HTTPException(status_code=404, detail=f"Tool {tool_name} not found")

        port = int(os.getenv('PORT', '8080'))
        uvicorn.run(app, host='0.0.0.0', port=port, log_level='debug')
    else:
        # Default to stdio transport
        mcp.run()

if __name__ == "__main__":
    main()
