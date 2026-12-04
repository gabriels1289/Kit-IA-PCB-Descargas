"""Version-checked experimental MCP profile, used only by the evaluation harness."""
from importlib.metadata import version
from mcp_server_kicad import footprint, pcb, project, schematic, symbol
from mcp_server_kicad._shared import build_server

ALLOWED = {
    "get_schematic_summary", "list_schematic_components", "list_schematic_labels",
    "list_schematic_wires", "list_schematic_global_labels", "list_schematic_hierarchical_labels",
    "list_schematic_sheets", "list_schematic_junctions", "list_schematic_no_connects",
    "list_schematic_bus_entries", "get_symbol_pins", "get_pin_positions", "get_net_connections",
    "list_pcb_footprints", "list_pcb_traces", "list_pcb_nets", "list_pcb_zones", "list_pcb_layers",
    "list_pcb_graphic_items", "get_board_info", "get_footprint_pads", "check_placement",
    "get_footprint_bounds", "validate_board", "list_lib_symbols", "get_symbol_info",
    "list_lib_footprints", "get_footprint_info", "validate_hierarchy", "is_root_schematic",
    "list_hierarchy", "get_sheet_info", "trace_hierarchical_net", "list_cross_sheet_nets",
    "get_symbol_instances", "get_version",
}

if version("mcp-server-kicad") != "0.20.1":
    raise RuntimeError("El perfil experimental sólo admite la versión evaluada 0.20.1.")
registry = {}
for module in (schematic, pcb, symbol, footprint, project):
    registry.update(module.mcp._tool_manager._tools)
if {name for name, tool in registry.items() if getattr(tool.annotations, "read_only_hint", False) is True} != ALLOWED:
    raise RuntimeError("Cambió la superficie de herramientas; repetir auditoría.")
server = build_server("pcb-kicad-readonly-evaluation", "Read-only source inspection. Tool names outside this profile are unavailable.")
server._tool_manager._tools.update({name: registry[name] for name in sorted(ALLOWED)})
server.run(transport="stdio")
