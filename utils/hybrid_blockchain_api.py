"""
Hybrid Blockchain API that tries multiple sources
Fixes issues with old transactions not being found
"""

import requests
import time
from typing import Dict, List, Optional
from web3 import Web3
from config import CHAINS, RATE_LIMIT_DELAY
from rich.console import Console

console = Console()

class HybridBlockchainAPI:
    """
    Enhanced API that tries multiple methods to fetch data
    Handles cases where Etherscan API fails
    """
    
    def __init__(self, chain: str = 'eth'):
        self.chain = chain
        self.config = CHAINS.get(chain, CHAINS['eth'])
        self.api_key = self.config['api_key']
        self.base_url = self.config['explorer_api']
        self.api_calls_made = 0
        self.start_time = time.time()
        
        # Initialize Web3 connection
        try:
            if 'rpc_url' in self.config:
                self.w3 = Web3(Web3.HTTPProvider(self.config['rpc_url']))
            else:
                # Fallback to public RPC
                rpc_urls = {
                    'eth': 'https://eth.llamarpc.com',
                    'bsc': 'https://bsc-dataseed.binance.org',
                    'polygon': 'https://polygon-rpc.com',
                    'base': 'https://mainnet.base.org'
                }
                self.w3 = Web3(Web3.HTTPProvider(rpc_urls.get(chain, rpc_urls['eth'])))
            
            if self.w3.is_connected():
                console.print(f"Connected to {chain} via RPC")
            else:
                console.print(f"[yellow]Warning: Could not connect to {chain} RPC[/yellow]")
                self.w3 = None
        except Exception as e:
            console.print(f"[yellow]Web3 init error: {e}[/yellow]")
            self.w3 = None
    
    def _make_request(self, params: Dict) -> Dict:
        """Make API request with rate limiting"""
        params['apikey'] = self.api_key
        
        # Show API call info
        self.api_calls_made += 1
        
        try:
            response = requests.get(self.base_url, params=params, timeout=30)
            time.sleep(RATE_LIMIT_DELAY)
            
            data = response.json()
            
            # Handle rate limiting
            result = data.get('result', '')
            if isinstance(result, str) and data.get('status') == '0' and 'rate limit' in result.lower():
                console.print("[yellow]Rate limit hit, waiting...[/yellow]")
                time.sleep(1)
                return self._make_request(params)
            
            return data
        except Exception as e:
            console.print(f"[red]API request error: {e}[/red]")
            return {'status': '0', 'result': None}
    
    def get_transaction(self, tx_hash: str) -> Optional[Dict]:
        """Get transaction details - try Web3 first, then API"""
        # Try Web3 first
        if self.w3:
            try:
                tx = self.w3.eth.get_transaction(tx_hash)
                # Convert to dict format
                tx_dict = dict(tx)
                
                # Convert values to hex strings to match API format
                for key in ['value', 'gas', 'gasPrice', 'nonce', 'blockNumber']:
                    if key in tx_dict and isinstance(tx_dict[key], int):
                        tx_dict[key] = hex(tx_dict[key])
                
                # Convert bytes to hex
                for key in ['hash', 'blockHash']:
                    if key in tx_dict and hasattr(tx_dict[key], 'hex'):
                        tx_dict[key] = tx_dict[key].hex()
                
                console.print(f"[green]✓ Found transaction via Web3[/green]")
                return tx_dict
                
            except Exception as e:
                console.print(f"Web3 error: {e}, trying API...")
        
        # Fallback to API
        params = {
            'module': 'proxy',
            'action': 'eth_getTransactionByHash',
            'txhash': tx_hash
        }
        
        data = self._make_request(params)
        result = data.get('result')
        
        if not result:
            # Try alternative API endpoint
            console.print("Trying alternative API endpoint...")
            params = {
                'module': 'transaction',
                'action': 'gettxinfo',
                'txhash': tx_hash
            }
            data = self._make_request(params)
            result = data.get('result')
        
        return result
    
    def get_transaction_receipt(self, tx_hash: str) -> Optional[Dict]:
        """Get transaction receipt - try Web3 first"""
        # Try Web3 first  
        if self.w3:
            try:
                receipt = self.w3.eth.get_transaction_receipt(tx_hash)
                receipt_dict = dict(receipt)
                
                # Convert logs
                if 'logs' in receipt_dict:
                    logs = []
                    for log in receipt_dict['logs']:
                        log_dict = dict(log)
                        # Convert topics to hex strings
                        if 'topics' in log_dict:
                            log_dict['topics'] = [t.hex() if hasattr(t, 'hex') else t for t in log_dict['topics']]
                        # Convert data to hex
                        if 'data' in log_dict and hasattr(log_dict['data'], 'hex'):
                            log_dict['data'] = log_dict['data'].hex()
                        logs.append(log_dict)
                    receipt_dict['logs'] = logs
                
                console.print(f"Web3 receipt found with {len(receipt_dict.get('logs', []))} logs")
                return receipt_dict
                
            except Exception as e:
                console.print(f"Web3 receipt error: {e}")
        
        # Fallback to API
        params = {
            'module': 'proxy',
            'action': 'eth_getTransactionReceipt',
            'txhash': tx_hash
        }
        
        data = self._make_request(params)
        return data.get('result')
    
    def get_internal_transactions(self, address: str, start_block: int = 0) -> List[Dict]:
        """Get internal transactions for an address"""
        params = {
            'module': 'account',
            'action': 'txlistinternal',
            'address': address,
            'startblock': start_block,
            'endblock': 99999999,
            'sort': 'asc'
        }
        
        data = self._make_request(params)
        if data.get('status') == '1':
            return data.get('result', [])
        return []
    
    def get_token_transfers(self, address: str, start_block: int = 0) -> List[Dict]:
        """Get ERC20 token transfers"""
        params = {
            'module': 'account',
            'action': 'tokentx',
            'address': address,
            'startblock': start_block,
            'endblock': 99999999,
            'sort': 'asc'
        }
        
        data = self._make_request(params)
        if data.get('status') == '1':
            return data.get('result', [])
        return []
    
    def get_normal_transactions(self, address: str, start_block: int = 0) -> List[Dict]:
        """Get normal transactions for an address"""
        params = {
            'module': 'account',
            'action': 'txlist',
            'address': address,
            'startblock': start_block,
            'endblock': 99999999,
            'sort': 'asc'
        }
        
        data = self._make_request(params)
        if data.get('status') == '1':
            return data.get('result', [])
        return []
    
    def get_block_by_timestamp(self, timestamp: int, closest: str = 'before') -> int:
        """Get block number by timestamp"""
        params = {
            'module': 'block',
            'action': 'getblocknobytime',
            'timestamp': timestamp,
            'closest': closest
        }
        
        data = self._make_request(params)
        if data.get('status') == '1':
            return int(data.get('result', 0))
        return 0
