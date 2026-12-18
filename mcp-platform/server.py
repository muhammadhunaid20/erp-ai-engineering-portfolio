"""Read-only demonstration MCP server; not connected to an ERP."""
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("ERP AI Engineering Lab")

@mcp.tool()
def get_demo_platform_status() -> dict:
    """Return the implementation status of the demonstration platform."""
    return {
        "platform": "ERP AI Engineering Lab",
        "odoo": "starter addon exists; validation pending",
        "erpnext": "development planned",
        "rag": "design stage",
        "erp_connected_mcp_tools": "not implemented",
        "production_ready": False
    }

if __name__ == "__main__":
    mcp.run()
