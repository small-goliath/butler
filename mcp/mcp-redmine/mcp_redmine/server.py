import os
import yaml
import pathlib
import json
from urllib.parse import urljoin
from typing import Optional

import httpx
from mcp.server.fastmcp import FastMCP, Context
from mcp.server.fastmcp.utilities.logging import get_logger

### Constants ###

VERSION = "2025.09.03.141435"

# Load OpenAPI spec
current_dir = pathlib.Path(__file__).parent
with open(current_dir / 'redmine_openapi.yml') as f:
    SPEC = yaml.safe_load(f)

# Constants from environment
REDMINE_URL = os.environ['REDMINE_URL']
if "REDMINE_REQUEST_INSTRUCTIONS" in os.environ:
    with open(os.environ["REDMINE_REQUEST_INSTRUCTIONS"]) as f:
        REDMINE_REQUEST_INSTRUCTIONS = f.read()
else:
    REDMINE_REQUEST_INSTRUCTIONS = ""


# Core
def request(path: str, api_key: str, method: str = 'get', data: dict = None, params: dict = None,
            content_type: str = 'application/json', content: bytes = None) -> dict:
    headers = {'X-Redmine-API-Key': api_key, 'Content-Type': content_type}
    url = urljoin(REDMINE_URL, path.lstrip('/'))

    try:
        response = httpx.request(method=method.lower(), url=url, json=data, params=params, headers=headers,
                                 content=content, timeout=60.0)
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
    # Allow direct Unicode output, prevent line wrapping for long lines, and avoid automatic key sorting.
    return yaml.safe_dump(obj, allow_unicode=True, sort_keys=False, width=4096)


# Tools
mcp = FastMCP("Redmine MCP server")
get_logger(__name__).info(f"Starting MCP Redmine version {VERSION}")

# Helper function to get API key from context
def get_api_key_from_context(ctx: Context = None) -> Optional[str]:
    """Extract API key from request context"""
    if not ctx:
        return None

    # Try multiple possible locations for the API key
    if hasattr(ctx, 'request_context') and ctx.request_context:
        headers = ctx.request_context.get('headers', {})
        # Try both lowercase and original case
        api_key = headers.get('x-redmine-api-key') or headers.get('X-Redmine-API-Key')
        if api_key:
            return api_key

    # Try to get from meta
    if hasattr(ctx, 'meta') and ctx.meta:
        api_key = ctx.meta.get('api_key') or ctx.meta.get('redmine_api_key')
        if api_key:
            return api_key

    return None

@mcp.tool(description="""
Make a request to the Redmine API

Args:
    path: API endpoint path (e.g. '/issues.json')
    method: HTTP method to use (default: 'get')
    data: Dictionary for request body (for POST/PUT)
    params: Dictionary for query parameters

Returns:
    str: YAML string containing response status code, body and error message

{}""".format(REDMINE_REQUEST_INSTRUCTIONS).strip())

def redmine_request(path: str, method: str = 'get', data: dict = None, params: dict = None, ctx: Context = None) -> str:
    # Get API key from context
    api_key = get_api_key_from_context(ctx)

    if not api_key:
        return yd({"status_code": 401, "body": None, "error": "Missing X-Redmine-API-Key header. Please provide API key in request headers."})

    return yd(request(path, api_key=api_key, method=method, data=data, params=params))

@mcp.tool(description="""
    Return a list of available API paths from OpenAPI spec
    
    Retrieves all endpoint paths defined in the Redmine OpenAPI specification. Remember that you can use the
    redmine_paths_info tool to get the full specfication for a path.
    
    Returns:
        str: YAML string containing a list of path templates (e.g. '/issues.json')
    """)
def redmine_paths_list() -> str:
    return yd(list(SPEC['paths'].keys()))

@mcp.tool(description="""
    Get full path information for given path templates
    
    Args:
        path_templates: List of path templates (e.g. ['/issues.json', '/projects.json'])
        
    Returns:
        str: YAML string containing API specifications for the requested paths
    """)
def redmine_paths_info(path_templates: list) -> str:
    info = {}
    for path in path_templates:
        if path in SPEC['paths']:
            info[path] = SPEC['paths'][path]

    return yd(info)

@mcp.tool(description="""
    Upload a file to Redmine and get a token for attachment

    Args:
        file_path: Fully qualified path to the file to upload
        filename: Optional custom filename (if not provided, uses basename of file_path)
        description: Optional description for the file

    Returns:
        str: YAML string containing response status code, body and error message
             The body contains the attachment token
    """)
def redmine_upload(file_path: str, filename: str = None, description: str = None, ctx: Context = None) -> str:
    try:
        # Get API key from context
        api_key = get_api_key_from_context(ctx)

        if not api_key:
            return yd({"status_code": 401, "body": None, "error": "Missing X-Redmine-API-Key header. Please provide API key in request headers."})

        path = pathlib.Path(file_path).expanduser()
        assert path.is_absolute(), f"Path must be fully qualified, got: {file_path}"
        assert path.exists(), f"File does not exist: {file_path}"

        params = {'filename': filename or path.name}
        if description:
            params['description'] = description

        with open(path, 'rb') as f:
            file_content = f.read()

        result = request(path='uploads.json', api_key=api_key, method='post', params=params,
                         content_type='application/octet-stream', content=file_content)
        return yd(result)
    except Exception as e:
        return yd({"status_code": 0, "body": None, "error": f"{e.__class__.__name__}: {e}"})

@mcp.tool(description="""
    Download an attachment from Redmine and save it to a local file

    Args:
        attachment_id: The ID of the attachment to download
        save_path: Fully qualified path where the file should be saved to
        filename: Optional filename to use for the attachment. If not provided,
                 will be determined from attachment data or URL

    Returns:
        str: YAML string containing download status, file path, and any error messages
    """)
def redmine_download(attachment_id: int, save_path: str, filename: str = None, ctx: Context = None) -> str:
    try:
        # Get API key from context
        api_key = get_api_key_from_context(ctx)

        if not api_key:
            return yd({"status_code": 401, "body": None, "error": "Missing X-Redmine-API-Key header. Please provide API key in request headers."})

        path = pathlib.Path(save_path).expanduser()
        assert path.is_absolute(), f"Path must be fully qualified, got: {save_path}"
        assert not path.is_dir(), f"Path can't be a directory, got: {save_path}"

        if not filename:
            attachment_response = request(f"attachments/{attachment_id}.json", api_key=api_key, method="get")
            if attachment_response["status_code"] != 200:
                return yd(attachment_response)

            filename = attachment_response["body"]["attachment"]["filename"]

        response = request(f"attachments/download/{attachment_id}/{filename}", api_key=api_key, method="get",
                           content_type="application/octet-stream")
        if response["status_code"] != 200 or not response["body"]:
            return yd(response)

        with open(path, 'wb') as f:
            f.write(response["body"])

        return yd({"status_code": 200, "body": {"saved_to": str(path), "filename": filename}, "error": ""})
    except Exception as e:
        return yd({"status_code": 0, "body": None, "error": f"{e.__class__.__name__}: {e}"})

def main():
    """Main entry point for the mcp-redmine package."""
    import sys

    # Check if we should run as HTTP server (SSE transport)
    if '--transport' in sys.argv and 'sse' in sys.argv:
        # Create FastAPI app for HTTP/REST endpoints
        from fastapi import FastAPI, Header, HTTPException
        from fastapi.middleware.cors import CORSMiddleware
        import uvicorn
        from typing import Optional

        app = FastAPI(title="Redmine MCP HTTP Server")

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
                        "name": "redmine_request",
                        "description": "Make a request to the Redmine API",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "path": {"type": "string", "description": "API endpoint path"},
                                "method": {"type": "string", "description": "HTTP method", "default": "get"},
                                "data": {"type": "object", "description": "Request body"},
                                "params": {"type": "object", "description": "Query parameters"}
                            },
                            "required": ["path"]
                        }
                    },
                    {
                        "name": "redmine_paths_list",
                        "description": "Return a list of available API paths from OpenAPI spec",
                        "inputSchema": {"type": "object", "properties": {}}
                    },
                    {
                        "name": "redmine_paths_info",
                        "description": "Get full path information for given path templates",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "path_templates": {"type": "array", "items": {"type": "string"}}
                            },
                            "required": ["path_templates"]
                        }
                    },
                    {
                        "name": "redmine_upload",
                        "description": "Upload a file to Redmine and get a token for attachment",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "file_path": {"type": "string", "description": "Path to file to upload"},
                                "filename": {"type": "string", "description": "Custom filename (optional, uses basename if not provided)"},
                                "description": {"type": "string", "description": "Optional file description"}
                            },
                            "required": ["file_path"]
                        }
                    },
                    {
                        "name": "redmine_download",
                        "description": "Download an attachment from Redmine",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "attachment_id": {"type": "integer"},
                                "save_path": {"type": "string"},
                                "filename": {"type": "string"}
                            },
                            "required": ["attachment_id", "save_path"]
                        }
                    }
                ]
            }

        @app.post("/tools/call")
        async def call_tool(
            tool_request: dict,
            x_redmine_api_key: Optional[str] = Header(None)
        ):
            """Call a tool"""
            if not x_redmine_api_key:
                raise HTTPException(status_code=401, detail="Missing X-Redmine-API-Key header")

            tool_name = tool_request.get("name")
            arguments = tool_request.get("arguments", {})

            if tool_name == "redmine_request":
                data_arg = arguments.get("data")
                if isinstance(data_arg, str) and data_arg.strip():
                    try:
                        data_arg = json.loads(data_arg)
                    except json.JSONDecodeError:
                        pass

                result = request(
                    path=arguments.get("path"),
                    api_key=x_redmine_api_key,
                    method=arguments.get("method", "get"),
                    data=data_arg,
                    params=arguments.get("params")
                )
                return {"content": [{"type": "text", "text": yd(result)}]}

            elif tool_name == "redmine_paths_list":
                result = list(SPEC['paths'].keys())
                return {"content": [{"type": "text", "text": yd(result)}]}

            elif tool_name == "redmine_paths_info":
                path_templates = arguments.get("path_templates", [])
                info = {}
                for path in path_templates:
                    if path in SPEC['paths']:
                        info[path] = SPEC['paths'][path]
                return {"content": [{"type": "text", "text": yd(info)}]}

            elif tool_name == "redmine_upload":
                try:
                    file_path = arguments.get("file_path")
                    file_content_hex = arguments.get("file_content")
                    filename = arguments.get("filename")

                    if file_content_hex and filename:
                        file_content = bytes.fromhex(file_content_hex)
                        params = {'filename': filename}
                    elif file_path:
                        path = pathlib.Path(file_path).expanduser()

                        if not path.is_absolute():
                            raise ValueError(f"Path must be fully qualified, got: {file_path}")
                        if not path.exists():
                            raise ValueError(f"File does not exist: {file_path}")

                        params = {'filename': filename or path.name}
                        with open(path, 'rb') as f:
                            file_content = f.read()
                    else:
                        raise ValueError("Either file_path or (file_content + filename) must be provided")

                    if arguments.get("description"):
                        params['description'] = arguments["description"]

                    result = request(path='uploads.json', api_key=x_redmine_api_key, method='post',
                                   params=params, content_type='application/octet-stream', content=file_content)
                    return {"content": [{"type": "text", "text": yd(result)}]}
                except Exception as e:
                    error_result = {"status_code": 0, "body": None, "error": f"{e.__class__.__name__}: {e}"}
                    return {"content": [{"type": "text", "text": yd(error_result)}]}

            elif tool_name == "redmine_download":
                try:
                    attachment_id = arguments.get("attachment_id")
                    save_path = arguments.get("save_path")
                    filename = arguments.get("filename")
                    return_binary = arguments.get("return_binary", False)

                    if not filename:
                        attachment_response = request(f"attachments/{attachment_id}.json", api_key=x_redmine_api_key, method="get")
                        if attachment_response["status_code"] != 200:
                            return {"content": [{"type": "text", "text": yd(attachment_response)}]}
                        filename = attachment_response["body"]["attachment"]["filename"]

                    response = request(f"attachments/download/{attachment_id}/{filename}", api_key=x_redmine_api_key,
                                     method="get", content_type="application/octet-stream")
                    if response["status_code"] != 200 or not response["body"]:
                        return {"content": [{"type": "text", "text": yd(response)}]}

                    if return_binary:
                        file_content_hex = response["body"].hex()
                        result = {
                            "status_code": 200,
                            "body": {
                                "file_content": file_content_hex,
                                "filename": filename
                            },
                            "error": ""
                        }
                        return {"content": [{"type": "text", "text": yd(result)}]}

                    if save_path:
                        path = pathlib.Path(save_path).expanduser()
                        assert path.is_absolute(), f"Path must be fully qualified"
                        assert not path.is_dir(), f"Path can't be a directory"

                        with open(path, 'wb') as f:
                            f.write(response["body"])

                        result = {"status_code": 200, "body": {"saved_to": str(path), "filename": filename}, "error": ""}
                        return {"content": [{"type": "text", "text": yd(result)}]}
                    else:
                        raise ValueError("Either save_path or return_binary=True must be provided")
                except Exception as e:
                    error_result = {"status_code": 0, "body": None, "error": f"{e.__class__.__name__}: {e}"}
                    return {"content": [{"type": "text", "text": yd(error_result)}]}

            else:
                raise HTTPException(status_code=404, detail=f"Tool {tool_name} not found")

        port = int(os.getenv('PORT', '8080'))
        uvicorn.run(app, host='0.0.0.0', port=port, log_level='debug')
    else:
        # Default to stdio transport
        mcp.run()

if __name__ == "__main__":
    main()
