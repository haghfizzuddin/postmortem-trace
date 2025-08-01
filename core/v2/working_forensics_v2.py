"""
V2 that actually works - based on V1's proven approach
No fake metrics, just real fund tracing with better display
"""

import asyncio
from typing import Dict, List, Optional, Set, Tuple
from decimal import Decimal
from datetime import datetime
from collections import defaultdict
from rich.console import Console
from rich.table import Table
from rich.tree import Tree
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import box

# Import the working parts
try:
    from utils.hybrid_blockchain_api import HybridBlockchainAPI as BlockchainAPI
except:
    from utils import BlockchainAPI

from utils.known_hacks import get_known_hack_data
from config import CHAINS
from .price_fetcher import price_fetcher

console = Console()

class WorkingForensicsV2:
    """V2 that actually traces funds like V1 but with better display"""
    
    def __init__(self, chain: str = 'eth'):
        self.chain = chain
        self.api = BlockchainAPI(chain)
        self.traced_addresses = set()
        self.all_transactions = []
        self.depth_transactions = defaultdict(list)
        
    async def trace_hack(self, tx_hash: str, max_depth: int = 10) -> Dict:
        """
        Trace hack transaction - following V1's proven approach
        """
        console.print(f"\n🔍 Tracing transaction: {tx_hash}")
        console.print(f"Max depth: {max_depth} | Chain: {self.chain}")
        
        start_time = datetime.now()
        
        # Get initial transaction
        tx = self.api.get_transaction(tx_hash)
        if not tx:
            # Try known hacks fallback
            known_hack = get_known_hack_data(tx_hash)
            if known_hack:
                console.print(f"[yellow]Using known hack data: {known_hack['name']}[/yellow]")
                return self._handle_known_hack(known_hack, tx_hash)
            return {"error": "Transaction not found"}
        
        # Initialize tracking
        self.initial_tx = tx
        self.total_value_eth = 0
        self.unique_addresses = set()
        
        # Start recursive tracing
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task(
                f"Tracing funds (depth 0/{max_depth}, 0 addresses)...", 
                total=100
            )
            
            # Trace from initial transaction
            await self._trace_transaction(tx, 0, max_depth, progress, task)
        
        # Build results
        return self._build_results(start_time)
    
    async def _trace_transaction(self, tx: Dict, depth: int, max_depth: int, 
                                progress, task_id) -> None:
        """Recursively trace transaction - the V1 way that works"""
        
        if depth > max_depth:
            return
            
        # Update progress
        progress.update(task_id, 
            description=f"Tracing funds (depth {depth}/{max_depth}, {len(self.unique_addresses)} addresses)...",
            completed=(depth / max_depth) * 100
        )
        
        # Extract transaction details
        from_addr = tx.get('from', '')
        to_addr = tx.get('to', '')
        value_wei = self._get_value_wei(tx)
        block_number = self._get_block_number(tx)
        
        # Track addresses
        if from_addr:
            self.unique_addresses.add(from_addr)
        if to_addr:
            self.unique_addresses.add(to_addr)
        
        # Record main transaction
        if value_wei > 0:
            self.total_value_eth += value_wei / 10**18
            self._record_transaction(depth, from_addr, to_addr, value_wei, 'ETH', tx.get('hash'))
        
        # Get internal transactions (critical for contract interactions)
        if to_addr:
            internal_txs = self.api.get_internal_transactions(to_addr, block_number)
            if internal_txs:
                for itx in internal_txs:
                    if itx.get('hash', '').lower() == tx.get('hash', '').lower():
                        self._process_internal_tx(itx, depth)
        
        # Get token transfers
        if to_addr:
            token_transfers = self.api.get_token_transfers(to_addr, block_number)
            if token_transfers:
                for tt in token_transfers:
                    if int(tt.get('blockNumber', '0')) == block_number:
                        self._process_token_transfer(tt, depth)
        
        # Trace outgoing transactions from recipient
        if depth < max_depth and to_addr and to_addr not in self.traced_addresses:
            self.traced_addresses.add(to_addr)
            outgoing_txs = self.api.get_normal_transactions(to_addr, block_number)
            
            for out_tx in outgoing_txs[:10]:  # Limit per address
                if out_tx.get('from', '').lower() == to_addr.lower():
                    await self._trace_transaction(out_tx, depth + 1, max_depth, progress, task_id)
    
    def _get_value_wei(self, tx: Dict) -> int:
        """Get transaction value in wei"""
        value = tx.get('value', '0')
        if isinstance(value, str):
            return int(value, 16) if value.startswith('0x') else int(value)
        return int(value)
    
    def _get_block_number(self, tx: Dict) -> int:
        """Get block number"""
        block = tx.get('blockNumber', '0')
        if isinstance(block, str):
            return int(block, 16) if block.startswith('0x') else int(block)
        return int(block)
    
    def _process_internal_tx(self, itx: Dict, depth: int):
        """Process internal transaction"""
        value = int(itx.get('value', '0'))
        if value > 0:
            self.total_value_eth += value / 10**18
            self._record_transaction(
                depth,
                itx.get('from', ''),
                itx.get('to', ''),
                value,
                'ETH',
                itx.get('hash'),
                is_internal=True
            )
    
    def _process_token_transfer(self, tt: Dict, depth: int):
        """Process token transfer"""
        symbol = tt.get('tokenSymbol', 'UNKNOWN')
        decimals = int(tt.get('tokenDecimal', '18'))
        value = int(tt.get('value', '0'))
        
        if value > 0:
            self._record_transaction(
                depth,
                tt.get('from', ''),
                tt.get('to', ''),
                value,
                symbol,
                tt.get('hash'),
                decimals=decimals
            )
    
    def _record_transaction(self, depth: int, from_addr: str, to_addr: str, 
                          value: int, token: str, tx_hash: str,
                          is_internal: bool = False, decimals: int = 18):
        """Record a transaction"""
        tx_record = {
            'depth': depth,
            'from': from_addr,
            'to': to_addr,
            'value': value,
            'token': token,
            'hash': tx_hash,
            'is_internal': is_internal,
            'decimals': decimals,
            'value_formatted': value / (10 ** decimals)
        }
        
        self.all_transactions.append(tx_record)
        self.depth_transactions[depth].append(tx_record)
        
        # Track addresses
        if from_addr:
            self.unique_addresses.add(from_addr)
        if to_addr:
            self.unique_addresses.add(to_addr)
    
    def _build_results(self, start_time: datetime) -> Dict:
        """Build results in V1 format with better display"""
        
        # Calculate statistics
        total_txs = len(self.all_transactions)
        depth_stats = []
        
        for depth in sorted(self.depth_transactions.keys()):
            txs = self.depth_transactions[depth]
            total_value = sum(tx['value_formatted'] for tx in txs if tx['token'] == 'ETH')
            depth_stats.append({
                'depth': depth,
                'transactions': len(txs),
                'total_value_eth': total_value,
                'avg_value_eth': total_value / len(txs) if txs else 0
            })
        
        # High value transactions
        high_value_txs = [tx for tx in self.all_transactions 
                         if tx['token'] == 'ETH' and tx['value_formatted'] > 100]
        
        return {
            'initial_transaction': self.initial_tx.get('hash'),
            'initial_from': self.initial_tx.get('from'),
            'initial_to': self.initial_tx.get('to'),
            'total_transactions': total_txs,
            'unique_addresses': len(self.unique_addresses),
            'total_value_eth': self.total_value_eth,
            'depth_stats': depth_stats,
            'high_value_transactions': len(high_value_txs),
            'all_transactions': self.all_transactions,
            'depth_transactions': dict(self.depth_transactions),
            'execution_time': (datetime.now() - start_time).total_seconds()
        }
    
    def _handle_known_hack(self, known_hack: Dict, tx_hash: str) -> Dict:
        """Handle known hack with fallback data"""
        # Create synthetic transaction data
        self._record_transaction(
            0,
            known_hack['from'],
            known_hack['to'],
            known_hack['value_wei'],
            'ETH',
            tx_hash
        )
        
        # Add known token transfers
        for token in known_hack.get('tokens_stolen', []):
            self._record_transaction(
                1,
                known_hack['from'],
                known_hack['to'],
                int(token['amount'] * 10**18),
                token['symbol'],
                tx_hash
            )
        
        return {
            'initial_transaction': tx_hash,
            'initial_from': known_hack['from'],
            'initial_to': known_hack['to'],
            'known_hack': known_hack['name'],
            'total_value_eth': known_hack['value_eth'],
            'total_value_usd': known_hack['value_usd_at_time'],
            'all_transactions': self.all_transactions,
            'depth_transactions': dict(self.depth_transactions)
        }


def display_results_v2(result: Dict):
    """Display results in V1 style but with full addresses and better formatting"""
    
    console.print("\n🔍 Fund Flow Analysis")
    console.print(f"Transaction: {result['initial_transaction']}")
    
    # Initial transaction
    console.print(f"\n💰 INITIAL TRANSACTION (Depth 0)")
    console.print(f"   {result['initial_from']} → {result['initial_to']}")
    
    # Show initial value if available
    depth_txs = result.get('depth_transactions', {})
    if 0 in depth_txs and depth_txs[0]:
        initial_value = depth_txs[0][0]['value_formatted']
        console.print(f"   Value: {initial_value:,.4f} ETH")
    
    # Build tree of transactions by depth
    if depth_txs:
        _display_transaction_tree(depth_txs, result.get('all_transactions', []))
    
    # Summary statistics
    console.print("\n📊 Summary Statistics:")
    
    # Create summary table
    summary_table = Table(box=box.ROUNDED)
    summary_table.add_column("Depth", style="cyan")
    summary_table.add_column("Transactions", style="green")
    summary_table.add_column("Total Value", style="yellow")
    summary_table.add_column("Avg Value", style="magenta")
    
    for stat in result.get('depth_stats', []):
        summary_table.add_row(
            str(stat['depth']),
            str(stat['transactions']),
            f"{stat['total_value_eth']:,.4f} ETH",
            f"{stat['avg_value_eth']:,.4f} ETH"
        )
    
    console.print(summary_table)
    
    # Key observations
    console.print("\n🎯 Key Observations:")
    
    # Find significant fund splits
    for depth, txs in depth_txs.items():
        unique_recipients = len(set(tx['to'] for tx in txs))
        if unique_recipients > 3:
            console.print(f"  ⚡ Significant fund splitting detected at depth {depth}")
    
    # High value transactions
    high_value_count = result.get('high_value_transactions', 0)
    if high_value_count > 0:
        console.print(f"  💰 {high_value_count} high-value transactions (>100 ETH)")
    
    # Final summary
    console.print(f"\nTotal hops: {result.get('total_transactions', 0)}")
    console.print(f"Unique addresses: {result.get('unique_addresses', 0)}")
    console.print(f"Total value moved: {result.get('total_value_eth', 0):,.4f} ETH")
    
    # If known hack
    if 'known_hack' in result:
        console.print(f"\n[yellow]Known Hack: {result['known_hack']}[/yellow]")
        if 'total_value_usd' in result:
            console.print(f"Value at time of hack: ${result['total_value_usd']:,}")


def _display_transaction_tree(depth_txs: Dict, all_txs: List):
    """Display transaction tree like V1"""
    
    # Group transactions by sender at each depth
    for depth in sorted(depth_txs.keys()):
        if depth == 0:
            continue
            
        txs = depth_txs[depth]
        
        # Group by sender
        by_sender = defaultdict(list)
        for tx in txs:
            by_sender[tx['from']].append(tx)
        
        # Display header for depth
        indent = "  " * (depth - 1)
        console.print(f"\n{indent}└─ DEPTH {depth} ({len(txs)} transactions from {len(by_sender)} addresses)")
        
        # Display transactions by sender
        for sender, sender_txs in by_sender.items():
            indent2 = "  " * depth
            console.print(f"{indent2}📤 {sender} is sending {len(sender_txs)} transactions:")
            
            for tx in sender_txs[:10]:  # Limit display
                value_str = f"{tx['value_formatted']:,.4f}"
                
                # Format based on value
                if tx['value_formatted'] > 0:
                    icon = "💸"
                else:
                    icon = ""
                    value_str = "0"
                
                # Add token/internal indicator
                extras = []
                if tx['is_internal']:
                    extras.append("📞 Internal TX")
                if tx['token'] != 'ETH':
                    extras.append(f"🪙 {tx['token']}")
                
                extra_str = "\n      ".join(extras) if extras else ""
                if extra_str:
                    extra_str = f"\n      {extra_str}"
                
                # Show full addresses
                console.print(f"{indent2}  {icon}→ {tx['to']} {value_str} {tx['token']}{extra_str}")
            
            if len(sender_txs) > 10:
                console.print(f"{indent2}  ... and {len(sender_txs) - 10} more transactions")


class V2CLI:
    """Simple CLI for V2 that works"""
    
    def __init__(self):
        self.forensics = None
    
    async def analyze(self, tx_hash: str, chain: str = 'eth', depth: int = 10):
        """Analyze a transaction"""
        
        # Initialize forensics
        self.forensics = WorkingForensicsV2(chain)
        
        # Run analysis
        result = await self.forensics.trace_hack(tx_hash, depth)
        
        if 'error' in result:
            console.print(f"[red]Error: {result['error']}[/red]")
            return result
        
        # Display results
        display_results_v2(result)
        
        return result


# Export for CLI
async def analyze_transaction(tx_hash: str, chain: str = 'eth', depth: int = 10):
    """Main entry point for V2 analysis"""
    cli = V2CLI()
    return await cli.analyze(tx_hash, chain, depth)
