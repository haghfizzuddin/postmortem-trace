"""
Output formatting utilities - Modified to show FULL addresses
"""
import json
from datetime import datetime
from typing import Dict, List, Any
from tabulate import tabulate
from rich.console import Console
from rich.table import Table
from rich.tree import Tree
from rich.text import Text
from collections import defaultdict

console = Console()

def format_address(address: str, short: bool = False) -> str:  # Changed default to False
    """Format address for display - NOW SHOWS FULL ADDRESS BY DEFAULT"""
    if not address:
        return "N/A"
    if short:
        return f"{address[:6]}...{address[-4:]}"
    return address  # Return full address

def format_value(value: int, decimals: int = 18, token: str = "ETH") -> str:
    """Format token value for display"""
    if isinstance(value, str):
        value = int(value, 16) if value.startswith('0x') else int(value)
    
    formatted = value / (10 ** decimals)
    return f"{formatted:,.4f} {token}"

def format_timestamp(timestamp: int) -> str:
    """Format timestamp to readable date"""
    return datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')

def print_transaction_tree(tx_data: Dict, traces: List[Dict]):
    """Print transaction flow as a tree with proper hierarchy - WITH FULL ADDRESSES"""
    # Group traces by depth
    traces_by_depth = defaultdict(list)
    for trace in traces:
        traces_by_depth[trace.get('depth', 0)].append(trace)
    
    # Print header
    console.print(f"\n[bold cyan]🔍 Fund Flow Analysis[/bold cyan]")
    console.print(f"[dim]Transaction: {tx_data['hash']}[/dim]\n")
    
    # Print initial transaction WITH FULL ADDRESSES
    console.print(f"[bold green]💰 INITIAL TRANSACTION (Depth 0)[/bold green]")
    console.print(f"   {format_address(tx_data.get('from', 'Unknown'), short=False)} → {format_address(tx_data.get('to', 'Unknown'), short=False)}")
    console.print(f"   [yellow]Value: {format_value(tx_data.get('value', 0))}[/yellow]\n")
    
    # Define colors for each depth
    depth_colors = ["blue", "magenta", "cyan", "green", "yellow", "red"]
    
    # Track which addresses we've seen at each depth
    addresses_by_depth = defaultdict(set)
    
    # Print traces organized by depth
    for depth in sorted(traces_by_depth.keys()):
        if depth == 0:
            continue
            
        color = depth_colors[(depth - 1) % len(depth_colors)]
        traces_at_depth = traces_by_depth[depth]
        
        # Count unique source addresses at this depth
        unique_sources = set(t.get('from', '') for t in traces_at_depth)
        
        console.print(f"[bold {color}]{'  ' * (depth - 1)}└─ DEPTH {depth} ({len(traces_at_depth)} transactions from {len(unique_sources)} addresses)[/bold {color}]")
        
        # Group by source address for better visualization
        by_source = defaultdict(list)
        for trace in traces_at_depth:
            by_source[trace.get('from', 'Unknown')].append(trace)
        
        for source, source_traces in by_source.items():
            indent = "  " * depth
            
            # Show FULL source address if it's sending multiple transactions
            if len(source_traces) > 1:
                console.print(f"{indent}[{color}]📤 {format_address(source, short=False)} is sending {len(source_traces)} transactions:[/{color}]")
            
            for i, trace in enumerate(source_traces):
                to_addr = format_address(trace.get('to', 'Unknown'), short=False)  # FULL ADDRESS
                value = format_value(int(trace.get('value', 0)))
                
                # Special formatting for zero-value transactions
                if int(trace.get('value', 0)) == 0:
                    arrow = "→"
                    value_display = "[dim](0 ETH - possibly contract call)[/dim]"
                else:
                    arrow = "💸→"
                    value_display = f"[yellow]{value}[/yellow]"
                
                # Build the transaction line WITH FULL ADDRESS
                tx_line = f"{indent}  {arrow} {to_addr} {value_display}"
                
                # Add special indicators
                special_indicators = []
                if trace.get('is_mixer'):
                    special_indicators.append("[bold red]🌪️  TORNADO CASH[/bold red]")
                if trace.get('is_bridge'):
                    special_indicators.append("[bold yellow]🌉 BRIDGE[/bold yellow]")
                if trace.get('type') == 'token':
                    special_indicators.append(f"[dim]🪙 {trace.get('token', 'Token')}[/dim]")
                if trace.get('type') == 'internal':
                    special_indicators.append("[dim]📞 Internal TX[/dim]")
                
                console.print(f"{tx_line}")
                if special_indicators:
                    console.print(f"{indent}    {' | '.join(special_indicators)}")
        
        console.print()  # Empty line between depths
    
    # Print summary statistics
    console.print("[bold]📊 Summary Statistics:[/bold]")
    
    # Calculate statistics by depth
    depth_stats = Table(show_header=True, header_style="bold")
    depth_stats.add_column("Depth", style="cyan")
    depth_stats.add_column("Transactions", style="yellow")
    depth_stats.add_column("Total Value", style="green")
    depth_stats.add_column("Avg Value", style="magenta")
    
    for depth in sorted(traces_by_depth.keys()):
        if depth == 0:
            continue
        traces_at_depth = traces_by_depth[depth]
        total_value = sum(int(t.get('value', 0)) for t in traces_at_depth)
        avg_value = total_value / len(traces_at_depth) if traces_at_depth else 0
        
        depth_stats.add_row(
            str(depth),
            str(len(traces_at_depth)),
            format_value(total_value),
            format_value(avg_value)
        )
    
    console.print(depth_stats)
    
    # Identify interesting patterns
    console.print("\n[bold]🎯 Key Observations:[/bold]")
    
    # Check for splitting pattern
    for depth in sorted(traces_by_depth.keys()):
        if depth > 0 and len(traces_by_depth[depth]) > len(traces_by_depth.get(depth - 1, [])) * 2:
            console.print(f"  [yellow]⚡ Significant fund splitting detected at depth {depth}[/yellow]")
    
    # Check for mixer usage
    mixer_txs = [t for t in traces if t.get('is_mixer')]
    if mixer_txs:
        console.print(f"  [red]🌪️  {len(mixer_txs)} transactions involving mixers detected[/red]")
    
    # Check for very high value transactions
    high_value_txs = [t for t in traces if int(t.get('value', 0)) > 100 * 10**18]  # > 100 ETH
    if high_value_txs:
        console.print(f"  [green]💰 {len(high_value_txs)} high-value transactions (>100 ETH)[/green]")

def create_fund_flow_table(transactions: List[Dict]) -> str:
    """Create a formatted table of fund flows"""
    headers = ["#", "From", "To", "Value", "Type", "Block"]
    rows = []
    
    for i, tx in enumerate(transactions):
        rows.append([
            i + 1,
            format_address(tx.get('from', ''), short=False),  # FULL ADDRESS
            format_address(tx.get('to', ''), short=False),    # FULL ADDRESS
            format_value(tx.get('value', 0)),
            tx.get('type', 'Transfer'),
            tx.get('blockNumber', 'N/A')
        ])
    
    return tabulate(rows, headers=headers, tablefmt="grid")

def export_to_json(data: Any, filename: str):
    """Export data to JSON file"""
    with open(filename, 'w') as f:
        json.dump(data, f, indent=2, default=str)
    console.print(f"[green]✓[/green] Exported to {filename}")

def export_to_csv(transactions: List[Dict], filename: str):
    """Export transactions to CSV"""
    import csv
    
    if not transactions:
        return
    
    headers = ['timestamp', 'block', 'hash', 'from', 'to', 'value', 'type', 'chain']
    
    with open(filename, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        
        for tx in transactions:
            writer.writerow({
                'timestamp': tx.get('timeStamp', ''),
                'block': tx.get('blockNumber', ''),
                'hash': tx.get('hash', ''),
                'from': tx.get('from', ''),
                'to': tx.get('to', ''),
                'value': format_value(tx.get('value', 0)),
                'type': tx.get('type', 'transfer'),
                'chain': tx.get('chain', 'eth')
            })
    
    console.print(f"[green]✓[/green] Exported to {filename}")

def print_summary(analysis_result: Dict):
    """Print analysis summary"""
    table = Table(title="Analysis Summary")
    
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="yellow")
    
    table.add_row("Total Transactions", str(analysis_result.get('total_transactions', 0)))
    table.add_row("Unique Addresses", str(analysis_result.get('unique_addresses', 0)))
    table.add_row("Total Value Moved", format_value(analysis_result.get('total_value', 0)))
    table.add_row("Mixer Interactions", str(analysis_result.get('mixer_count', 0)))
    table.add_row("Bridge Transfers", str(analysis_result.get('bridge_count', 0)))
    table.add_row("Chains Involved", ", ".join(analysis_result.get('chains', ['eth'])))
    
    console.print(table)
