#!/usr/bin/env python3
"""
DeFi Hack Forensics Toolkit CLI
Main command-line interface for analyzing DeFi hacks
"""
import click
import json
import os
from typing import List
from rich.console import Console
from core import TransactionTracer, MixerDetector, BridgeDetector, ReportGenerator
from utils import print_transaction_tree, print_summary, export_to_json, export_to_csv
from config import DEFAULT_TRACE_DEPTH, DEFAULT_OUTPUT_DIR

console = Console()

@click.group()
def cli():
    """DeFi Hack Forensics Toolkit - Analyze and trace stolen funds"""
    pass

@cli.command()
@click.option('--tx', required=True, help='Transaction hash to trace')
@click.option('--chain', default='eth', help='Chain to analyze (eth, bsc, polygon)')
@click.option('--depth', default=DEFAULT_TRACE_DEPTH, help='Maximum trace depth')
@click.option('--output', help='Output file for results (JSON)')
def trace(tx: str, chain: str, depth: int, output: str):
    """Trace funds from a transaction"""
    console.print(f"\n[bold cyan]Starting transaction trace...[/bold cyan]")
    
    tracer = TransactionTracer(chain)
    result = tracer.trace_transaction(tx, depth)
    
    if 'error' in result:
        console.print(f"[red]Error: {result['error']}[/red]")
        return
    
    # Display results
    if result['traces']:
        tx_data = {
            'hash': tx, 
            'from': result['traces'][0]['from'], 
            'to': result['traces'][0]['to'], 
            'value': result['traces'][0].get('value', 0)
        }
    else:
        # Use data from initial transaction if no traces
        tx_data = {'hash': tx, 'from': 'Unknown', 'to': 'Unknown', 'value': 0}
    
    print_transaction_tree(tx_data, result['traces'])
    
    # Show summary
    summary = tracer.get_fund_flow_summary(result)
    console.print(f"\n[green]Total hops:[/green] {summary['total_hops']}")
    console.print(f"[green]Unique addresses:[/green] {summary['unique_addresses']}")
    console.print(f"[green]Total value moved:[/green] {summary['total_value_formatted']}")
    
    # Save output if requested
    if output:
        export_to_json(result, output)

@cli.command()
@click.option('--address', required=True, help='Address to check for mixer interactions')
@click.option('--chain', default='eth', help='Chain to analyze')
@click.option('--output', help='Output file for results')
def check_mixer(address: str, chain: str, output: str):
    """Check if an address has interacted with mixers"""
    console.print(f"\n[bold cyan]Checking mixer interactions...[/bold cyan]")
    
    detector = MixerDetector(chain)
    result = detector.check_address_mixer_interaction(address)
    
    # Display results
    if result['has_mixer_interaction']:
        console.print(f"\n[red]⚠️  MIXER INTERACTIONS DETECTED![/red]")
        console.print(f"Risk Score: [yellow]{result['risk_score']:.1f}/100[/yellow]")
        console.print(f"Summary: {result['summary']}")
        
        if result['mixer_transactions']:
            console.print(f"\n[bold]Mixer Transactions:[/bold]")
            for tx in result['mixer_transactions'][:5]:
                console.print(f"  - {tx['type']}: {tx['hash']}")
    else:
        console.print(f"\n[green]✓ No mixer interactions found[/green]")
    
    # Save output if requested
    if output:
        export_to_json(result, output)

@cli.command()
@click.option('--name', required=True, help='Name of the hack incident')
@click.option('--tx', required=True, help='Initial transaction hash')
@click.option('--chain', default='eth', help='Chain where hack occurred')
@click.option('--depth', default=DEFAULT_TRACE_DEPTH, help='Trace depth')
@click.option('--output', help='Output directory for analysis')
def analyze(name: str, tx: str, chain: str, depth: int, output: str):
    """Perform complete hack analysis"""
    console.print(f"\n[bold cyan]Analyzing {name}...[/bold cyan]")
    
    # Create output directory
    output_dir = output or os.path.join(DEFAULT_OUTPUT_DIR, name.replace(' ', '_').lower())
    os.makedirs(output_dir, exist_ok=True)
    
    # Initialize components
    tracer = TransactionTracer(chain)
    mixer_detector = MixerDetector(chain)
    bridge_detector = BridgeDetector()
    report_gen = ReportGenerator()
    
    # Step 1: Trace transactions
    console.print("\n[yellow]Step 1/4:[/yellow] Tracing transactions...")
    trace_result = tracer.trace_transaction(tx, depth)
    
    if 'error' in trace_result:
        console.print(f"[red]Error: {trace_result['error']}[/red]")
        return
    
    # Step 2: Check for mixers
    console.print("[yellow]Step 2/4:[/yellow] Detecting mixer usage...")
    addresses = trace_result['addresses_involved']
    mixer_results = []
    
    for addr in addresses[:10]:  # Check first 10 addresses
        mixer_check = mixer_detector.check_address_mixer_interaction(addr)
        if mixer_check['has_mixer_interaction']:
            mixer_results.append(mixer_check)
    
    # Step 3: Check for bridges
    console.print("[yellow]Step 3/4:[/yellow] Detecting cross-chain activity...")
    bridge_result = bridge_detector.detect_bridge_transaction(tx, chain)
    
    # Step 4: Generate report
    console.print("[yellow]Step 4/4:[/yellow] Generating report...")
    
    # Compile analysis data
    analysis_data = {
        'name': name,
        'initial_tx': tx,
        'chain': chain,
        'trace_result': trace_result,
        'mixer_analysis': mixer_results[0] if mixer_results else {'has_mixer_interaction': False},
        'bridge_analysis': bridge_result,
        'chains_analyzed': [chain]
    }
    
    # Generate and save report
    report_path = os.path.join(output_dir, 'report.md')
    report_gen.generate_report(analysis_data, report_path)
    
    # Save raw data
    export_to_json(analysis_data, os.path.join(output_dir, 'analysis_data.json'))
    
    # Print summary
    console.print(report_gen.generate_quick_summary(analysis_data))
    console.print(f"\n[green]✓ Analysis complete![/green] Results saved to: {output_dir}")

@cli.command()
@click.option('--tx', required=True, help='Transaction hash')
@click.option('--chain', default='eth', help='Chain to analyze')
@click.option('--format', 'output_format', default='markdown', 
              type=click.Choice(['markdown', 'html', 'json']), help='Report format')
@click.option('--output', help='Output file path')
def report(tx: str, chain: str, output_format: str, output: str):
    """Generate a report for a transaction"""
    console.print(f"\n[bold cyan]Generating report...[/bold cyan]")
    
    # Quick analysis
    tracer = TransactionTracer(chain)
    trace_result = tracer.trace_transaction(tx, 5)  # Limited depth for quick report
    
    if 'error' in trace_result:
        console.print(f"[red]Error: {trace_result['error']}[/red]")
        return
    
    # Generate report
    report_gen = ReportGenerator()
    analysis_data = {
        'initial_tx': tx,
        'chain': chain,
        'trace_result': trace_result,
        'mixer_analysis': {'has_mixer_interaction': False},
        'bridge_analysis': {'bridge_detected': False}
    }
    
    # Output path
    if not output:
        output = f"report_{tx[:8]}.{output_format}"
    
    if output_format == 'markdown':
        report_gen.generate_report(analysis_data, output)
    elif output_format == 'json':
        export_to_json(analysis_data, output)
    else:
        console.print("[yellow]HTML format not yet implemented, using markdown[/yellow]")
        report_gen.generate_report(analysis_data, output.replace('.html', '.md'))
    
    console.print(f"[green]✓ Report saved to:[/green] {output}")

@cli.command()
@click.option('--file', required=True, help='File containing transaction hashes (one per line)')
@click.option('--chain', default='eth', help='Chain to analyze')
@click.option('--output', default='batch_results.json', help='Output file for results')
def batch(file: str, chain: str, output: str):
    """Analyze multiple transactions in batch"""
    console.print(f"\n[bold cyan]Starting batch analysis...[/bold cyan]")
    
    # Read transaction hashes
    try:
        with open(file, 'r') as f:
            tx_hashes = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        console.print(f"[red]Error: File {file} not found[/red]")
        return
    
    console.print(f"Found [yellow]{len(tx_hashes)}[/yellow] transactions to analyze")
    
    # Initialize tracers
    tracer = TransactionTracer(chain)
    mixer_detector = MixerDetector(chain)
    
    results = []
    
    # Process each transaction
    with console.status("[bold green]Processing transactions...") as status:
        for i, tx_hash in enumerate(tx_hashes):
            status.update(f"Processing {i+1}/{len(tx_hashes)}: {tx_hash[:8]}...")
            
            # Trace transaction
            trace_result = tracer.trace_transaction(tx_hash, 3)  # Limited depth for batch
            
            if 'error' not in trace_result:
                # Check for mixers in key addresses
                mixer_found = False
                for addr in trace_result['addresses_involved'][:5]:
                    mixer_check = mixer_detector.check_address_mixer_interaction(addr)
                    if mixer_check['has_mixer_interaction']:
                        mixer_found = True
                        break
                
                result = {
                    'tx_hash': tx_hash,
                    'chain': chain,
                    'total_hops': len(trace_result['traces']),
                    'unique_addresses': len(trace_result['addresses_involved']),
                    'mixer_detected': mixer_found,
                    'status': 'analyzed'
                }
            else:
                result = {
                    'tx_hash': tx_hash,
                    'chain': chain,
                    'status': 'error',
                    'error': trace_result['error']
                }
            
            results.append(result)
    
    # Save results
    export_to_json({'batch_results': results, 'total': len(results)}, output)
    
    # Summary
    successful = sum(1 for r in results if r['status'] == 'analyzed')
    mixer_count = sum(1 for r in results if r.get('mixer_detected', False))
    
    console.print(f"\n[green]✓ Batch analysis complete![/green]")
    console.print(f"Successfully analyzed: [yellow]{successful}/{len(results)}[/yellow]")
    console.print(f"Mixer interactions found: [yellow]{mixer_count}[/yellow]")

@cli.command()
@click.option('--tx', required=True, help='Bridge transaction hash')
@click.option('--chain', default='eth', help='Source chain')
def track_bridge(tx: str, chain: str):
    """Track cross-chain bridge transfers"""
    console.print(f"\n[bold cyan]Tracking bridge transfer...[/bold cyan]")
    
    detector = BridgeDetector()
    result = detector.track_cross_chain_transfer(tx, chain)
    
    if result['bridge_detected']:
        console.print(f"\n[green]✓ Bridge transfer detected![/green]")
        console.print(f"Bridge: [yellow]{result.get('bridge_name', 'Unknown')}[/yellow]")
        console.print(f"Source chain: [yellow]{result['source_chain']}[/yellow]")
        
        if result['destination_chains_checked']:
            console.print(f"Checked chains: {', '.join(result['destination_chains_checked'])}")
        
        console.print(f"\n{result['tracking_summary']}")
    else:
        console.print(f"\n[yellow]Not a bridge transaction[/yellow]")

if __name__ == '__main__':
    cli()
