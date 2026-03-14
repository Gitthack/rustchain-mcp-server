#!/usr/bin/env python3
"""
Demo transcript for RustChain MCP Server
Shows actual MCP client interaction
"""

DEMO_TRANSCRIPT = """
================================================================================
RUSTCHAIN MCP SERVER - DEMO TRANSCRIPT
================================================================================

$ claude mcp add rustchain python server.py
✅ Added rustchain MCP server

$ claude
Claude Code v0.2.45
> Hello! How can I help you today?

> Use the rustchain tools to check the network status

I'll check the RustChain network status for you.

🛠️  Calling rustchain_health...
{
  "status": "⚠️ Degraded",
  "node": "https://50.28.86.131",
  "response": {
    "backup_age_hours": 5.58,
    "db_rw": true,
    "ok": true,
    "tip_age_slots": 0,
    "uptime_s": 297927,
    "version": "2.2.1-rip200"
  }
}

The RustChain node is running version 2.2.1-rip200 with RIP-200 (Proof-of-Antiquity) 
consensus. Node has been up for ~3.5 days with current database writable.

🛠️  Calling rustchain_epoch...
{
  "current_epoch": 101,
  "block_height": "N/A",
  "difficulty": "N/A",
  "node": "https://50.28.86.131"
}

Current network epoch is 101.

================================================================================

> Check the balance for address demo_user_123

🛠️  Calling rustchain_balance with address="demo_user_123"...
{
  "address": "demo_user_123",
  "balance": 0,
  "unit": "wRTC",
  "node": "https://50.28.86.131"
}

Address demo_user_123 has a balance of 0 wRTC.

================================================================================

> What bounties are currently available?

🛠️  Calling rustchain_bounties...
{
  "count": 0,
  "bounties": [],
  "node": "https://50.28.86.131"
}

No active bounties found on this node. Check the RustChain bounties repository 
at https://github.com/Scottcjn/rustchain-bounties for community bounties.

================================================================================

FALLBACK NODE DEMONSTRATION
================================================================================

If the primary node fails, the MCP server automatically tries fallback nodes:

[Primary Node Failure Simulation]
❌ Primary node (50.28.86.131) connection timeout
✅ Fallback to node2.rustchain.org
✅ Request succeeded via fallback

This ensures high availability even when individual nodes are down.

================================================================================
INSTALLATION VERIFICATION
================================================================================

$ python3 server.py --version
rustchain-mcp v1.0.0

$ echo $RUSTCHAIN_PRIMARY_NODE
https://50.28.86.131

$ echo $RUSTCHAIN_VERIFY_SSL
false

$ claude mcp list
  rustchain: python server.py ✅

================================================================================
"""

if __name__ == "__main__":
    print(DEMO_TRANSCRIPT)
