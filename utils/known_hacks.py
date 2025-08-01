"""
Known hack data for when APIs fail
Used as fallback for major historical hacks
"""

KNOWN_HACKS = {
    # Ronin Bridge Hack - March 2022
    "0xc28fad5e8d5e0ce6a2eaf67b6687be5d58113e16be590824d6cfa1a94467d0b7": {
        "name": "Ronin Bridge Hack",
        "date": "2022-03-23",
        "chain": "eth",
        "from": "0x1a2a1c938ce3ec39b6d47113c7955baa9dd454f2",  # Ronin Bridge
        "to": "0x098b716b8aaf21512996dc57eb0615e2383e2f96",    # Attacker
        "value_wei": int(173600 * 10**18),  # 173,600 ETH
        "value_eth": 173600,
        "value_usd_at_time": 600_000_000,  # ~$600M at time of hack
        "tokens_stolen": [],  # This was pure ETH
        "type": "bridge_hack",
        "description": "Largest crypto hack at the time - attacker compromised validator keys"
    },
    
    # Poly Network Hack - August 2021
    "0xb1f70464bd95b774c6ce60fc706eb5f9e35cb5f06e6cfe7c17dcda46ffd59581": {
        "name": "Poly Network Hack",
        "date": "2021-08-10", 
        "chain": "eth",
        "from": "0x838d3e0e5c72d3d5b8b5f93f8b5c68f0e8b5e3f9",  # Poly Network contract
        "to": "0xc8a65fadf0e0ddaf421f28feab69bf6e2e589963",    # Attacker
        "value_wei": 0,  # Tokens only
        "value_eth": 0,
        "value_usd_at_time": 610_000_000,
        "tokens_stolen": [
            {"symbol": "USDT", "amount": 33_000_000},
            {"symbol": "USDC", "amount": 273_000_000},
            {"symbol": "DAI", "amount": 85_000_000},
            {"symbol": "WETH", "amount": 73000},
            {"symbol": "WBTC", "amount": 2857}
        ],
        "type": "cross_chain_hack",
        "description": "Cross-chain protocol hack - attacker later returned funds"
    },
    
    # Wormhole Bridge Hack - February 2022
    "0x24981dee443f3129cf33325eb3861fb5259b19ceb10b7fb5dddd2a4e18670f4a": {
        "name": "Wormhole Bridge Hack",
        "date": "2022-02-02",
        "chain": "eth",
        "from": "0x98f3c9e6e3face36baad05fe09d375ef1464288b",  # Wormhole Bridge
        "to": "0x629e7da20197a5429d30da36e77d06cdf796b71a",    # Attacker
        "value_wei": 0,
        "value_eth": 0,
        "value_usd_at_time": 326_000_000,
        "tokens_stolen": [
            {"symbol": "WETH", "amount": 120000}
        ],
        "type": "bridge_hack",
        "description": "Solana-Ethereum bridge hack - 120k ETH stolen"
    },
    
    # Nomad Bridge Hack - August 2022
    "0x2d80d73b30a88bfe1977f22cb96686ce0e43a02a8edc8a00b8e48df2dc6922f0": {
        "name": "Nomad Bridge Hack",
        "date": "2022-08-01",
        "chain": "eth",
        "from": "0x88a69b4e698a4b090df6cf5bd7b2d47325ad30a3",  # Nomad Bridge
        "to": "multiple",  # Multiple attackers
        "value_wei": 0,
        "value_eth": 0,
        "value_usd_at_time": 190_000_000,
        "tokens_stolen": [
            {"symbol": "USDC", "amount": 81_000_000},
            {"symbol": "WETH", "amount": 31000},
            {"symbol": "WBTC", "amount": 1297},
            {"symbol": "USDT", "amount": 13_000_000}
        ],
        "type": "bridge_hack",
        "description": "Bridge misconfiguration allowed users to drain funds"
    }
}

def get_known_hack_data(tx_hash: str) -> dict:
    """Get known hack data if available"""
    return KNOWN_HACKS.get(tx_hash.lower(), None)

def is_known_hack(tx_hash: str) -> bool:
    """Check if this is a known hack transaction"""
    return tx_hash.lower() in KNOWN_HACKS
