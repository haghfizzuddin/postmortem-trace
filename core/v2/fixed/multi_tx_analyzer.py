"""
Multi-Transaction Analyzer for Complex DeFi Exploits
Handles cases like Arcadia where multiple transactions are involved
"""

import asyncio
from typing import Dict, List, Set
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from ..professional_forensics_fixed import ProfessionalDeFiForensics

console = Console()

class MultiTransactionAnalyzer:
    """Analyzes multiple related exploit transactions"""
    
    def __init__(self, chain: str = 'eth'):
        self.chain = chain
        self.forensics = ProfessionalDeFiForensics(chain)
        
    async def analyze_exploit_set(self, transactions: List[Dict[str, any]], max_depth: int = 3) -> Dict:
        """
        Analyze a set of related exploit transactions
        
        Args:
            transactions: List of dicts with 'hash', 'description', 'expected_value'
            max_depth: Maximum trace depth per transaction
        """
        console.print(Panel.fit(
            f"[bold cyan]Multi-Transaction Exploit Analysis[/bold cyan]\n"
            f"Transactions: {len(transactions)}\n"
            f"Chain: {self.chain.upper()}",
            title="🔍 Analysis Configuration"
        ))
        
        # Overall results
        combined_result = {
            'analysis_id': f"MULTI-HACK-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
            'chain': self.chain,
            'total_transactions': len(transactions),
            'transactions_analyzed': [],
            'total_value_usd': 0,
            'total_value_by_token': {},
            'all_addresses_involved': set(),
            'execution_time_seconds': 0
        }
        
        start_time = datetime.now()
        
        # Analyze each transaction
        for i, tx_info in enumerate(transactions):
            console.print(f"\n[cyan]Analyzing Transaction {i+1}/{len(transactions)}:[/cyan]")
            console.print(f"  Hash: {tx_info['hash']}")
            console.print(f"  Description: {tx_info.get('description', 'N/A')}")
            if 'expected_value' in tx_info:
                console.print(f"  Expected Value: ${tx_info['expected_value']:,.0f}")
            
            # Analyze individual transaction
            tx_result = await self.forensics.trace_hack_value(tx_info['hash'], max_depth)
            
            if 'error' not in tx_result:
                # Add to combined results
                tx_summary = {
                    'hash': tx_info['hash'],
                    'description': tx_info.get('description', ''),
                    'expected_value': tx_info.get('expected_value'),
                    'actual_value': tx_result.get('total_value_usd', 0),
                    'token_summary': tx_result.get('token_summary', {}),
                    'addresses_involved': tx_result.get('addresses_involved', [])
                }
                
                combined_result['transactions_analyzed'].append(tx_summary)
                combined_result['total_value_usd'] += tx_result.get('total_value_usd', 0)
                
                # Combine token summaries
                for token, data in tx_result.get('token_summary', {}).items():
                    if token not in combined_result['total_value_by_token']:
                        combined_result['total_value_by_token'][token] = {
                            'amount': 0,
                            'transfers': 0
                        }
                    combined_result['total_value_by_token'][token]['amount'] += data['amount']
                    combined_result['total_value_by_token'][token]['transfers'] += data['transfers']
                
                # Add addresses
                if isinstance(tx_result.get('addresses_involved'), list):
                    combined_result['all_addresses_involved'].update(tx_result['addresses_involved'])
            else:
                console.print(f"  [red]Error: {tx_result['error']}[/red]")
                combined_result['transactions_analyzed'].append({
                    'hash': tx_info['hash'],
                    'error': tx_result['error']
                })
        
        combined_result['execution_time_seconds'] = (datetime.now() - start_time).total_seconds()
        combined_result['all_addresses_involved'] = list(combined_result['all_addresses_involved'])
        
        # Display summary
        self._display_summary(combined_result)
        
        return combined_result
    
    def _display_summary(self, result: Dict):
        """Display combined analysis summary"""
        console.print("\n")
        console.print(Panel.fit(
            "[bold cyan]🔬 Multi-Transaction Analysis Summary[/bold cyan]",
            box=box.DOUBLE
        ))
        
        # Transaction summary table
        tx_table = Table(title="📊 Transaction Breakdown", box=box.ROUNDED)
        tx_table.add_column("Transaction", style="cyan")
        tx_table.add_column("Description", style="white")
        tx_table.add_column("Expected", style="yellow")
        tx_table.add_column("Actual", style="green")
        tx_table.add_column("Status", style="white")
        
        total_expected = 0
        for tx in result['transactions_analyzed']:
            if 'error' not in tx:
                expected = tx.get('expected_value', 0)
                actual = tx.get('actual_value', 0)
                total_expected += expected
                
                # Determine status
                if expected > 0:
                    diff_pct = abs(actual - expected) / expected * 100
                    if diff_pct < 10:
                        status = "[green]✓ MATCH[/green]"
                    elif diff_pct < 30:
                        status = "[yellow]⚠ CLOSE[/yellow]"
                    else:
                        status = "[red]✗ MISMATCH[/red]"
                else:
                    status = "[dim]NO BASELINE[/dim]"
                
                tx_table.add_row(
                    tx['hash'][:10] + "...",
                    tx.get('description', 'N/A')[:30],
                    f"${expected:,.0f}" if expected > 0 else "N/A",
                    f"${actual:,.0f}",
                    status
                )
            else:
                tx_table.add_row(
                    tx['hash'][:10] + "...",
                    "N/A",
                    "N/A",
                    "ERROR",
                    "[red]✗ FAILED[/red]"
                )
        
        console.print(tx_table)
        
        # Token summary
        if result['total_value_by_token']:
            console.print("\n")
            token_table = Table(title="💰 Total Tokens Stolen", box=box.ROUNDED)
            token_table.add_column("Token", style="cyan")
            token_table.add_column("Amount", style="green")
            token_table.add_column("Transfers", style="yellow")
            
            for token, data in result['total_value_by_token'].items():
                token_table.add_row(
                    token,
                    f"{data['amount']:,.2f}",
                    str(data['transfers'])
                )
            
            console.print(token_table)
        
        # Final summary
        console.print("\n")
        console.print(Panel(
            f"[bold]TOTAL VALUE TRACKED: ${result['total_value_usd']:,.2f}[/bold]\n"
            f"Expected Total: ${total_expected:,.2f}\n"
            f"Unique Addresses: {len(result['all_addresses_involved'])}\n"
            f"Analysis Time: {result['execution_time_seconds']:.1f}s",
            title="Final Summary",
            box=box.DOUBLE
        ))


# Convenience function for Arcadia exploit
async def analyze_arcadia_exploit(chain: str = 'base'):
    """Analyze the complete Arcadia exploit"""
    analyzer = MultiTransactionAnalyzer(chain)
    
    # Define all Arcadia transactions
    arcadia_txs = [
        {
            'hash': '0x06ce76eae6c12073df4aaf0b4231f951e4153a67f3abc1c1a547eb57d1218150',
            'description': 'First Wave',
            'expected_value': 2_500_000
        },
        {
            'hash': '0x0b9bed09d241cef8078e6708909f98574c33ee06abcc2f80bc41731cd462d60b',
            'description': 'First Wave (cont.)',
            'expected_value': 0  # Part of first wave
        },
        {
            'hash': '0xafa3726ae4ed37089750c2e318173c8c26142561cadb9c3ca683e012389cfed0',
            'description': 'Second Wave',
            'expected_value': 1_000_000
        }
    ]
    
    return await analyzer.analyze_exploit_set(arcadia_txs, max_depth=3)
