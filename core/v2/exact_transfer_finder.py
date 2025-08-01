"""
Alternative approach: Use transaction trace to get exact token transfers
"""

from typing import Dict, List, Set, Optional
from web3 import Web3
from eth_utils import to_checksum_address
import requests
import os

class ExactTokenTransferFinder:
    """Find exact token transfers from a transaction using trace data"""
    
    def __init__(self, chain: str = 'base'):
        self.chain = chain
        self.w3 = Web3()
        
        # ERC20 Transfer event signature
        self.transfer_topic = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'
        
    def get_transfers_from_receipt(self, receipt: Dict) -> List[Dict]:
        """Extract token transfers from transaction receipt logs"""
        transfers = []
        
        if not receipt or 'logs' not in receipt:
            return transfers
            
        for log in receipt.get('logs', []):
            # Check if this is an ERC20 Transfer event
            topics = log.get('topics', [])
            if len(topics) >= 3 and topics[0] == self.transfer_topic:
                # Decode the transfer
                token_address = log.get('address')
                from_address = '0x' + topics[1][-40:]  # Remove padding
                to_address = '0x' + topics[2][-40:]    # Remove padding
                
                # Value is in the data field
                value_hex = log.get('data', '0x')
                value = int(value_hex, 16) if value_hex != '0x' else 0
                
                transfers.append({
                    'token_address': token_address,
                    'from': to_checksum_address(from_address),
                    'to': to_checksum_address(to_address),
                    'value': value,
                    'log_index': log.get('logIndex')
                })
                
        return transfers
    
    def filter_exploit_transfers(self, transfers: List[Dict], exploit_contract: str) -> List[Dict]:
        """Filter to only transfers originating from the exploit contract"""
        exploit_transfers = []
        
        exploit_addr_lower = exploit_contract.lower()
        
        for transfer in transfers:
            # Only include if FROM the exploit contract
            if transfer['from'].lower() == exploit_addr_lower:
                exploit_transfers.append(transfer)
                
        return exploit_transfers
    
    def get_token_info(self, token_addresses: List[str]) -> Dict[str, Dict]:
        """Get token information (symbol, decimals) for addresses"""
        # This would normally query the blockchain for token info
        # For now, use known mappings
        known_tokens = {
            # Base mainnet tokens
            '0x833589fcd6edb6e08f4c7c32d4f71b54bda02913': {'symbol': 'USDC', 'decimals': 6},
            '0x4200000000000000000000000000000000000006': {'symbol': 'WETH', 'decimals': 18},
            '0xcbb7c0000ab88b473b1f5afd9ef808440eed33bf': {'symbol': 'cbBTC', 'decimals': 8},
            '0x2ae3f1ec7f1f5012cfeab0185bfc7aa3cf0dec22': {'symbol': 'cbETH', 'decimals': 18},
            '0x50c5725949a6f0c72e6c4a641f24049a917db0cb': {'symbol': 'DAI', 'decimals': 18},
            # Add lowercase versions
            '0x833589fcd6edb6e08f4c7c32d4f71b54bda02913'.lower(): {'symbol': 'USDC', 'decimals': 6},
            '0x4200000000000000000000000000000000000006'.lower(): {'symbol': 'WETH', 'decimals': 18},
            '0xcbb7c0000ab88b473b1f5afd9ef808440eed33bf'.lower(): {'symbol': 'cbBTC', 'decimals': 8},
            '0x2ae3f1ec7f1f5012cfeab0185bfc7aa3cf0dec22'.lower(): {'symbol': 'cbETH', 'decimals': 18},
            '0x50c5725949a6f0c72e6c4a641f24049a917db0cb'.lower(): {'symbol': 'DAI', 'decimals': 18},
        }
        
        token_info = {}
        for addr in token_addresses:
            addr_lower = addr.lower()
            if addr_lower in known_tokens:
                token_info[addr] = known_tokens[addr_lower]
            else:
                # Default for unknown tokens
                token_info[addr] = {'symbol': 'UNKNOWN', 'decimals': 18}
                
        return token_info


def analyze_exploit_transfers_exact(tx_hash: str, receipt: Dict, exploit_contract: str) -> Dict:
    """Analyze exact token transfers from an exploit transaction"""
    finder = ExactTokenTransferFinder()
    
    # Get all transfers from receipt
    all_transfers = finder.get_transfers_from_receipt(receipt)
    
    # Filter to only exploit transfers
    exploit_transfers = finder.filter_exploit_transfers(all_transfers, exploit_contract)
    
    # Get token info
    token_addresses = list(set(t['token_address'] for t in exploit_transfers))
    token_info = finder.get_token_info(token_addresses)
    
    # Calculate totals
    token_totals = {}
    
    for transfer in exploit_transfers:
        token_addr = transfer['token_address']
        info = token_info.get(token_addr, {'symbol': 'UNKNOWN', 'decimals': 18})
        symbol = info['symbol']
        decimals = info['decimals']
        
        # IMPORTANT: Apply decimals to get actual token amount
        value = transfer['value'] / (10 ** decimals)
        
        if symbol not in token_totals:
            token_totals[symbol] = {
                'amount': 0,
                'transfers': 0,
                'recipients': set(),
                'decimals': decimals  # Store decimals for reference
            }
            
        token_totals[symbol]['amount'] += value
        token_totals[symbol]['transfers'] += 1
        token_totals[symbol]['recipients'].add(transfer['to'])
    
    # Convert sets to lists for JSON serialization
    for symbol in token_totals:
        token_totals[symbol]['recipients'] = list(token_totals[symbol]['recipients'])
    
    return {
        'total_transfers': len(exploit_transfers),
        'unique_tokens': len(token_addresses),
        'token_totals': token_totals,
        'raw_transfers': exploit_transfers[:10]  # First 10 for debugging
    }
