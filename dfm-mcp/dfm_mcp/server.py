"""DFM MCP server — sheet metal design-for-manufacturability checks."""

import asyncio
import json
import math
import sys
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

app = Server("dfm-mcp")

# ---------------------------------------------------------------------------
# DFM rule constants
# ---------------------------------------------------------------------------

# Hole diameter must be >= MIN_HOLE_DIAMETER_RATIO * thickness
MIN_HOLE_DIAMETER_RATIO = 1.0        # hard minimum (equals thickness)
RECOMMENDED_HOLE_DIAMETER_RATIO = 1.5  # recommended minimum

# Distance from hole edge to sheet edge >= EDGE_CLEARANCE_RATIO * thickness
EDGE_CLEARANCE_RATIO = 1.5

# Distance between two hole edges >= HOLE_SPACING_RATIO * thickness
HOLE_SPACING_RATIO = 2.0


# ---------------------------------------------------------------------------
# Rule engine
# ---------------------------------------------------------------------------

def _edge_distance(cx: float, cy: float, width: float, height: float) -> float:
    """Return the shortest distance from hole center to any sheet edge."""
    return min(cx, width - cx, cy, height - cy)


def _check_hole_diameter(hole: dict[str, Any], thickness: float) -> list[dict]:
    issues = []
    d = hole["diameter"]
    name = hole.get("name", f"hole@({hole['center_x']:.2f},{hole['center_y']:.2f})")

    if d < thickness * MIN_HOLE_DIAMETER_RATIO:
        issues.append({
            "severity": "error",
            "rule": "hole_diameter_vs_thickness",
            "hole": name,
            "message": (
                f"Hole diameter {d:.3f} mm is less than sheet thickness {thickness:.3f} mm. "
                f"Minimum allowed is 1× thickness ({thickness:.3f} mm). "
                "Small holes cause punch breakage and poor hole quality."
            ),
        })
    elif d < thickness * RECOMMENDED_HOLE_DIAMETER_RATIO:
        issues.append({
            "severity": "warning",
            "rule": "hole_diameter_vs_thickness",
            "hole": name,
            "message": (
                f"Hole diameter {d:.3f} mm is between 1× and 1.5× sheet thickness {thickness:.3f} mm. "
                f"Recommended minimum is 1.5× thickness ({thickness * RECOMMENDED_HOLE_DIAMETER_RATIO:.3f} mm). "
                "Consider increasing the diameter to improve tool life."
            ),
        })
    return issues


def _check_hole_edge_distance(
    hole: dict[str, Any], thickness: float, sheet_width: float, sheet_height: float
) -> list[dict]:
    issues = []
    d = hole["diameter"]
    cx, cy = hole["center_x"], hole["center_y"]
    name = hole.get("name", f"hole@({cx:.2f},{cy:.2f})")

    dist_to_edge = _edge_distance(cx, cy, sheet_width, sheet_height)
    # clearance = distance from hole edge to sheet edge
    clearance = dist_to_edge - d / 2
    min_clearance = EDGE_CLEARANCE_RATIO * thickness

    if clearance < 0:
        issues.append({
            "severity": "error",
            "rule": "hole_outside_sheet",
            "hole": name,
            "message": (
                f"Hole center ({cx:.2f}, {cy:.2f}) with diameter {d:.3f} mm "
                "extends outside the sheet boundary. The hole cannot be manufactured."
            ),
        })
    elif clearance < min_clearance:
        issues.append({
            "severity": "error",
            "rule": "hole_edge_distance",
            "hole": name,
            "message": (
                f"Hole edge is {clearance:.3f} mm from the sheet edge, "
                f"but minimum required clearance is {min_clearance:.3f} mm "
                f"(1.5× thickness = 1.5 × {thickness:.3f} mm). "
                "Too little material causes deformation and tearing during punching."
            ),
        })
    return issues


def _check_hole_spacing(holes: list[dict[str, Any]], thickness: float) -> list[dict]:
    """Check that holes are not too close to each other."""
    issues = []
    min_spacing = HOLE_SPACING_RATIO * thickness  # edge-to-edge

    for i in range(len(holes)):
        for j in range(i + 1, len(holes)):
            a, b = holes[i], holes[j]
            cx_a, cy_a = a["center_x"], a["center_y"]
            cx_b, cy_b = b["center_x"], b["center_y"]
            center_dist = math.sqrt((cx_b - cx_a) ** 2 + (cy_b - cy_a) ** 2)
            edge_gap = center_dist - (a["diameter"] / 2 + b["diameter"] / 2)
            name_a = a.get("name", f"hole@({cx_a:.2f},{cy_a:.2f})")
            name_b = b.get("name", f"hole@({cx_b:.2f},{cy_b:.2f})")

            if edge_gap < min_spacing:
                issues.append({
                    "severity": "error",
                    "rule": "hole_spacing",
                    "holes": [name_a, name_b],
                    "message": (
                        f"Edge-to-edge gap between {name_a} and {name_b} is {edge_gap:.3f} mm, "
                        f"but minimum required spacing is {min_spacing:.3f} mm "
                        f"(2× thickness = 2 × {thickness:.3f} mm). "
                        "Close holes cause material distortion and punch interference."
                    ),
                })
    return issues


def run_dfm_checks(
    thickness: float,
    holes: list[dict[str, Any]],
    sheet_width: float,
    sheet_height: float,
) -> dict[str, Any]:
    all_issues: list[dict] = []

    for hole in holes:
        all_issues.extend(_check_hole_diameter(hole, thickness))
        all_issues.extend(_check_hole_edge_distance(hole, thickness, sheet_width, sheet_height))

    all_issues.extend(_check_hole_spacing(holes, thickness))

    errors = [i for i in all_issues if i["severity"] == "error"]
    warnings = [i for i in all_issues if i["severity"] == "warning"]

    return {
        "passed": len(errors) == 0,
        "summary": {
            "holes_checked": len(holes),
            "errors": len(errors),
            "warnings": len(warnings),
            "sheet_thickness_mm": thickness,
            "sheet_dimensions_mm": {"width": sheet_width, "height": sheet_height},
        },
        "rules_applied": [
            f"Minimum hole diameter ≥ {MIN_HOLE_DIAMETER_RATIO}× thickness (error) / {RECOMMENDED_HOLE_DIAMETER_RATIO}× thickness (warning)",
            f"Hole edge to sheet edge clearance ≥ {EDGE_CLEARANCE_RATIO}× thickness",
            f"Hole edge-to-edge spacing ≥ {HOLE_SPACING_RATIO}× thickness",
        ],
        "issues": all_issues,
    }


# ---------------------------------------------------------------------------
# MCP tool definitions
# ---------------------------------------------------------------------------

@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="inspect_sheet_metal",
            description=(
                "Run DFM (Design for Manufacturability) checks on a sheet metal part. "
                "Validates holes against industry rules: "
                "(1) hole diameter must be ≥ sheet thickness, "
                "(2) hole edge must be ≥ 1.5× thickness from the sheet edge, "
                "(3) hole-to-hole edge spacing must be ≥ 2× thickness. "
                "Returns a structured report with pass/fail status and detailed issue descriptions."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "thickness": {
                        "type": "number",
                        "description": "Sheet metal thickness in mm (e.g. 1.5 for 16-gauge steel).",
                    },
                    "sheet_width": {
                        "type": "number",
                        "description": "Width of the sheet metal blank in mm.",
                    },
                    "sheet_height": {
                        "type": "number",
                        "description": "Height of the sheet metal blank in mm.",
                    },
                    "holes": {
                        "type": "array",
                        "description": "List of holes to inspect.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {
                                    "type": "string",
                                    "description": "Optional label for this hole (e.g. 'mounting_hole_1').",
                                },
                                "diameter": {
                                    "type": "number",
                                    "description": "Hole diameter in mm.",
                                },
                                "center_x": {
                                    "type": "number",
                                    "description": "X coordinate of hole center in mm, measured from the left edge.",
                                },
                                "center_y": {
                                    "type": "number",
                                    "description": "Y coordinate of hole center in mm, measured from the bottom edge.",
                                },
                            },
                            "required": ["diameter", "center_x", "center_y"],
                        },
                    },
                },
                "required": ["thickness", "sheet_width", "sheet_height", "holes"],
            },
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    if name != "inspect_sheet_metal":
        return [TextContent(type="text", text=f"Unknown tool: {name}")]

    try:
        thickness = float(arguments["thickness"])
        sheet_width = float(arguments["sheet_width"])
        sheet_height = float(arguments["sheet_height"])
        holes = arguments.get("holes", [])

        if thickness <= 0:
            raise ValueError("thickness must be positive")
        if sheet_width <= 0 or sheet_height <= 0:
            raise ValueError("sheet dimensions must be positive")

        result = run_dfm_checks(thickness, holes, sheet_width, sheet_height)
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    except (KeyError, ValueError, TypeError) as e:
        return [TextContent(type="text", text=json.dumps({"error": str(e)}))]


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

async def _run():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


def main():
    asyncio.run(_run())


if __name__ == "__main__":
    main()
