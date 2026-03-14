#!/usr/bin/env python3
"""
Test script for RustChain MCP Server
"""
import asyncio
import json
from server import client, get_health, get_balance, get_miners, get_epoch

async def test_server():
    """Test all MCP tools."""
    print("=" * 60)
    print("RustChain MCP Server - Test Suite")
    print("=" * 60)
    
    # Test 1: Health
    print("\n[1] Testing rustchain_health...")
    try:
        result = await get_health()
        print(result[0].text)
    except Exception as e:
        print(f"❌ Failed: {e}")
    
    # Test 2: Balance (test address)
    print("\n[2] Testing rustchain_balance...")
    try:
        result = await get_balance({"address": "test_address_123"})
        print(result[0].text)
    except Exception as e:
        print(f"❌ Failed: {e}")
    
    # Test 3: Miners
    print("\n[3] Testing rustchain_miners...")
    try:
        result = await get_miners()
        print(result[0].text)
    except Exception as e:
        print(f"❌ Failed: {e}")
    
    # Test 4: Epoch
    print("\n[4] Testing rustchain_epoch...")
    try:
        result = await get_epoch()
        print(result[0].text)
    except Exception as e:
        print(f"❌ Failed: {e}")
    
    print("\n" + "=" * 60)
    print("Test Complete")
    print("=" * 60)
    
    await client.close()

if __name__ == "__main__":
    asyncio.run(test_server())
