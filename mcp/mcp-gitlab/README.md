# GitLab MCP Server

A Model Context Protocol (MCP) server that provides read-only access to GitLab repositories for commit history analysis.

## Features

- 🔍 **List Projects** - Search and list accessible GitLab projects
- 📝 **Commit History** - Retrieve commit messages and metadata
- 🔎 **Commit Details** - Get detailed information about specific commits
- 📊 **Diff Analysis** - View code changes in commits
- 🌿 **Branch Management** - List and search branches
- 🏷️ **Tag Management** - List and search tags
- 👥 **Contributors** - View project contributors and their commit counts

## Installation

### Docker (Recommended)

```bash
cd mcp/mcp-gitlab
docker build -t mcp-gitlab .
docker run -d -p 8080:8080 \
  -e GITLAB_HOST=https://gitlab.com/ \
  --name mcp-gitlab \
  mcp-gitlab
```

### Local Development

```bash
cd mcp/mcp-gitlab
pip install uv
uv sync
uv run mcp-gitlab --transport sse
```

## Configuration

### Environment Variables

- `GITLAB_HOST` - GitLab instance URL (default: `https://gitlab.com/`)
- `PORT` - HTTP server port (default: `8080`)

### Authentication

GitLab MCP server requires a GitLab Personal Access Token with **read_api** scope.

**Creating a Personal Access Token:**

1. Go to GitLab → Settings → Access Tokens
2. Create a new token with `read_api` scope
3. Copy the generated token
4. Pass it via `PRIVATE-TOKEN` header in requests

## Usage

### HTTP/SSE API

#### List Tools

```bash
curl -X POST http://localhost:8080/tools/list
```

#### Call a Tool

```bash
curl -X POST http://localhost:8080/tools/call \
  -H "PRIVATE-TOKEN: your-gitlab-token" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "gitlab_get_commits",
    "arguments": {
      "project_id": "gitlab-org/gitlab",
      "per_page": 10
    }
  }'
```

## Available Tools

### 1. gitlab_list_projects

List all accessible projects.

**Arguments:**
- `search` (optional): Search query to filter projects
- `archived` (optional): Include archived projects (default: false)
- `page` (optional): Page number (default: 1)
- `per_page` (optional): Results per page (default: 20, max: 100)

### 2. gitlab_get_commits

Get commits from a specific project.

**Arguments:**
- `project_id` (required): Project ID or URL-encoded path (e.g., 'gitlab-org/gitlab')
- `ref_name` (optional): Branch, tag or commit SHA
- `since` (optional): ISO 8601 date string (e.g., '2024-01-01T00:00:00Z')
- `until` (optional): ISO 8601 date string
- `path` (optional): File path to filter commits
- `all` (optional): Retrieve every commit (default: false)
- `page` (optional): Page number (default: 1)
- `per_page` (optional): Results per page (default: 20, max: 100)

### 3. gitlab_get_commit

Get detailed information about a specific commit.

**Arguments:**
- `project_id` (required): Project ID or URL-encoded path
- `commit_sha` (required): The commit hash or branch/tag name

### 4. gitlab_get_commit_diff

Get the diff of a specific commit.

**Arguments:**
- `project_id` (required): Project ID or URL-encoded path
- `commit_sha` (required): The commit hash

### 5. gitlab_get_branches

List branches of a project.

**Arguments:**
- `project_id` (required): Project ID or URL-encoded path
- `search` (optional): Search term to filter branches
- `page` (optional): Page number (default: 1)
- `per_page` (optional): Results per page (default: 20, max: 100)

### 6. gitlab_get_tags

List tags of a project.

**Arguments:**
- `project_id` (required): Project ID or URL-encoded path
- `search` (optional): Search term to filter tags
- `page` (optional): Page number (default: 1)
- `per_page` (optional): Results per page (default: 20, max: 100)

### 7. gitlab_get_contributors

List contributors of a project.

**Arguments:**
- `project_id` (required): Project ID or URL-encoded path
- `page` (optional): Page number (default: 1)
- `per_page` (optional): Results per page (default: 20, max: 100)

## Security

- **Read-only**: This MCP server only provides read access to GitLab
- **Token-based auth**: Requires GitLab Personal Access Token with `read_api` scope
- **No write operations**: Cannot create, update, or delete any GitLab resources

## Architecture

```
┌─────────────────┐
│   Backend       │
│  (LangChain)    │
└────────┬────────┘
         │ HTTP/SSE
         │
┌────────▼────────┐
│  GitLab MCP     │
│    Server       │
└────────┬────────┘
         │ GitLab API
         │
┌────────▼────────┐
│     GitLab      │
│   (gitlab.com)  │
└─────────────────┘
```

## License

MIT License

## Author

Small-goliath
