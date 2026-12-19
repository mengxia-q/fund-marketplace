import asyncio
from contextlib import AsyncExitStack
from typing import Optional, List

from mcp import ClientSession, StdioServerParameters
from mcp.client.sse import sse_client
from mcp.types import Tool
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import Tool as LangChainTool
from pydantic import BaseModel, Field

from app.core.config import settings
from app.services.tool_results import annotate
from loguru import logger

# MCP tool arguments that identify the caller. They are removed from the schema the model sees and
# filled from the run config (set from the verified access token), so the model can never choose them.
SERVER_INJECTED_ARGS = {"userId": "user_id"}


# A tool call that takes longer than this is abandoned, so a stuck MCP server cannot hang a chat.
TOOL_CALL_TIMEOUT_S = 30


class MCPClientManager:
    """Discovers tools at startup; opens a short-lived MCP session for each tool call.

    A single long-lived SSE session silently expires (the client drops the stream after
    sse_read_timeout of inactivity and never reconnects), after which every tool call fails or
    hangs. A session per call costs one extra round trip but cannot go stale.
    """
    def __init__(self, server_url: str):
        self.server_url = server_url
        self.session: Optional[ClientSession] = None
        self.exit_stack = AsyncExitStack()
        self._tools: List[Tool] = []

    async def connect(self):
        """Connect to the MCP server via SSE."""
        try:
            logger.info(f"Connecting to MCP server at {self.server_url}...")
            # The sse_client context manager yields (read_stream, write_stream)
            # We need to enter it and keep it open.
            self.read_stream, self.write_stream = await self.exit_stack.enter_async_context(
                sse_client(self.server_url, headers={"X-Internal-Token": settings.internal_service_token})
            )
            
            self.session = await self.exit_stack.enter_async_context(
                ClientSession(self.read_stream, self.write_stream)
            )
            
            await self.session.initialize()
            logger.info("Connected to MCP server successfully.")
            
        except Exception as e:
            logger.error(f"Failed to connect to MCP server: {e}")
            raise

    async def list_tools(self) -> List[LangChainTool]:
        """List available tools from the MCP server and convert to LangChain tools."""
        if not self.session:
            raise RuntimeError("MCP client is not connected.")

        try:
            logger.debug("Calling session.list_tools()...")
            result = await self.session.list_tools()
            logger.debug(f"list_tools result: {result}")
            self._tools = result.tools
            logger.info(f"Discovered {len(self._tools)} tools from MCP server.")
            
            if len(self._tools) == 0:
                logger.warning("MCP server returned zero tools. Check if tools are registered on the server side.")
            
            langchain_tools = []
            for tool in self._tools:
                logger.debug(f"Converting tool: {tool.name}")
                logger.debug(f"Tool schema: {tool.inputSchema}")
                langchain_tools.append(self._convert_to_langchain_tool(tool))
            
            return langchain_tools
        except Exception as e:
            logger.error(f"Failed to list tools: {e}", exc_info=True)
            return []

    def _convert_to_langchain_tool(self, tool: Tool) -> LangChainTool:
        """Convert an MCP Tool to a LangChain Tool."""
        from langchain_core.tools import StructuredTool
        
        input_properties = tool.inputSchema.get("properties", {})
        injected = {arg: key for arg, key in SERVER_INJECTED_ARGS.items() if arg in input_properties}

        async def _tool_func(config: RunnableConfig, **kwargs):
            configurable = (config or {}).get("configurable", {})
            for arg, key in injected.items():
                if not configurable.get(key):
                    return f"Error calling tool {tool.name}: no authenticated user for this request."
            try:
                # Normalize arguments to match tool schema
                # The LLM might generate snake_case args (e.g. user_id) which match our aliases,
                # but the MCP server expects the original keys (e.g. userId).
                normalized_args = {}
                input_properties = tool.inputSchema.get("properties", {})
                
                # Create a map of alias -> original_name
                alias_map = {}
                for name in input_properties.keys():
                    alias = "".join(['_' + c.lower() if c.isupper() else c for c in name]).lstrip('_')
                    alias_map[alias] = name
                    alias_map[name] = name # Also map original name to itself
                
                for k, v in kwargs.items():
                    if k in alias_map:
                        normalized_args[alias_map[k]] = v
                    else:
                        normalized_args[k] = v
                # Identity always comes from the server side, overriding anything else.
                for arg, key in injected.items():
                    normalized_args[arg] = str(configurable[key])
                
                logger.debug(f"Calling tool {tool.name} with arguments: {normalized_args} (original: {kwargs})")
                result = await asyncio.wait_for(self._call_tool(tool.name, normalized_args), TOOL_CALL_TIMEOUT_S)
                
                # Format the result
                output = ""
                if result.content:
                    for content in result.content:
                        if content.type == "text":
                            output += content.text
                        # Handle other content types if needed
                
                if result.isError:
                    return f"Error executing tool {tool.name}: {output}"

                return annotate(tool.name, output)
            except asyncio.TimeoutError:
                logger.error(f"Tool {tool.name} timed out after {TOOL_CALL_TIMEOUT_S}s")
                return f"Error calling tool {tool.name}: the platform did not respond in time."
            except Exception as e:
                logger.error(f"Error calling tool {tool.name}: {e!r}")
                return f"Error calling tool {tool.name}: {e!r}"

        args_schema = self._create_args_schema(tool.name, tool.inputSchema, exclude=set(injected))

        return StructuredTool.from_function(
            func=None,
            coroutine=_tool_func,
            name=tool.name,
            description=tool.description or "",
            args_schema=args_schema
        )

    async def _call_tool(self, name: str, arguments: dict):
        """One MCP session for one call: connect, initialize, call, close. Sends the internal service token."""
        headers = {"X-Internal-Token": settings.internal_service_token}
        async with sse_client(self.server_url, headers=headers, timeout=10,
                              sse_read_timeout=TOOL_CALL_TIMEOUT_S) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                return await session.call_tool(name, arguments=arguments)

    def _create_args_schema(self, tool_name: str, input_schema: dict, exclude: set[str] = frozenset()) -> type[BaseModel]:
        """Create a Pydantic model from the MCP tool's input schema, leaving out server-injected arguments."""
        from pydantic import create_model
        
        properties = input_schema.get("properties", {})
        required = input_schema.get("required", [])
        
        fields = {}
        for field_name, field_schema in properties.items():
            if field_name in exclude:
                continue
            field_type = self._get_python_type(field_schema.get("type", "string"))
            description = field_schema.get("description", "")
            
            # Create snake_case alias
            alias = "".join(['_' + c.lower() if c.isupper() else c for c in field_name]).lstrip('_')
            
            if field_name in required:
                fields[field_name] = (field_type, Field(description=description, alias=alias))
            else:
                fields[field_name] = (Optional[field_type], Field(default=None, description=description, alias=alias))
        
        # Log the fields being created
        logger.debug(f"Creating schema for {tool_name} with fields: {fields.keys()}")
        
        from pydantic import ConfigDict
        model_config = ConfigDict(populate_by_name=True)
        
        return create_model(
            f"{tool_name}Schema", 
            __config__=model_config,
            **fields
        )

    def _get_python_type(self, json_type: str) -> type:
        """Map JSON schema types to Python types."""
        type_mapping = {
            "string": str,
            "integer": int,
            "number": float,
            "boolean": bool,
            "array": list,
            "object": dict
        }
        return type_mapping.get(json_type, str)

    async def close(self):
        """Close the connection."""
        await self.exit_stack.aclose()
        logger.info("MCP client connection closed.")

# Global instance
# Ensure the URL matches your Java MCP server's SSE endpoint
# If running in docker, use the service name. If local, localhost.
# The URL should be the full SSE endpoint, e.g., http://localhost:8089/sse
mcp_server_url = f"{settings.mcp_server_url}/sse"
mcp_client = MCPClientManager(mcp_server_url)
