"""
Onshape Agent - Claude Agent SDK with Onshape MCP server.

Connects to Onshape via MCP using API credentials from environment variables,
exposes all 45 Onshape tools to the agent.
"""

import asyncio
import os
from collections.abc import Callable
from typing import Any, Literal

from dotenv import load_dotenv

from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient, McpServerConfig

load_dotenv()

#DEFAULT_MODEL = "claude-opus-4-6"
DEFAULT_MODEL = "claude-haiku-4-5"


_ONSHAPE_ACCESS_KEY = os.environ.get("ONSHAPE_ACCESS_KEY", "")
_ONSHAPE_SECRET_KEY = os.environ.get("ONSHAPE_SECRET_KEY", "")
_DFM_MCP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dfm-mcp")

ONSHAPE_MCP_SERVER: dict[str, McpServerConfig] = {
    "onshape_mcp": {
        "command": "python",
        "args": ["-m", "onshape_mcp.server"],
        "env": {
            "ONSHAPE_ACCESS_KEY": _ONSHAPE_ACCESS_KEY,
            "ONSHAPE_SECRET_KEY": _ONSHAPE_SECRET_KEY,
        },
    },
    "dfm_mcp": {
        "command": "python",
        "args": ["-m", "dfm_mcp.server"],
        "cwd": _DFM_MCP_DIR,
        "env": {
            "ONSHAPE_ACCESS_KEY": _ONSHAPE_ACCESS_KEY,
            "ONSHAPE_SECRET_KEY": _ONSHAPE_SECRET_KEY,
        },
    },
}

# All 45 tools exposed by the Onshape MCP server
ONSHAPE_TOOLS = [
    "mcp__onshape_mcp__list_documents",
    "mcp__onshape_mcp__search_documents",
    "mcp__onshape_mcp__get_document",
    "mcp__onshape_mcp__get_document_summary",
    "mcp__onshape_mcp__create_document",
    "mcp__onshape_mcp__find_part_studios",
    "mcp__onshape_mcp__get_parts",
    "mcp__onshape_mcp__get_elements",
    "mcp__onshape_mcp__create_part_studio",
    "mcp__onshape_mcp__create_sketch_rectangle",
    "mcp__onshape_mcp__create_sketch_circle",
    "mcp__onshape_mcp__create_sketch_line",
    "mcp__onshape_mcp__create_sketch_arc",
    "mcp__onshape_mcp__create_extrude",
    "mcp__onshape_mcp__create_thicken",
    "mcp__onshape_mcp__create_fillet",
    "mcp__onshape_mcp__create_chamfer",
    "mcp__onshape_mcp__create_revolve",
    "mcp__onshape_mcp__create_linear_pattern",
    "mcp__onshape_mcp__create_circular_pattern",
    "mcp__onshape_mcp__create_boolean",
    "mcp__onshape_mcp__get_features",
    "mcp__onshape_mcp__delete_feature",
    "mcp__onshape_mcp__get_variables",
    "mcp__onshape_mcp__set_variable",
    "mcp__onshape_mcp__get_assembly",
    "mcp__onshape_mcp__create_assembly",
    "mcp__onshape_mcp__add_assembly_instance",
    "mcp__onshape_mcp__transform_instance",
    "mcp__onshape_mcp__create_fastened_mate",
    "mcp__onshape_mcp__create_revolute_mate",
    "mcp__onshape_mcp__create_slider_mate",
    "mcp__onshape_mcp__create_cylindrical_mate",
    "mcp__onshape_mcp__create_mate_connector",
    "mcp__onshape_mcp__get_assembly_features",
    "mcp__onshape_mcp__check_assembly_interference",
    "mcp__onshape_mcp__get_assembly_positions",
    "mcp__onshape_mcp__set_instance_position",
    "mcp__onshape_mcp__align_instance_to_face",
    "mcp__onshape_mcp__get_body_details",
    "mcp__onshape_mcp__get_face_coordinate_system",
    "mcp__onshape_mcp__eval_featurescript",
    "mcp__onshape_mcp__get_bounding_box",
    "mcp__onshape_mcp__export_part_studio",
    "mcp__onshape_mcp__export_assembly",
    # DFM tools
    "mcp__dfm_mcp__inspect_sheet_metal",
]


def get_activity_text(msg: Any) -> str | None:
    try:
        if "Assistant" in msg.__class__.__name__:
            if hasattr(msg, "content") and msg.content:
                first_content = msg.content[0] if isinstance(msg.content, list) else msg.content
                if hasattr(first_content, "name"):
                    return f"Using: {first_content.name}()"
            return "Thinking..."
        elif "User" in msg.__class__.__name__:
            return "Tool completed"
    except (AttributeError, IndexError):
        pass
    return None


def print_activity(msg: Any) -> None:
    activity = get_activity_text(msg)
    if activity:
        print(activity)


async def send_query(
    prompt: str,
    model: str = DEFAULT_MODEL,
    continue_conversation: bool = False,
    permission_mode: Literal["default", "plan", "acceptEdits"] = "acceptEdits",
    activity_handler: Callable[[Any], None | Any] = print_activity,
    display_result: bool = True,
) -> tuple[str | None, list]:
    """
    Send a query to the Onshape agent.

    Args:
        prompt: The query to send
        model: Claude model to use
        continue_conversation: Continue the previous conversation if True
        permission_mode: Tool execution permission mode
        activity_handler: Callback for activity updates
        display_result: Print the final result if True

    Returns:
        Tuple of (result text, all messages)
    """
    options = ClaudeAgentOptions(
        model=model,
        mcp_servers=ONSHAPE_MCP_SERVER,
        allowed_tools=ONSHAPE_TOOLS,
        continue_conversation=continue_conversation,
        system_prompt=(
            "You are an Onshape assistant with DFM (Design for Manufacturability) expertise. "
            "Use the Onshape tools to manage CAD documents, parts, and assemblies. "
            "Use the inspect_sheet_metal tool to run DFM checks on sheet metal parts, "
            "validating hole diameters against thickness, edge clearances, and hole spacing."
        ),
        permission_mode=permission_mode,
        cwd=os.path.dirname(os.path.abspath(__file__)),
    )

    result = None
    messages: list[Any] = []

    async with ClaudeSDKClient(options=options) as agent:
        await agent.query(prompt=prompt)
        async for msg in agent.receive_response():
            messages.append(msg)
            if asyncio.iscoroutinefunction(activity_handler):
                await activity_handler(msg)
            else:
                activity_handler(msg)

            if hasattr(msg, "result"):
                result = msg.result

    if display_result and result:
        print("\n--- Result ---")
        print(result)

    return result, messages


if __name__ == "__main__":
    asyncio.run(send_query("List all documents in my Onshape workspace. Open the part Sheetmetal and run DFM checks on it."))
