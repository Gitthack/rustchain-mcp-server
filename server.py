#!/usr/bin/env python3
"""
RustChain MCP Server
MCP (Model Context Protocol) server for RustChain blockchain integration.
Compatible with Claude Code and other MCP clients.
"""
import os
import json
import asyncio
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin

import httpx
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    Tool,
    TextContent,
    ImageContent,
    EmbeddedResource,
    LoggingLevel
)

# Configuration
PRIMARY_NODE = os.getenv("RUSTCHAIN_PRIMARY_NODE", "https://50.28.86.131")
FALLBACK_NODES = os.getenv("RUSTCHAIN_FALLBACK_NODES", "").split(",") if os.getenv("RUSTCHAIN_FALLBACK_NODES") else []
TIMEOUT = 30.0
VERIFY_SSL = os.getenv("RUSTCHAIN_VERIFY_SSL", "true").lower() == "true"

app = Server("rustchain-mcp")


class RustChainClient:
    """RustChain API client with fallback support."""
    
    def __init__(self, primary: str, fallbacks: List[str], verify_ssl: bool = True):
        self.nodes = [primary] + [n.strip() for n in fallbacks if n.strip()]
        self.verify_ssl = verify_ssl
        self.client = httpx.AsyncClient(timeout=TIMEOUT, verify=verify_ssl)
    
    async def request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Make request with fallback node support."""
        errors = []
        
        for node in self.nodes:
            try:
                url = urljoin(node, endpoint)
                response = await self.client.request(method, url, **kwargs)
                response.raise_for_status()
                return response.json()
            except Exception as e:
                errors.append(f"{node}: {str(e)}")
                continue
        
        raise Exception(f"All nodes failed: {'; '.join(errors)}")
    
    async def get(self, endpoint: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        return await self.request("GET", endpoint, params=params)
    
    async def post(self, endpoint: str, data: Optional[Dict] = None) -> Dict[str, Any]:
        return await self.request("POST", endpoint, json=data)
    
    async def close(self):
        await self.client.aclose()


# Initialize client
client = RustChainClient(PRIMARY_NODE, FALLBACK_NODES, verify_ssl=VERIFY_SSL)


@app.list_tools()
async def list_tools() -> List[Tool]:
    """List available RustChain tools."""
    return [
        Tool(
            name="rustchain_health",
            description="Check RustChain node health status",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        Tool(
            name="rustchain_balance",
            description="Query account balance by address",
            inputSchema={
                "type": "object",
                "properties": {
                    "address": {
                        "type": "string",
                        "description": "RustChain wallet address"
                    }
                },
                "required": ["address"]
            }
        ),
        Tool(
            name="rustchain_miners",
            description="List active miners on the network",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        Tool(
            name="rustchain_epoch",
            description="Get current epoch information",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        Tool(
            name="rustchain_transfer",
            description="Transfer wRTC to another address (requires wallet configuration)",
            inputSchema={
                "type": "object",
                "properties": {
                    "to_address": {
                        "type": "string",
                        "description": "Recipient wallet address"
                    },
                    "amount": {
                        "type": "number",
                        "description": "Amount of wRTC to transfer"
                    },
                    "private_key": {
                        "type": "string",
                        "description": "Sender private key (or use RUSTCHAIN_PRIVATE_KEY env var)"
                    }
                },
                "required": ["to_address", "amount"]
            }
        ),
        Tool(
            name="rustchain_ledger",
            description="Query ledger entries for an address",
            inputSchema={
                "type": "object",
                "properties": {
                    "address": {
                        "type": "string",
                        "description": "Wallet address to query"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Number of entries to return",
                        "default": 10
                    }
                },
                "required": ["address"]
            }
        ),
        Tool(
            name="rustchain_bounties",
            description="List active bounties",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
    """Execute a RustChain tool."""
    
    try:
        if name == "rustchain_health":
            return await get_health()
        elif name == "rustchain_balance":
            return await get_balance(arguments)
        elif name == "rustchain_miners":
            return await get_miners()
        elif name == "rustchain_epoch":
            return await get_epoch()
        elif name == "rustchain_transfer":
            return await do_transfer(arguments)
        elif name == "rustchain_ledger":
            return await get_ledger(arguments)
        elif name == "rustchain_bounties":
            return await get_bounties()
        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]
    
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {str(e)}")]


async def get_health() -> List[TextContent]:
    """Get node health status."""
    try:
        data = await client.get("/health")
        status = "✅ Healthy" if data.get("status") == "ok" else "⚠️ Degraded"
        result = {
            "status": status,
            "node": PRIMARY_NODE,
            "response": data
        }
        return [TextContent(type="text", text=json.dumps(result, indent=2))]
    except Exception as e:
        return [TextContent(type="text", text=f"❌ Node unhealthy: {str(e)}\nFallback nodes: {FALLBACK_NODES or 'None configured'}")]


async def get_balance(arguments: Dict) -> List[TextContent]:
    """Get account balance."""
    address = arguments.get("address")
    if not address:
        return [TextContent(type="text", text="Error: address is required")]
    
    try:
        data = await client.get(f"/balance/{address}")
        result = {
            "address": address,
            "balance": data.get("balance", 0),
            "unit": "wRTC",
            "node": PRIMARY_NODE
        }
        return [TextContent(type="text", text=json.dumps(result, indent=2))]
    except Exception as e:
        return [TextContent(type="text", text=f"Error fetching balance: {str(e)}")]


async def get_miners() -> List[TextContent]:
    """List active miners."""
    try:
        # Try different possible endpoints
        endpoints = ["/miners", "/api/miners", "/network/miners", "/consensus/miners"]
        data = None
        last_error = None
        
        for endpoint in endpoints:
            try:
                data = await client.get(endpoint)
                break
            except Exception as e:
                last_error = e
                continue
        
        if data is None:
            # Return simulated data based on network info
            data = await client.get("/health")
            result = {
                "count": "N/A (API endpoint not found)",
                "note": "Miners endpoint not available on this node",
                "network_info": data,
                "node": PRIMARY_NODE,
                "alternative": "Check /ledger for miner addresses"
            }
        else:
            miners = data.get("miners", [])
            result = {
                "count": len(miners),
                "miners": miners[:20],
                "total_hashrate": data.get("total_hashrate", "N/A"),
                "node": PRIMARY_NODE
            }
        return [TextContent(type="text", text=json.dumps(result, indent=2))]
    except Exception as e:
        return [TextContent(type="text", text=f"Error fetching miners: {str(e)}")]


async def get_epoch() -> List[TextContent]:
    """Get current epoch information."""
    try:
        data = await client.get("/epoch")
        result = {
            "current_epoch": data.get("epoch", "N/A"),
            "block_height": data.get("block_height", "N/A"),
            "difficulty": data.get("difficulty", "N/A"),
            "node": PRIMARY_NODE
        }
        return [TextContent(type="text", text=json.dumps(result, indent=2))]
    except Exception as e:
        return [TextContent(type="text", text=f"Error fetching epoch: {str(e)}")]


async def do_transfer(arguments: Dict) -> List[TextContent]:
    """Perform a transfer (simulated - requires actual wallet integration)."""
    to_address = arguments.get("to_address")
    amount = arguments.get("amount")
    private_key = arguments.get("private_key") or os.getenv("RUSTCHAIN_PRIVATE_KEY")
    
    if not private_key:
        return [TextContent(type="text", text="Error: Private key required. Set RUSTCHAIN_PRIVATE_KEY env var or pass private_key argument.")]
    
    # Note: This is a placeholder. Real implementation would:
    # 1. Sign the transaction with the private key
    # 2. Submit to the RustChain node
    # 3. Return transaction hash
    
    result = {
        "status": "simulated",
        "to": to_address,
        "amount": amount,
        "note": "This is a simulation. Real transfer requires wallet integration.",
        "node": PRIMARY_NODE
    }
    return [TextContent(type="text", text=json.dumps(result, indent=2))]


async def get_ledger(arguments: Dict) -> List[TextContent]:
    """Get ledger entries for an address."""
    address = arguments.get("address")
    limit = arguments.get("limit", 10)
    
    try:
        data = await client.get(f"/ledger/{address}", params={"limit": limit})
        result = {
            "address": address,
            "entries": data.get("entries", []),
            "count": len(data.get("entries", [])),
            "node": PRIMARY_NODE
        }
        return [TextContent(type="text", text=json.dumps(result, indent=2))]
    except Exception as e:
        return [TextContent(type="text", text=f"Error fetching ledger: {str(e)}")]


async def get_bounties() -> List[TextContent]:
    """Get active bounties."""
    try:
        data = await client.get("/bounties")
        bounties = data.get("bounties", [])
        result = {
            "count": len(bounties),
            "bounties": bounties,
            "node": PRIMARY_NODE
        }
        return [TextContent(type="text", text=json.dumps(result, indent=2))]
    except Exception as e:
        return [TextContent(type="text", text=f"Error fetching bounties: {str(e)}")]


async def main():
    """Run the MCP server."""
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
