#!/usr/bin/env python3
"""
Postmortem Trace - Unified CLI
This is THE working version - traces funds properly with clean output
"""

import click
import asyncio
from rich.console import Console

# Import the core tracer (V1 that works)
from core.tracer import TransactionTracer
from utils import BlockchainAPI, format_value, format_address

console = Console()

@click.group()
def cli():
    """DeFi Forensic Tool - Trace stolen funds through the blockchain"""
    pass

@cli.command()
@click.option('--tx', required=True, help='Transaction hash to trace')
@click.option('--chain', default='eth', help='Blockchain (eth, bsc, polygon, base)')
@click.option('--depth', default=10, type=int, help='Maximum trace depth')
@click.option('--output', help='Save results to JSON file')
def trace(tx, chain, depth, output):
    """
    Trace funds from a transaction
    
    Shows complete fund flow including:
    - ETH transfers
    - Token transfers  
    - Internal transactions
    - Full addresses (not truncated)
    """
    
    console.print(f"\n🔍 Starting transaction trace...")
    console.print(f"Transaction: {tx}")
    console.print(f"Chain: {chain}")
    console.print(f"Max depth: {depth}")
    
    # Initialize tracer
    tracer = TransactionTracer(chain)
    
    # Run the trace
    try:
        with console.status("[bold green]Tracing funds...") as status:
            result = tracer.trace_transaction(tx, depth=depth)
            
        if result:
            # Display results
            _display_results(result, full_addresses=True)
            
            # Save to file if requested
            if output:
                import json
                with open(output, 'w') as f:
                    json.dump(result, f, indent=2, default=str)
                console.print(f"\n[green]✓ Results saved to {output}[/green]")
        else:
            console.print(f"[red]Failed to trace transaction[/red]")
            
    except Exception as e:
        console.print(f"[red]Error: {str(e)}[/red]")

@cli.command()
@click.option('--tx', required=True, help='Transaction hash')
@click.option('--chain', default='eth', help='Blockchain')
def check(tx, chain):
    """Quick check of a transaction - shows basic info"""
    
    api = BlockchainAPI(chain)
    tx_data = api.get_transaction(tx)
    
    if tx_data:
        console.print(f"\n📋 Transaction Details:")
        console.print(f"From: {tx_data.get('from')}")
        console.print(f"To: {tx_data.get('to')}")
        
        # Parse value
        value_wei = int(tx_data.get('value', '0'), 16) if isinstance(tx_data.get('value'), str) else int(tx_data.get('value', 0))
        value_eth = value_wei / 10**18
        
        console.print(f"Value: {value_eth:.4f} ETH")
        console.print(f"Block: {int(tx_data.get('blockNumber', '0'), 16)}")
    else:
        console.print(f"[red]Transaction not found[/red]")

def _display_results(result, full_addresses=False):
    """Display trace results in clear hierarchical format"""
    
    # Initial transaction info
    console.print(f"\n💰 Fund Flow Analysis")
    console.print(f"Initial Transaction: {result.get('transaction_hash')}")
    
    # Get the traces
    traces = result.get('traces', [])
    if not traces:
        console.print("[yellow]No fund movements found[/yellow]")
        return
        
    # Group by depth
    from collections import defaultdict
    by_depth = defaultdict(list)
    
    for trace in traces:
        depth = trace.get('depth', 0)
        by_depth[depth].append(trace)
    
    # Display initial transaction
    if 0 in by_depth:
        initial = by_depth[0][0]
        from_addr = initial['from_address']
        to_addr = initial['to_address']
        
        console.print(f"\n💰 INITIAL TRANSACTION (Depth 0)")
        console.print(f"   {from_addr} → {to_addr}")
        
        # Show value
        if initial.get('value'):
            value_eth = int(initial['value']) / 10**18
            console.print(f"   Value: {value_eth:,.4f} ETH")
    
    # Display each depth
    for depth in sorted(by_depth.keys()):
        if depth == 0:
            continue
            
        traces_at_depth = by_depth[depth]
        
        # Group by sender
        by_sender = defaultdict(list)
        for trace in traces_at_depth:
            by_sender[trace['from_address']].append(trace)
        
        # Display
        indent = "  " * (depth - 1)
        console.print(f"\n{indent}└─ DEPTH {depth} ({len(traces_at_depth)} transactions from {len(by_sender)} addresses)")
        
        for sender, sender_traces in by_sender.items():
            indent2 = "  " * depth
            console.print(f"{indent2}📤 {sender} is sending {len(sender_traces)} transactions:")
            
            for trace in sender_traces[:10]:  # Limit display
                to_addr = trace['to_address']
                
                # Format value
                value_str = ""
                if trace.get('value'):
                    value = int(trace['value']) / 10**18
                    if value > 0:
                        value_str = f"{value:,.4f} ETH"
                        icon = "💸"
                    else:
                        value_str = "0 ETH"
                        icon = ""
                else:
                    icon = ""
                
                # Check transaction type
                tx_type = trace.get('transaction_type', 'normal')
                extras = []
                
                if tx_type == 'internal':
                    extras.append("📞 Internal TX")
                    
                # Token info
                if trace.get('token_symbol'):
                    token = trace['token_symbol']
                    if trace.get('token_value'):
                        decimals = int(trace.get('token_decimals', 18))
                        token_value = int(trace['token_value']) / (10**decimals)
                        value_str = f"{token_value:,.4f} {token}"
                    extras.append(f"🪙 {token}")
                
                # Bridge detection
                if trace.get('is_bridge'):
                    extras.append("🌉 BRIDGE")
                
                # Format extras
                extra_str = ""
                if extras:
                    extra_str = f"\n{indent2}      " + f"\n{indent2}      ".join(extras)
                
                # Display
                if value_str:
                    console.print(f"{indent2}  {icon}→ {to_addr} {value_str}{extra_str}")
                else:
                    console.print(f"{indent2}  → {to_addr} (0 ETH - possibly contract call){extra_str}")
            
            if len(sender_traces) > 10:
                console.print(f"{indent2}  ... and {len(sender_traces) - 10} more transactions")
    
    # Summary statistics
    console.print("\n📊 Summary:")
    
    # Total stats
    total_traces = len(traces)
    unique_addresses = len(set(t['from_address'] for t in traces) | set(t['to_address'] for t in traces))
    
    # Calculate total ETH moved
    total_eth = 0
    for trace in traces:
        if trace.get('value') and trace.get('transaction_type') != 'failed':
            total_eth += int(trace['value']) / 10**18
    
    console.print(f"Total transactions: {total_traces}")
    console.print(f"Unique addresses: {unique_addresses}")
    console.print(f"Total ETH moved: {total_eth:,.4f}")
    
    # High value transactions
    high_value = [t for t in traces if int(t.get('value', 0)) / 10**18 > 100]
    if high_value:
        console.print(f"High-value transactions (>100 ETH): {len(high_value)}")
    
    # Token transfers
    token_transfers = [t for t in traces if t.get('token_symbol')]
    if token_transfers:
        console.print(f"Token transfers: {len(token_transfers)}")

@cli.command()
def version():
    """Show version information"""
    console.print("\n🔍 Postmortem Trace")
    console.print("Version: 1.0-UNIFIED")
    console.print("Status: Production Ready")
    console.print("\nFeatures:")
    console.print("✓ Multi-depth transaction tracing")
    console.print("✓ Internal transaction detection")
    console.print("✓ Token transfer tracking")
    console.print("✓ Full address display")
    console.print("✓ Multi-chain support")

if __name__ == '__main__':
    cli()
