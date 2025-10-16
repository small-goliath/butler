import logging
import httpx
from typing import Any, Dict, List, Optional

from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain.prompts import ChatPromptTemplate
from langchain.tools import StructuredTool
from pydantic import Field, create_model

from app.config import Settings
from app.llm_factory import LLMFactory, get_llm_factory
from app.schemas import User
from app.user_data_manager import load_user_credentials

logger = logging.getLogger(__name__)

class HTTPMCPClient:
    """HTTP/SSE MCP 클라이언트"""

    def __init__(self, url: str, headers: Dict[str, str] = None):
        self.url = url
        self.headers = headers or {}
        self.client = httpx.AsyncClient(timeout=60.0)

    async def list_tools(self) -> List[Dict[str, Any]]:
        """MCP 서버에서 사용 가능한 도구 목록 가져오기"""
        try:
            base_url = self.url.rstrip('/sse').rstrip('/')
            response = await self.client.post(
                f"{base_url}/tools/list",
                headers=self.headers,
                json={}
            )
            response.raise_for_status()
            result = response.json()
            return result.get('tools', [])
        except Exception as e:
            logger.error(f"도구 목록 가져오기 실패: {e}")
            return []

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """MCP 도구 호출"""
        try:
            base_url = self.url.rstrip('/sse').rstrip('/')
            response = await self.client.post(
                f"{base_url}/tools/call",
                headers=self.headers,
                json={
                    "name": tool_name,
                    "arguments": arguments
                }
            )
            response.raise_for_status()
            result = response.json()
            return result.get('content', [{}])[0].get('text', '')
        except Exception as e:
            logger.error(f"도구 호출 실패 ({tool_name}): {e}")
            return f"Error: {str(e)}"

    async def close(self):
        """클라이언트 종료"""
        await self.client.aclose()

def create_langchain_tool_from_mcp(client: HTTPMCPClient, tool_info: Dict[str, Any]) -> StructuredTool:
    """MCP 도구를 LangChain 도구로 변환"""
    tool_name = tool_info.get('name', 'unknown')
    tool_description = tool_info.get('description', '')
    input_schema = tool_info.get('inputSchema', {})
    properties = input_schema.get('properties', {})
    required_fields = set(input_schema.get('required', []))

    field_definitions = {}
    for prop_name, prop_info in properties.items():
        prop_type = prop_info.get('type', 'string')
        prop_desc = prop_info.get('description', '')

        python_type = str
        if prop_type == 'integer':
            python_type = int
        elif prop_type == 'number':
            python_type = float
        elif prop_type == 'boolean':
            python_type = bool

        if prop_name not in required_fields:
            python_type = Optional[python_type]
            field_definitions[prop_name] = (python_type, Field(None, description=prop_desc))
        else:
            field_definitions[prop_name] = (python_type, Field(..., description=prop_desc))

    if field_definitions:
        ArgsSchema = create_model(f'{tool_name}_args', **field_definitions)
    else:
        ArgsSchema = None

    async def tool_func(**kwargs) -> str:
        return await client.call_tool(tool_name, kwargs)

    return StructuredTool.from_function(
        coroutine=tool_func,
        name=tool_name,
        description=tool_description,
        args_schema=ArgsSchema
    )

# Agent가 사용할 기본 프롬프트
AGENT_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", """You are a helpful assistant with access to tools that can query Redmine, Google Drive, and GitLab.

IMPORTANT: You MUST use the available tools to answer questions. DO NOT make up answers.

Available tool categories:
- Redmine tools: redmine_request, redmine_paths_list, redmine_paths_info, redmine_upload, redmine_download
- Google Drive tools: list_drive_files, get_file_info, download_file, upload_file, create_folder, delete_file, share_file
- GitLab tools: gitlab_list_projects, gitlab_get_commits, gitlab_get_commit, gitlab_get_commit_diff, gitlab_get_branches, gitlab_get_tags, gitlab_get_contributors

Guidelines:
1. First identify what information you need
2. Use the appropriate tool to get that information
3. If you need Redmine data, use redmine_request with the correct API path
4. If you need Google Drive data, use the Google Drive tools
5. If you need GitLab commit history or repository information, use the GitLab tools
6. After getting tool results, provide a clear answer based on those results

File Upload Instructions:
- When user provides a file with a temp_path, use redmine_upload or upload_file tool with:
  * file_path: the provided temporary file path
  * description: optional description (for Redmine)
  * folder_id: optional folder ID (for Google Drive)
- The file is stored in a shared directory accessible to all MCP servers

Respond in Korean."""),
        ("human", "{input}"),
        ("placeholder", "{agent_scratchpad}"),
    ]
)

class AgentService:
    def __init__(self, llm_factory: LLMFactory):
        self.llm_factory = llm_factory
        self.is_initialized = False

    def initialize(self, settings: Settings):
        """
        AgentService를 초기화합니다.
        """
        if self.is_initialized:
            logger.info("AgentService가 이미 초기화되었습니다.")
            return

        try:
            self.is_initialized = True
            logger.info("AgentService가 성공적으로 초기화되었습니다.")
        except Exception as e:
            logger.error(f"AgentService 초기화 실패: {e}", exc_info=True)
            raise

    async def _create_agent(self, user: User, settings: Settings) -> AgentExecutor:
        """
        사용자별로 동적인 Agent를 생성합니다.
        """
        tools = []
        available_services = []
        unavailable_services = []

        # MCP Redmine Tools 로드
        redmine_api_key = load_user_credentials(user.email, "redmine_api_key", settings)
        if redmine_api_key:
            logger.info(f"'{user.email}' 사용자의 Redmine API 키로 MCP Tool을 로드합니다.")
            try:
                redmine_client = HTTPMCPClient(
                    url="http://mcp-redmine:8080/sse",
                    headers={
                        "X-Redmine-API-Key": redmine_api_key
                    }
                )
                tool_list = await redmine_client.list_tools()
                for tool_info in tool_list:
                    tool = create_langchain_tool_from_mcp(redmine_client, tool_info)
                    tools.append(tool)
                logger.info(f"Redmine MCP 도구 {len(tool_list)}개 로드 완료")
                available_services.append("Redmine")
            except Exception as e:
                logger.error(f"Redmine MCP Tools 로드 실패: {e}", exc_info=True)
        else:
            logger.warning(f"'{user.email}' 사용자의 Redmine API 키가 설정되지 않았습니다.")
            unavailable_services.append("Redmine")

        # Google Drive Tools 로드
        google_credentials = load_user_credentials(user.email, "google_credentials", settings)
        if google_credentials:
            logger.info(f"'{user.email}' 사용자의 Google 인증 정보로 MCP Tool을 로드합니다.")
            try:
                gdrive_client = HTTPMCPClient(
                    url="http://mcp-google-drive:8080/sse",
                    headers={
                        "X-Google-Credentials": google_credentials
                    }
                )
                tool_list = await gdrive_client.list_tools()
                for tool_info in tool_list:
                    tool = create_langchain_tool_from_mcp(gdrive_client, tool_info)
                    tools.append(tool)
                logger.info(f"Google Drive MCP 도구 {len(tool_list)}개 로드 완료")
                available_services.append("Google Drive")
            except Exception as e:
                logger.error(f"Google Drive MCP Tools 로드 실패: {e}", exc_info=True)
        else:
            logger.warning(f"'{user.email}' 사용자의 Google 인증 정보가 설정되지 않았습니다.")
            unavailable_services.append("Google Drive")

        # GitLab Tools 로드
        gitlab_token = load_user_credentials(user.email, "gitlab_token", settings)
        if gitlab_token:
            logger.info(f"'{user.email}' 사용자의 GitLab 토큰으로 MCP Tool을 로드합니다.")
            try:
                gitlab_client = HTTPMCPClient(
                    url="http://mcp-gitlab:8080/sse",
                    headers={
                        "PRIVATE-TOKEN": gitlab_token
                    }
                )
                tool_list = await gitlab_client.list_tools()
                for tool_info in tool_list:
                    tool = create_langchain_tool_from_mcp(gitlab_client, tool_info)
                    tools.append(tool)
                logger.info(f"GitLab MCP 도구 {len(tool_list)}개 로드 완료")
                available_services.append("GitLab")
            except Exception as e:
                logger.error(f"GitLab MCP Tools 로드 실패: {e}", exc_info=True)
        else:
            logger.warning(f"'{user.email}' 사용자의 GitLab 토큰이 설정되지 않았습니다.")
            unavailable_services.append("GitLab")

        # 동적 프롬프트 생성
        service_status = ""
        if available_services:
            service_status += f"\n사용 가능한 서비스: {', '.join(available_services)}"
        if unavailable_services:
            service_status += f"\n사용 불가능한 서비스: {', '.join(unavailable_services)}"
            service_status += "\n\n설정 안내:"
            if "Redmine" in unavailable_services:
                service_status += "\n- Redmine: 설정 메뉴(⚙️)에서 Redmine API Key를 입력해주세요."
            if "Google Drive" in unavailable_services:
                service_status += "\n- Google Drive: 이미 Google 계정으로 로그인되어 있으므로 사용 가능합니다."
            if "GitLab" in unavailable_services:
                service_status += "\n- GitLab: 설정 메뉴(⚙️)에서 GitLab Personal Access Token을 입력해주세요."

        dynamic_prompt = ChatPromptTemplate.from_messages(
            [
                ("system", f"""You are a helpful assistant with access to tools that can query Redmine, Google Drive, and GitLab.

IMPORTANT: You MUST use the available tools to answer questions. DO NOT make up answers.

Available tool categories:
- Redmine tools: redmine_request, redmine_paths_list, redmine_paths_info, redmine_upload, redmine_download
- Google Drive tools: list_drive_files, get_file_info, download_file, upload_file, create_folder, delete_file, share_file
- GitLab tools: gitlab_list_projects, gitlab_get_commits, gitlab_get_commit, gitlab_get_commit_diff, gitlab_get_branches, gitlab_get_tags, gitlab_get_contributors

Current User's Service Status:{service_status}

Guidelines:
1. First identify what information you need
2. Check if the required service is available for this user
3. If the service is NOT available, politely inform the user that they need to configure it first (see the service status above for configuration instructions)
4. If the service IS available, use the appropriate tool to get that information
5. If you need Redmine data, use redmine_request with the correct API path
6. If you need Google Drive data, use the Google Drive tools
7. If you need GitLab commit history or repository information, use the GitLab tools
8. After getting tool results, provide a clear answer based on those results

File Upload Instructions:
- When user provides a file with a temp_path, use redmine_upload or upload_file tool with:
  * file_path: the provided temporary file path
  * description: optional description (for Redmine)
  * folder_id: optional folder ID (for Google Drive)
- The file is stored in a shared directory accessible to all MCP servers

Respond in Korean."""),
                ("human", "{input}"),
                ("placeholder", "{agent_scratchpad}"),
            ]
        )

        # Agent 생성
        agent = create_tool_calling_agent(self.llm_factory.llm, tools, dynamic_prompt)
        agent_executor = AgentExecutor(
            agent=agent,
            tools=tools,
            verbose=True,
            max_iterations=15,
            early_stopping_method="generate"
        )

        return agent_executor

    async def ask(self, question: str, user: User, settings: Settings) -> dict:
        """
        사용자의 질문에 대해 Agent를 실행하고 답변을 생성합니다.
        """
        if not self.is_initialized:
            raise RuntimeError("AgentService가 초기화되지 않았습니다.")

        try:
            agent_executor = await self._create_agent(user, settings)
            response = await agent_executor.ainvoke({"input": question})

            answer = response.get("output", "답변을 생성하지 못했습니다.")

            if "Agent stopped due to max iterations" in answer:
                logger.warning(f"Agent 최대 반복 횟수 도달 - 질문: {question}")
                answer = "질문을 처리하는 중에 시간이 초과되었습니다. 더 구체적인 질문으로 다시 시도해 주세요."

            return {"answer": answer, "sources": []}

        except Exception as e:
            error_msg = str(e)
            logger.error(f"Agent 실행 중 오류 발생: {error_msg}", exc_info=True)

            if "max iterations" in error_msg.lower():
                raise RuntimeError("요청 처리가 시간 초과되었습니다. 더 구체적인 질문으로 다시 시도해 주세요.")
            elif "tool call" in error_msg.lower():
                raise RuntimeError("도구 호출 중 문제가 발생했습니다. 다시 시도해 주세요.")
            else:
                raise RuntimeError("Agent를 실행하는 동안 오류가 발생했습니다.")

    async def ask_stream(self, question: str, user: User, settings: Settings, file_info: dict = None):
        """
        사용자의 질문에 대해 Agent를 실행하고 스트리밍으로 사고 과정과 답변을 생성합니다.
        """
        if not self.is_initialized:
            raise RuntimeError("AgentService가 초기화되지 않았습니다.")

        try:
            agent_executor = await self._create_agent(user, settings)
            final_output = None

            # 파일이 첨부된 경우 질문에 파일 정보 추가
            enhanced_question = question
            if file_info:
                enhanced_question = f"""{question}

[첨부 파일 정보]
파일명: {file_info['filename']}
크기: {file_info['size']} bytes
임시 저장 경로: {file_info['temp_path']}

이 파일을 질문 내용에 따라 Redmine 또는 Google Drive에 업로드해주세요.

Redmine 업로드 절차:
1. redmine_upload(file_path="{file_info['temp_path']}", filename="{file_info['filename']}") 호출하여 token 받기
2. 받은 token으로 redmine_request(path="/issues/[이슈번호].json", method="PUT", data={{"issue": {{"uploads": [{{"token": "받은토큰", "filename": "{file_info['filename']}"}}]}}}}) 호출
   중요: data는 dict 객체여야 함 (JSON 문자열 아님!)

Google Drive: upload_file(file_path="{file_info['temp_path']}", file_name="{file_info['filename']}", folder_id="...")

중요: 반드시 filename 또는 file_name 파라미터에 원본 파일명 "{file_info['filename']}"을 전달해야 합니다.
"""

            async for chunk in agent_executor.astream({"input": enhanced_question}):
                if "actions" in chunk:
                    if "messages" in chunk:
                        for message in chunk["messages"]:
                            if hasattr(message, 'content') and isinstance(message.content, list):
                                for content_block in message.content:
                                    if isinstance(content_block, dict) and content_block.get('type') == 'text':
                                        text_content = content_block.get('text', '').strip()
                                        if text_content:
                                            yield {
                                                "type": "thought",
                                                "content": text_content
                                            }

                if "output" in chunk:
                    final_output = chunk["output"]
                    if isinstance(final_output, list) and len(final_output) > 0:
                        if isinstance(final_output[0], dict) and 'text' in final_output[0]:
                            final_output = final_output[0]['text']

                    yield {
                        "type": "answer",
                        "content": str(final_output)
                    }

            if final_output is None:
                logger.warning("Agent completed without output")
                yield {
                    "type": "error",
                    "content": "답변을 생성하지 못했습니다."
                }

        except Exception as e:
            error_msg = str(e)
            logger.error(f"Agent 스트리밍 실행 중 오류 발생: {error_msg}", exc_info=True)

            yield {
                "type": "error",
                "content": "Agent를 실행하는 동안 오류가 발생했습니다."
            }


def create_agent_service(settings: Settings) -> AgentService:
    """
    AgentService 인스턴스를 생성합니다.
    """
    llm_factory = get_llm_factory()
    service = AgentService(llm_factory=llm_factory)
    return service