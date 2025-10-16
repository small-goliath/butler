import os
import json
from typing import Dict, Optional, Any

from google.oauth2.credentials import Credentials
from google.oauth2.service_account import Credentials as ServiceAccountCredentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaIoBaseDownload, MediaFileUpload

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.utilities.logging import get_logger

VERSION = "2025.09.24.120000"

SCOPES = ['https://www.googleapis.com/auth/drive']

logger = get_logger(__name__)

class GoogleDriveClient:
    def __init__(self, credentials_json: Optional[str] = None, credentials_file: Optional[str] = None, token_file: Optional[str] = None):
        self.credentials_json = credentials_json
        self.credentials_file = credentials_file or 'credentials.json'
        self.token_file = token_file or 'token.json'
        self.service = None

    def authenticate(self):
        creds = None

        logger.info(f"인증 시작 - credentials_json 존재: {bool(self.credentials_json)}")

        # 1. JSON 문자열로 전달된 인증 정보 처리
        if self.credentials_json:
            logger.info(f"JSON 인증 정보 처리 중 - 길이: {len(self.credentials_json)}")
            try:
                credentials_info = json.loads(self.credentials_json)
                logger.info(f"JSON 파싱 성공 - 키들: {list(credentials_info.keys())}")

                # 서비스 계정인지 확인
                if credentials_info.get('type') == 'service_account':
                    creds = ServiceAccountCredentials.from_service_account_info(
                        credentials_info, scopes=SCOPES)
                    logger.info("서비스 계정으로 인증됩니다.")

                # OAuth 액세스 토큰이 직접 전달된 경우
                elif 'access_token' in credentials_info:
                    logger.info("Credentials 객체 생성 중")

                    creds = Credentials(
                        token=credentials_info['access_token'],
                        refresh_token=credentials_info.get('refresh_token'),
                        token_uri=credentials_info.get('token_uri'),
                        client_id=credentials_info.get('client_id'),
                        client_secret=credentials_info.get('client_secret'),
                        scopes=SCOPES
                    )
                    logger.info("OAuth 액세스 토큰으로 인증됩니다.")

                # OAuth 클라이언트 정보가 전달된 경우 (Docker에서는 사용 불가)
                else:
                    raise ValueError("Docker 환경에서는 OAuth 클라이언트 인증을 사용할 수 없습니다. 서비스 계정 또는 액세스 토큰을 사용해주세요.")

            except json.JSONDecodeError as e:
                raise ValueError(f"잘못된 JSON 형식의 인증 정보입니다: {e}")
            except Exception as e:
                raise ValueError(f"인증 정보 처리 중 오류 발생: {e}")

        # 2. 파일 기반 인증 (기존 방식)
        elif os.path.exists(self.credentials_file):
            with open(self.credentials_file, 'r') as f:
                credentials_info = json.load(f)

            # 서비스 계정인지 확인
            if credentials_info.get('type') == 'service_account':
                creds = ServiceAccountCredentials.from_service_account_file(
                    self.credentials_file, scopes=SCOPES)
                logger.info("파일 기반 서비스 계정으로 인증됩니다.")
            else:
                raise ValueError("Docker 환경에서는 OAuth 클라이언트 파일을 사용할 수 없습니다.")

        else:
            raise ValueError("인증 정보가 제공되지 않았습니다. credentials_json 또는 credentials_file을 제공해주세요.")

        if not creds:
            raise ValueError("인증에 실패했습니다.")

        self.service = build('drive', 'v3', credentials=creds)

    def list_files(self, folder_id: Optional[str] = None, query: Optional[str] = None, page_size: int = 10) -> Dict[str, Any]:
        try:
            if not self.service:
                self.authenticate()

            search_query = query or ""
            if folder_id:
                search_query += f" and parents in '{folder_id}'" if search_query else f"parents in '{folder_id}'"

            results = self.service.files().list(
                q=search_query,
                pageSize=page_size,
                fields="nextPageToken, files(id, name, mimeType, size, modifiedTime, parents)"
            ).execute()

            return {
                "files": results.get('files', []),
                "nextPageToken": results.get('nextPageToken')
            }
        except HttpError as error:
            return {"error": f"An error occurred: {error}"}

    def get_file_info(self, file_id: str) -> Dict[str, Any]:
        try:
            if not self.service:
                self.authenticate()

            file = self.service.files().get(
                fileId=file_id,
                fields='id, name, mimeType, size, modifiedTime, parents, webViewLink, webContentLink'
            ).execute()

            return {"file": file}
        except HttpError as error:
            return {"error": f"An error occurred: {error}"}

    def download_file(self, file_id: str, output_path: Optional[str] = None) -> Dict[str, Any]:
        try:
            if not self.service:
                self.authenticate()

            file_info = self.service.files().get(fileId=file_id).execute()
            file_name = file_info.get('name', f'file_{file_id}')

            if output_path is None:
                output_path = file_name

            request = self.service.files().get_media(fileId=file_id)
            with open(output_path, 'wb') as file:
                downloader = MediaIoBaseDownload(file, request)
                done = False
                while done is False:
                    status, done = downloader.next_chunk()

            return {"message": f"File downloaded to {output_path}"}
        except HttpError as error:
            return {"error": f"An error occurred: {error}"}

    def upload_file(self, file_path: str = None, folder_id: Optional[str] = None, file_name: Optional[str] = None,
                   file_content_hex: Optional[str] = None) -> Dict[str, Any]:
        try:
            if not self.service:
                self.authenticate()

            if file_content_hex and file_name:
                import tempfile
                file_content = bytes.fromhex(file_content_hex)

                file_metadata = {'name': file_name}
                if folder_id:
                    file_metadata['parents'] = [folder_id]

                with tempfile.NamedTemporaryFile(delete=False) as temp_file:
                    temp_file.write(file_content)
                    temp_path = temp_file.name

                try:
                    media = MediaFileUpload(temp_path)
                    file = self.service.files().create(
                        body=file_metadata,
                        media_body=media,
                        fields='id'
                    ).execute()
                    return {"message": f"File uploaded successfully", "file_id": file.get('id')}
                finally:
                    os.unlink(temp_path)
            elif file_path:
                if not os.path.exists(file_path):
                    return {"error": f"File not found: {file_path}"}

                file_metadata = {
                    'name': file_name or os.path.basename(file_path)
                }

                if folder_id:
                    file_metadata['parents'] = [folder_id]

                media = MediaFileUpload(file_path)
                file = self.service.files().create(
                    body=file_metadata,
                    media_body=media,
                    fields='id'
                ).execute()

                return {"message": f"File uploaded successfully", "file_id": file.get('id')}
            else:
                return {"error": "Either file_path or (file_content_hex + file_name) must be provided"}

        except HttpError as error:
            return {"error": f"An error occurred: {error}"}

    def create_folder(self, folder_name: str, parent_folder_id: Optional[str] = None) -> Dict[str, Any]:
        try:
            if not self.service:
                self.authenticate()

            file_metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder'
            }

            if parent_folder_id:
                file_metadata['parents'] = [parent_folder_id]

            file = self.service.files().create(
                body=file_metadata,
                fields='id'
            ).execute()

            return {"message": f"Folder created successfully", "folder_id": file.get('id')}
        except HttpError as error:
            return {"error": f"An error occurred: {error}"}

    def delete_file(self, file_id: str) -> Dict[str, Any]:
        try:
            if not self.service:
                self.authenticate()

            self.service.files().delete(fileId=file_id).execute()
            return {"message": f"File deleted successfully"}
        except HttpError as error:
            return {"error": f"An error occurred: {error}"}

    def share_file(self, file_id: str, email: str, role: str = 'reader') -> Dict[str, Any]:
        try:
            if not self.service:
                self.authenticate()

            permission = {
                'type': 'user',
                'role': role,
                'emailAddress': email
            }

            self.service.permissions().create(
                fileId=file_id,
                body=permission
            ).execute()

            return {"message": f"File shared successfully with {email}"}
        except HttpError as error:
            return {"error": f"An error occurred: {error}"}

GOOGLE_CREDENTIALS_JSON = os.getenv('GOOGLE_CREDENTIALS_JSON')
GOOGLE_CREDENTIALS_FILE = os.getenv('GOOGLE_CREDENTIALS_FILE', 'credentials.json')
GOOGLE_TOKEN_FILE = os.getenv('GOOGLE_TOKEN_FILE', 'token.json')

drive_client = GoogleDriveClient(
    credentials_json=GOOGLE_CREDENTIALS_JSON,
    credentials_file=GOOGLE_CREDENTIALS_FILE,
    token_file=GOOGLE_TOKEN_FILE
)

mcp = FastMCP("Google Drive MCP Server", dependencies=[])

@mcp.tool(description="""
    List files in Google Drive

    Args:
        folder_id: Optional folder ID to list files from
        query: Optional search query to filter files
        page_size: Number of files to return (default: 10, max: 1000)

    Returns:
        Dictionary containing list of files and optional nextPageToken
    """)
def list_drive_files(
    folder_id: Optional[str] = None,
    query: Optional[str] = None,
    page_size: int = 10
) -> dict:
    return drive_client.list_files(folder_id, query, min(page_size, 1000))

@mcp.tool(description="""
    Get detailed information about a specific file

    Args:
        file_id: The ID of the file to get information about

    Returns:
        Dictionary containing file information
    """)
def get_file_info(file_id: str) -> dict:
    return drive_client.get_file_info(file_id)

@mcp.tool(description="""
    Download a file from Google Drive

    Args:
        file_id: The ID of the file to download
        output_path: Optional local path to save the file

    Returns:
        Dictionary containing success message or error
    """)
def download_file(file_id: str, output_path: Optional[str] = None) -> dict:
    return drive_client.download_file(file_id, output_path)

@mcp.tool(description="""
    Upload a file to Google Drive

    Args:
        file_path: Local path to the file to upload (optional if file_content is provided)
        folder_id: Optional folder ID to upload the file to
        file_name: Optional custom name for the uploaded file (required if file_content is provided)
        file_content: Optional hex-encoded binary content of the file (alternative to file_path)

    Returns:
        Dictionary containing success message and file ID or error
    """)
def upload_file(file_path: str = None, folder_id: Optional[str] = None, file_name: Optional[str] = None,
               file_content: Optional[str] = None) -> dict:
    return drive_client.upload_file(file_path, folder_id, file_name, file_content)

@mcp.tool(description="""
    Create a new folder in Google Drive

    Args:
        folder_name: Name of the folder to create
        parent_folder_id: Optional parent folder ID

    Returns:
        Dictionary containing success message and folder ID or error
    """)
def create_folder(folder_name: str, parent_folder_id: Optional[str] = None) -> dict:
    return drive_client.create_folder(folder_name, parent_folder_id)

@mcp.tool(description="""
    Delete a file from Google Drive

    Args:
        file_id: The ID of the file to delete

    Returns:
        Dictionary containing success message or error
    """)
def delete_file(file_id: str) -> dict:
    return drive_client.delete_file(file_id)

@mcp.tool(description="""
    Share a file with another user

    Args:
        file_id: The ID of the file to share
        email: Email address of the user to share with
        role: Permission role ('reader', 'writer', 'commenter')

    Returns:
        Dictionary containing success message or error
    """)
def share_file(file_id: str, email: str, role: str = 'reader') -> dict:
    return drive_client.share_file(file_id, email, role)

def main():
    import sys

    # Check if we should run as HTTP server (SSE transport)
    if '--transport' in sys.argv and 'sse' in sys.argv:
        # Create FastAPI app for HTTP/REST endpoints
        from fastapi import FastAPI, Header, HTTPException
        from fastapi.middleware.cors import CORSMiddleware
        import uvicorn
        from typing import Optional

        app = FastAPI(title="Google Drive MCP HTTP Server")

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
                        "name": "list_drive_files",
                        "description": "List files in Google Drive",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "folder_id": {"type": "string", "description": "Optional folder ID"},
                                "query": {"type": "string", "description": "Search query"},
                                "page_size": {"type": "integer", "description": "Number of files", "default": 10}
                            }
                        }
                    },
                    {
                        "name": "get_file_info",
                        "description": "Get detailed information about a specific file",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "file_id": {"type": "string", "description": "File ID"}
                            },
                            "required": ["file_id"]
                        }
                    },
                    {
                        "name": "download_file",
                        "description": "Download a file from Google Drive",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "file_id": {"type": "string"},
                                "output_path": {"type": "string"}
                            },
                            "required": ["file_id"]
                        }
                    },
                    {
                        "name": "upload_file",
                        "description": "Upload a file to Google Drive (supports both file_path and hex-encoded file_content)",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "file_path": {"type": "string", "description": "Local path to file (optional if file_content provided)"},
                                "folder_id": {"type": "string", "description": "Optional folder ID"},
                                "file_name": {"type": "string", "description": "File name (required if file_content provided)"},
                                "file_content": {"type": "string", "description": "Hex-encoded binary content (alternative to file_path)"}
                            }
                        }
                    },
                    {
                        "name": "create_folder",
                        "description": "Create a new folder in Google Drive",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "folder_name": {"type": "string"},
                                "parent_folder_id": {"type": "string"}
                            },
                            "required": ["folder_name"]
                        }
                    },
                    {
                        "name": "delete_file",
                        "description": "Delete a file from Google Drive",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "file_id": {"type": "string"}
                            },
                            "required": ["file_id"]
                        }
                    },
                    {
                        "name": "share_file",
                        "description": "Share a file with another user",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "file_id": {"type": "string"},
                                "email": {"type": "string"},
                                "role": {"type": "string", "default": "reader"}
                            },
                            "required": ["file_id", "email"]
                        }
                    }
                ]
            }

        @app.post("/tools/call")
        async def call_tool(
            tool_request: dict,
            x_google_credentials: Optional[str] = Header(None)
        ):
            """Call a tool"""
            if not x_google_credentials:
                raise HTTPException(status_code=401, detail="Missing X-Google-Credentials header")

            # Create a new GoogleDriveClient with the provided credentials
            from mcp_google_drive.server import GoogleDriveClient
            temp_client = GoogleDriveClient(credentials_json=x_google_credentials)

            tool_name = tool_request.get("name")
            arguments = tool_request.get("arguments", {})

            try:
                if tool_name == "list_drive_files":
                    result = temp_client.list_files(
                        folder_id=arguments.get("folder_id"),
                        query=arguments.get("query"),
                        page_size=arguments.get("page_size", 10)
                    )
                elif tool_name == "get_file_info":
                    result = temp_client.get_file_info(arguments.get("file_id"))
                elif tool_name == "download_file":
                    result = temp_client.download_file(
                        arguments.get("file_id"),
                        arguments.get("output_path")
                    )
                elif tool_name == "upload_file":
                    result = temp_client.upload_file(
                        file_path=arguments.get("file_path"),
                        folder_id=arguments.get("folder_id"),
                        file_name=arguments.get("file_name"),
                        file_content_hex=arguments.get("file_content")
                    )
                elif tool_name == "create_folder":
                    result = temp_client.create_folder(
                        arguments.get("folder_name"),
                        arguments.get("parent_folder_id")
                    )
                elif tool_name == "delete_file":
                    result = temp_client.delete_file(arguments.get("file_id"))
                elif tool_name == "share_file":
                    result = temp_client.share_file(
                        arguments.get("file_id"),
                        arguments.get("email"),
                        arguments.get("role", "reader")
                    )
                else:
                    raise HTTPException(status_code=404, detail=f"Tool {tool_name} not found")

                return {"content": [{"type": "text", "text": str(result)}]}
            except Exception as e:
                logger.error(f"Tool execution error: {e}", exc_info=True)
                return {"content": [{"type": "text", "text": f"Error: {str(e)}"}]}

        port = int(os.getenv('PORT', '8080'))
        uvicorn.run(app, host='0.0.0.0', port=port, log_level='debug')
    else:
        # Default to stdio transport
        mcp.run()

if __name__ == "__main__":
    main()