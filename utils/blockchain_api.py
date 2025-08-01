"""
Blockchain API wrapper utilities
"""
import requests
import time
from typing import Dict, List, Optional
from config import CHAINS, RATE_LIMIT_DELAY
from rich.console import Console

console = Console()

class BlockchainAPI:
    def __init__(self, chain: str = 'eth'):
        self.chain = chain
        self.config = CHAINS.get(chain, CHAINS['eth'])
        self.api_key = self.config['api_key']
        self.base_url = self.config['explorer_api']
        self.api_calls_made = 0
        self.start_time = time.time()
        
    def _make_request(self, params: Dict) -> Dict:
        """Make API request with rate limiting"""
        params['apikey'] = self.api_key
        
        # For V2 API, add chain ID if using unified endpoint
        if 'api.etherscan.io/v2' in self.base_url:
            params['chainid'] = self.config['chain_id']
        
        # Show API call info in debug mode
        self.api_calls_made += 1
        if self.api_calls_made % 10 == 0:
            elapsed = time.time() - self.start_time
            console.print(f"[dim]API calls: {self.api_calls_made} | Time: {elapsed:.1f}s[/dim]")
        
        response = requests.get(self.base_url, params=params, timeout=30)
        time.sleep(RATE_LIMIT_DELAY)  # Rate limiting
        
        data = response.json()
        
        # Handle rate limiting
        result = data.get('result', '')
        if isinstance(result, str) and data.get('status') == '0' and 'rate limit' in result.lower():
            console.print("[yellow]Rate limit hit, waiting...[/yellow]")
            time.sleep(1)  # Extra delay on rate limit
            return self._make_request(params)
        
        return data
    
    def get_transaction(self, tx_hash: str) -> Optional[Dict]:
        """Get transaction details"""
        params = {
            'module': 'proxy',
            'action': 'eth_getTransactionByHash',
            'txhash': tx_hash
        }
        
        data = self._make_request(params)
        return data.get('result')
    
    def get_transaction_receipt(self, tx_hash: str) -> Optional[Dict]:
        """Get transaction receipt with logs"""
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

class MultiChainAPI:
    """Wrapper for multi-chain operations"""
    def __init__(self):
        self.apis = {
            chain: BlockchainAPI(chain) 
            for chain in CHAINS.keys()
        }
    
    def get_api(self, chain: str) -> BlockchainAPI:
        """Get API for specific chain"""
        return self.apis.get(chain, self.apis['eth'])
