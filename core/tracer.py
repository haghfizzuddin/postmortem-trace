"""
Core transaction tracing functionality
"""
from typing import Dict, List, Optional, Set
from web3 import Web3
from utils import BlockchainAPI, format_address, format_value
from config import CHAINS, TORNADO_CASH_CONTRACTS, BRIDGE_CONTRACTS
import time

class TransactionTracer:
    def __init__(self, chain: str = 'eth'):
        self.chain = chain
        self.api = BlockchainAPI(chain)
        self.w3 = Web3(Web3.HTTPProvider(CHAINS[chain]['rpc_url']))
        self.traced_addresses: Set[str] = set()
        self.trace_results: List[Dict] = []
        
    def trace_transaction(self, tx_hash: str, depth: int = 5) -> Dict:
        """Trace a transaction and follow the funds"""
        from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
        from rich.console import Console
        console = Console()
        
        console.print(f"\n🔍 Tracing transaction: {tx_hash}")
        console.print(f"[yellow]Max depth: {depth} | Chain: {self.chain}[/yellow]")
        
        # Get initial transaction
        tx = self.api.get_transaction(tx_hash)
        if not tx:
            return {"error": "Transaction not found"}
        
        # Initialize result
        result = {
            "initial_tx": tx_hash,
            "chain": self.chain,
            "traces": [],
            "total_value": 0,
            "total_eth_moved": 0,
            "token_transfers": {},
            "addresses_involved": set(),
            "depth_reached": 0,
            "unique_eth_movements": {}
        }
        
        # Start tracing with progress
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console
        ) as progress:
            trace_task = progress.add_task(
                f"[cyan]Tracing funds (depth 0/{depth})...[/cyan]", 
                total=100
            )
            
            # Pass progress to recursive function
            self._trace_recursive(
                address=tx['to'],
                start_block=int(tx['blockNumber'], 16),
                depth=depth,
                current_depth=0,
                result=result,
                progress=progress,
                task_id=trace_task
            )
        
        # Convert sets to lists for JSON serialization
        result['addresses_involved'] = list(result['addresses_involved'])
        
        return result
    
    def _trace_recursive(self, address: str, start_block: int, depth: int, 
                        current_depth: int, result: Dict, progress=None, task_id=None):
        """Recursively trace transactions"""
        if current_depth >= depth or not address:
            return
        
        if address.lower() in self.traced_addresses:
            return
        
        self.traced_addresses.add(address.lower())
        result['addresses_involved'].add(address)
        
        # Update progress
        if progress and task_id is not None:
            progress_pct = (current_depth / depth) * 100
            progress.update(
                task_id, 
                completed=progress_pct,
                description=f"[cyan]Tracing funds (depth {current_depth}/{depth}, {len(self.traced_addresses)} addresses)...[/cyan]"
            )
        
        # Get all transactions from this address
        transactions = self.api.get_normal_transactions(address, start_block)
        internal_txs = self.api.get_internal_transactions(address, start_block)
        token_transfers = self.api.get_token_transfers(address, start_block)
        
        # Combine and sort by block number
        all_txs = self._combine_transactions(transactions, internal_txs, token_transfers)
        
        # Process transactions
        for tx in all_txs[:10]:  # Limit to prevent too deep recursion
            if tx['from'].lower() == address.lower():
                # Outgoing transaction
                trace_entry = {
                    "depth": current_depth + 1,
                    "type": tx.get('type', 'transfer'),
                    "from": tx['from'],
                    "to": tx['to'],
                    "value": tx.get('value', '0'),
                    "hash": tx.get('hash', ''),
                    "block": tx.get('blockNumber', ''),
                    "timestamp": tx.get('timeStamp', ''),
                    "token": tx.get('tokenSymbol', CHAINS[self.chain]['native_token'])
                }
                
                # Check if it's a mixer or bridge
                to_lower = tx['to'].lower() if tx['to'] else ''
                
                # Check Tornado Cash
                tornado_addresses = []
                if self.chain in TORNADO_CASH_CONTRACTS:
                    tornado_addresses = [addr.lower() for addr in TORNADO_CASH_CONTRACTS[self.chain].values()]
                if to_lower in tornado_addresses:
                    trace_entry['is_mixer'] = True
                
                # Check bridges
                bridge_addresses = []
                for bridge_data in BRIDGE_CONTRACTS.values():
                    if self.chain in bridge_data:
                        bridge_addresses.append(bridge_data[self.chain].lower())
                if to_lower in bridge_addresses:
                    trace_entry['is_bridge'] = True
                
                result['traces'].append(trace_entry)
                
                # Only count ETH value, not token transfers
                if tx.get('type') != 'token':
                    result['total_value'] += int(tx.get('value', '0'))
                
                result['depth_reached'] = max(result['depth_reached'], current_depth + 1)
                
                # Continue tracing from recipient
                if tx['to']:
                    self._trace_recursive(
                        address=tx['to'],
                        start_block=int(tx.get('blockNumber', start_block)),
                        depth=depth,
                        current_depth=current_depth + 1,
                        result=result,
                        progress=progress,
                        task_id=task_id
                    )
    
    def _combine_transactions(self, normal: List[Dict], internal: List[Dict], 
                            tokens: List[Dict]) -> List[Dict]:
        """Combine different transaction types and sort by block"""
        all_txs = []
        
        # Add normal transactions
        for tx in normal:
            tx['type'] = 'normal'
            all_txs.append(tx)
        
        # Add internal transactions
        for tx in internal:
            tx['type'] = 'internal'
            all_txs.append(tx)
        
        # Add token transfers
        for tx in tokens:
            tx['type'] = 'token'
            all_txs.append(tx)
        
        # Sort by block number
        all_txs.sort(key=lambda x: int(x.get('blockNumber', '0')))
        
        return all_txs
    
    def trace_multiple(self, tx_hashes: List[str], depth: int = 5) -> List[Dict]:
        """Trace multiple transactions"""
        results = []
        
        for i, tx_hash in enumerate(tx_hashes):
            print(f"\n[{i+1}/{len(tx_hashes)}] Processing {tx_hash}")
            result = self.trace_transaction(tx_hash, depth)
            results.append(result)
            
            # Reset for next trace
            self.traced_addresses.clear()
            
            # Rate limiting
            time.sleep(0.5)
        
        return results
    
    def get_fund_flow_summary(self, trace_result: Dict) -> Dict:
        """Generate a summary of fund flows"""
        summary = {
            "total_hops": len(trace_result['traces']),
            "unique_addresses": len(trace_result['addresses_involved']),
            "total_value_wei": trace_result['total_value'],
            "total_value_formatted": format_value(trace_result['total_value']),
            "max_depth_reached": trace_result['depth_reached'],
            "flow_chart": self._generate_flow_chart(trace_result['traces'])
        }
        
        return summary
    
    def _generate_flow_chart(self, traces: List[Dict]) -> str:
        """Generate a simple text-based flow chart"""
        if not traces:
            return "No fund flows detected"
        
        chart = []
        for trace in traces[:10]:  # Limit for readability
            indent = "  " * (trace['depth'] - 1)
            from_addr = format_address(trace['from'])
            to_addr = format_address(trace['to'])
            value = format_value(int(trace['value']))
            
            chart.append(f"{indent}└─> {from_addr} → {to_addr} ({value})")
        
        return "\n".join(chart)
