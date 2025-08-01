"""
Alternative blockchain data fetcher using Web3 RPC instead of scanner APIs
"""

from web3 import Web3
from typing import Dict, List, Optional
import json
from datetime import datetime
from rich.console import Console

console = Console()

class Web3DataFetcher:
    """Fetch blockchain data using Web3 RPC endpoints"""
    
    def __init__(self, rpc_url: str):
        self.w3 = Web3(Web3.HTTPProvider(rpc_url))
        self.connected = self.w3.is_connected()
        
        if self.connected:
            console.print(f"[green]✓ Connected to RPC[/green]")
        else:
            console.print(f"[red]✗ Failed to connect to RPC[/red]")
    
    def get_transaction(self, tx_hash: str) -> Optional[Dict]:
        """Get transaction details"""
        try:
            tx = self.w3.eth.get_transaction(tx_hash)
            return {
                'hash': tx_hash,
                'from': tx['from'],
                'to': tx['to'],
                'value': str(tx['value']),
                'blockNumber': tx['blockNumber'],
                'gas': tx['gas'],
                'gasPrice': str(tx['gasPrice']),
                'input': tx['input'].hex()
            }
        except Exception as e:
            console.print(f"[red]Error fetching transaction: {e}[/red]")
            return None
    
    def get_receipt(self, tx_hash: str) -> Optional[Dict]:
        """Get transaction receipt with logs"""
        try:
            receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            return {
                'transactionHash': receipt['transactionHash'].hex(),
                'blockNumber': receipt['blockNumber'],
                'from': receipt['from'],
                'to': receipt['to'],
                'status': receipt['status'],
                'logs': [
                    {
                        'address': log['address'],
                        'topics': [t.hex() for t in log['topics']],
                        'data': log['data'].hex(),
                        'logIndex': log['logIndex']
                    }
                    for log in receipt['logs']
                ]
            }
        except Exception as e:
            console.print(f"[red]Error fetching receipt: {e}[/red]")
            return None
    
    def get_block(self, block_number: int) -> Optional[Dict]:
        """Get block details"""
        try:
            block = self.w3.eth.get_block(block_number)
            return {
                'number': block['number'],
                'timestamp': block['timestamp'],
                'transactions': [tx.hex() for tx in block['transactions']]
            }
        except Exception as e:
            console.print(f"[red]Error fetching block: {e}[/red]")
            return None


# Test with Base RPC
def test_base_rpc():
    """Test fetching data from Base using RPC"""
    
    # Base public RPC endpoints
    base_rpcs = [
        "https://mainnet.base.org",
        "https://base.publicnode.com",
        "https://base-mainnet.public.blastapi.io",
        "https://1rpc.io/base"
    ]
    
    tx_hash = "0x06ce76eae6c12073df4aaf0b4231f951e4153a67f3abc1c1a547eb57d1218150"
    
    for rpc in base_rpcs:
        console.print(f"\n[yellow]Testing RPC: {rpc}[/yellow]")
        
        fetcher = Web3DataFetcher(rpc)
        if not fetcher.connected:
            continue
            
        # Get transaction
        tx = fetcher.get_transaction(tx_hash)
        if tx:
            console.print("[green]✓ Transaction fetched[/green]")
            console.print(f"  From: {tx['from']}")
            console.print(f"  To: {tx['to']}")
            console.print(f"  Value: {int(tx['value']) / 10**18:.4f} ETH")
            console.print(f"  Block: {tx['blockNumber']}")
            
            # Get receipt
            receipt = fetcher.get_receipt(tx_hash)
            if receipt:
                console.print(f"[green]✓ Receipt fetched - {len(receipt['logs'])} logs[/green]")
                
                # Count ERC20 transfers
                transfer_count = 0
                for log in receipt['logs']:
                    if len(log['topics']) > 0 and log['topics'][0] == '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef':
                        transfer_count += 1
                
                console.print(f"  ERC20 Transfer events: {transfer_count}")
                
                # Success - we can use this RPC
                return rpc, fetcher
        else:
            console.print("[red]✗ Failed to fetch transaction[/red]")
    
    return None, None


if __name__ == "__main__":
    working_rpc, fetcher = test_base_rpc()
    
    if working_rpc:
        console.print(f"\n[green]✓ Found working RPC: {working_rpc}[/green]")
    else:
        console.print(f"\n[red]✗ No working RPC found[/red]")
