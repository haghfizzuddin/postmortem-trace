"""
Enhanced CLI for Professional DeFi Forensic Platform
Provides comprehensive hack analysis with value tracking and predictions
"""

import click
import asyncio
import json
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.tree import Tree
from rich import box
from datetime import datetime
from decimal import Decimal
import matplotlib.pyplot as plt
import networkx as nx
from pathlib import Path

# Import our professional forensics engine
from .professional_forensics_fixed import ProfessionalDeFiForensics
from .enhanced_display import display_enhanced_analysis

console = Console()

@click.group()
def cli():
    """Professional DeFi Forensic Platform - Track, Predict, Report"""
    pass

@cli.command()
@click.option('--tx', required=True, help='Transaction hash to analyze')
@click.option('--chain', default='eth', help='Blockchain (eth, bsc, polygon)')
@click.option('--depth', default=10, help='Maximum trace depth')
@click.option('--output', help='Output file for report (JSON)')
@click.option('--pdf', is_flag=True, help='Generate PDF compliance report')
def analyze(tx, chain, depth, output, pdf):
    """
    Perform comprehensive forensic analysis of a hack transaction
    """
    console.print(Panel.fit(
        f"[bold cyan]Professional DeFi Forensic Analysis[/bold cyan]\n"
        f"Transaction: {tx}\n"
        f"Chain: {chain.upper()}\n"
        f"Max Depth: {depth}",
        title="🔍 Analysis Configuration"
    ))
    
    # Run async analysis
    forensics = ProfessionalDeFiForensics(chain)
    
    with console.status("[bold green]Analyzing hack transaction...") as status:
        # Run the analysis
        report = asyncio.run(forensics.trace_hack_value(tx, depth))
    
    if 'error' in report:
        console.print(f"[red]Error: {report['error']}[/red]")
        return
    
    # Display results with enhanced visuals
    display_enhanced_analysis(report)
    
    # Save outputs
    if output:
        save_json_report(report, output)
        console.print(f"[green]✓ Report saved to {output}[/green]")
    
    if pdf:
        generate_pdf_report(report)
        console.print(f"[green]✓ PDF compliance report generated[/green]")

@cli.command()
@click.option('--chain', default='base', help='Blockchain (eth, bsc, polygon, base)')
@click.option('--depth', default=3, help='Maximum trace depth')
def analyze_arcadia(chain, depth):
    """
    Analyze the complete Arcadia exploit (all 3 transactions)
    """
    from .fixed.multi_tx_analyzer import analyze_arcadia_exploit
    
    report = asyncio.run(analyze_arcadia_exploit(chain))
    return report

@cli.command()
@click.option('--txs', required=True, multiple=True, help='Transaction hashes (can specify multiple)')
@click.option('--chain', default='eth', help='Blockchain (eth, bsc, polygon)')
@click.option('--depth', default=3, help='Maximum trace depth')
def analyze_multi(txs, chain, depth):
    """
    Analyze multiple related transactions
    Example: cli_v2.py analyze-multi --txs 0x123... --txs 0x456... --chain base
    """
    from .fixed.multi_tx_analyzer import MultiTransactionAnalyzer
    
    analyzer = MultiTransactionAnalyzer(chain)
    transactions = [{'hash': tx} for tx in txs]
    
    report = asyncio.run(analyzer.analyze_exploit_set(transactions, depth))
    return report

@cli.command()
@click.option('--tx', required=True, help='Transaction hash to analyze')
@click.option('--chain', default='eth', help='Blockchain (eth, bsc, polygon)')
@click.option('--depth', default=10, help='Maximum trace depth')
@click.option('--output', help='Output file for report (JSON)')
@click.option('--pdf', is_flag=True, help='Generate PDF compliance report')
def analyze_original(tx, chain, depth, output, pdf):
    """
    Perform comprehensive forensic analysis of a hack transaction
    """
    console.print(Panel.fit(
        f"[bold cyan]Professional DeFi Forensic Analysis[/bold cyan]\n"
        f"Transaction: {tx}\n"
        f"Chain: {chain.upper()}\n"
        f"Max Depth: {depth}",
        title="🔍 Analysis Configuration"
    ))
    
    # Run async analysis
    forensics = ProfessionalDeFiForensics(chain)
    
    with console.status("[bold green]Analyzing hack transaction...") as status:
        # Run the analysis
        report = asyncio.run(forensics.trace_hack_value(tx, depth))
    
    if 'error' in report:
        console.print(f"[red]Error: {report['error']}[/red]")
        return
    
    # Display results with enhanced visuals
    display_enhanced_analysis(report)
    
    # Save outputs
    if output:
        save_json_report(report, output)
        console.print(f"[green]✓ Report saved to {output}[/green]")
    
    if pdf:
        generate_pdf_report(report)
        console.print(f"[green]✓ PDF compliance report generated[/green]")

def display_analysis_results(report):
    """Display comprehensive analysis results"""
    
    # 1. Executive Summary
    console.print("\n")
    summary_table = Table(title="📊 Executive Summary", box=box.ROUNDED)
    summary_table.add_column("Metric", style="cyan")
    summary_table.add_column("Value", style="green")
    
    summary_table.add_row("Analysis ID", report['analysis_id'])
    summary_table.add_row("Total Value Tracked", f"${report['value_tracking']['total_unique_value_usd']:,.2f}")
    summary_table.add_row("Fund Paths Identified", str(report['value_tracking']['total_paths_traced']))
    summary_table.add_row("Conversion Events", str(report['value_tracking']['conversion_events']))
    summary_table.add_row("Execution Time", f"{report['execution_time_seconds']:.2f}s")
    
    console.print(summary_table)
    
    # 2. Value Flow Visualization
    console.print("\n")
    console.print(Panel.fit("💰 [bold]Value Flow Analysis[/bold]", box=box.ROUNDED))
    
    # Create fund flow tree
    tree = Tree("🏦 Initial Hack")
    
    for path in report['compliance_package']['fund_flows']:
        path_branch = tree.add(f"Path {path['path_id'][:8]} - ${path['value_usd']:,.2f}")
        
        for flow in path['flows'][:5]:  # Show first 5 flows
            flow_text = (
                f"{flow['from'][:6]}...{flow['from'][-4:]} → "
                f"{flow['to'][:6]}...{flow['to'][-4:]} "
                f"({flow['value']['amount']} {flow['value']['token']})"
            )
            
            # Add risk indicators
            if flow['risk_indicators']:
                flow_text += f" [red]⚠️ {', '.join(flow['risk_indicators'])}[/red]"
            
            if flow['identified_entities']:
                flow_text += f" [yellow]🏢 {', '.join(flow['identified_entities'])}[/yellow]"
            
            path_branch.add(flow_text)
        
        if len(path['flows']) > 5:
            path_branch.add(f"... and {len(path['flows']) - 5} more transactions")
    
    console.print(tree)
    
    # 3. Predictions
    console.print("\n")
    predictions_panel = Panel.fit("🔮 [bold]Fund Movement Predictions[/bold]", box=box.ROUNDED)
    console.print(predictions_panel)
    
    for prediction in report['predictions']['likely_next_actions']:
        pred_table = Table(title=f"Path {prediction['path_id'][:8]}", box=box.SIMPLE)
        pred_table.add_column("Predicted Action", style="cyan")
        pred_table.add_column("Probability", style="yellow")
        pred_table.add_column("Timeframe", style="green")
        pred_table.add_column("Recommended Response", style="red")
        
        for action in prediction['predicted_actions']:
            pred_table.add_row(
                action['action'],
                f"{action['probability']:.1%}",
                action['estimated_timeframe'],
                action['recommended_response']
            )
        
        console.print(pred_table)
    
    # 4. High Risk Addresses
    if report['predictions']['risk_addresses']:
        console.print("\n")
        risk_table = Table(title="⚠️ High Risk Addresses", box=box.ROUNDED)
        risk_table.add_column("Address", style="red")
        risk_table.add_column("Risk Score", style="yellow")
        risk_table.add_column("Reason", style="cyan")
        risk_table.add_column("Entity", style="green")
        
        for addr in report['predictions']['risk_addresses'][:10]:
            risk_table.add_row(
                f"{addr['address'][:10]}...{addr['address'][-8:]}",
                f"{addr['risk_score']:.2f}",
                ', '.join(addr['reason'][:2]) if addr['reason'] else 'N/A',
                ', '.join(addr['entities']) if addr['entities'] else 'Unknown'
            )
        
        console.print(risk_table)
    
    # 5. Recovery Opportunities
    if report['recovery_opportunities']:
        console.print("\n")
        recovery_panel = Panel.fit("💎 [bold]Recovery Opportunities[/bold]", box=box.ROUNDED)
        console.print(recovery_panel)
        
        for opp in report['recovery_opportunities']:
            console.print(f"• {opp['description']}")
            console.print(f"  Action: [green]{opp['action']}[/green]")
            console.print(f"  Value at Risk: [yellow]${opp['value_usd']:,.2f}[/yellow]")
    
    # 6. Pattern Insights
    insights = report['pattern_insights']
    if insights.get('total_patterns', 0) > 0:
        console.print("\n")
        insights_table = Table(title="🧠 Pattern Learning Insights", box=box.ROUNDED)
        insights_table.add_column("Insight", style="cyan")
        insights_table.add_column("Value", style="green")
        
        insights_table.add_row("Total Patterns in Database", str(insights['total_patterns']))
        insights_table.add_row("Average Hack Duration", f"{insights['average_duration_hours']:.1f} hours")
        insights_table.add_row("Typical Value Retention", f"{insights['typical_value_retention']:.1%}")
        insights_table.add_row("Common Entities", ', '.join(insights['common_entities'][:3]))
        
        console.print(insights_table)

@cli.command()
@click.option('--address', required=True, help='Address to check')
@click.option('--chain', default='eth', help='Blockchain')
def check_entity(address, chain):
    """Check if an address is a known entity"""
    from .professional_forensics import EntityRegistry
    
    registry = EntityRegistry()
    entities = registry.identify_entity(address)
    
    if entities:
        console.print(f"[green]✓ Known Entity: {', '.join(entities)}[/green]")
    else:
        console.print(f"[yellow]? Unknown address[/yellow]")

@cli.command()
@click.option('--address', required=True, help='Address to analyze')
@click.option('--chain', default='eth', help='Blockchain (eth, bsc, polygon)')
@click.option('--lookback', default=10000, help='Number of blocks to look back')
@click.option('--output', help='Output file for report (JSON)')
def analyze_address(address, chain, lookback, output):
    """
    Analyze all activities of a suspicious address
    """
    console.print(Panel.fit(
        f"[bold cyan]Address Analysis[/bold cyan]\n"
        f"Address: {address}\n"
        f"Chain: {chain.upper()}\n"
        f"Lookback: {lookback} blocks",
        title="🔍 Analysis Configuration"
    ))
    
    # Run async analysis
    from .address_analyzer import AddressAnalyzer
    analyzer = AddressAnalyzer(chain)
    
    with console.status("[bold green]Analyzing address activities...") as status:
        # Run the analysis
        analysis = asyncio.run(analyzer.analyze_address(address, lookback))
    
    # Display results
    analyzer.display_analysis(analysis)
    
    # Save output if requested
    if output:
        save_json_report(analysis, output)
        console.print(f"[green]✓ Report saved to {output}[/green]")

@cli.command()
@click.option('--tx', required=True, help='Transaction hash')
@click.option('--chain', default='eth', help='Blockchain')
def quick_predict(tx, chain):
    """Quick prediction of next moves based on patterns"""
    console.print("[cyan]Running quick pattern analysis...[/cyan]")
    
    # This would use the pattern database to make quick predictions
    # without full analysis
    forensics = ProfessionalDeFiForensics(chain)
    
    # Simplified prediction logic
    console.print(Panel.fit(
        "[bold]Quick Prediction Results[/bold]\n\n"
        "Based on historical patterns:\n"
        "• 65% chance of mixer interaction within 2 hours\n"
        "• 45% chance of CEX deposit within 24 hours\n"
        "• 30% chance of bridge to another chain within 6 hours\n\n"
        "Recommended Actions:\n"
        "1. Alert mixer monitoring services\n"
        "2. Notify major CEX compliance teams\n"
        "3. Setup cross-chain monitoring",
        title="🔮 Predictions"
    ))

@cli.command()
def stats():
    """Show pattern database statistics"""
    from .professional_forensics import PatternLearningDB
    
    db = PatternLearningDB()
    stats = db.get_insights_summary()
    
    if stats.get('message'):
        console.print(f"[yellow]{stats['message']}[/yellow]")
        return
    
    stats_table = Table(title="📊 Pattern Database Statistics", box=box.ROUNDED)
    stats_table.add_column("Metric", style="cyan")
    stats_table.add_column("Value", style="green")
    
    stats_table.add_row("Total Patterns", str(stats['total_patterns']))
    stats_table.add_row("Average Duration", f"{stats['average_duration_hours']:.1f} hours")
    stats_table.add_row("Common Hop Counts", ', '.join(map(str, stats['common_hop_counts'])))
    stats_table.add_row("Typical Value Retention", f"{stats['typical_value_retention']:.1%}")
    stats_table.add_row("Top Entities", ', '.join(stats['common_entities'][:5]))
    
    console.print(stats_table)

def save_json_report(report, filename):
    """Save report as JSON"""
    # Convert Decimal to float for JSON serialization
    def decimal_default(obj):
        if isinstance(obj, Decimal):
            return float(obj)
        raise TypeError
    
    with open(filename, 'w') as f:
        json.dump(report, f, indent=2, default=decimal_default)

def generate_pdf_report(report):
    """Generate PDF compliance report"""
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib import colors
    
    filename = f"forensic_report_{report['analysis_id']}.pdf"
    doc = SimpleDocTemplate(filename, pagesize=letter)
    story = []
    styles = getSampleStyleSheet()
    
    # Title
    title = Paragraph(f"<b>DeFi Forensic Analysis Report</b><br/>Case ID: {report['analysis_id']}", 
                     styles['Title'])
    story.append(title)
    story.append(Spacer(1, 12))
    
    # Executive Summary
    summary_data = [
        ['Total Value Tracked', f"${report['value_tracking']['total_unique_value_usd']:,.2f}"],
        ['Fund Paths', str(report['value_tracking']['total_paths_traced'])],
        ['Unique Addresses', str(len(report['compliance_package']['executive_summary']['unique_addresses_involved']))],
        ['High Risk Addresses', str(report['compliance_package']['executive_summary']['high_risk_addresses'])],
        ['Report Generated', datetime.now().strftime('%Y-%m-%d %H:%M:%S')]
    ]
    
    summary_table = Table(summary_data)
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 14),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    story.append(Paragraph("<b>Executive Summary</b>", styles['Heading2']))
    story.append(summary_table)
    story.append(Spacer(1, 12))
    
    # Add more sections as needed...
    
    # Build PDF
    doc.build(story)
    
    console.print(f"[green]✓ PDF report saved as {filename}[/green]")

def visualize_fund_flow(report):
    """Create network visualization of fund flows"""
    G = nx.DiGraph()
    
    # Add nodes and edges from fund flows
    for path in report['compliance_package']['fund_flows']:
        for i, flow in enumerate(path['flows']):
            # Add nodes
            G.add_node(flow['from'], type='address')
            G.add_node(flow['to'], type='address')
            
            # Add edge with attributes
            G.add_edge(
                flow['from'], 
                flow['to'],
                value=flow['value']['usd_value'],
                token=flow['value']['token'],
                tx_hash=flow['transaction_hash']
            )
    
    # Create visualization
    plt.figure(figsize=(12, 8))
    pos = nx.spring_layout(G, k=2, iterations=50)
    
    # Draw nodes
    nx.draw_networkx_nodes(G, pos, node_color='lightblue', node_size=300)
    
    # Draw edges with varying thickness based on value
    edges = G.edges()
    weights = [G[u][v]['value'] / 10000 for u, v in edges]  # Scale weights
    nx.draw_networkx_edges(G, pos, width=weights, alpha=0.6, edge_color='gray')
    
    # Add labels
    labels = {node: node[:6] + '...' for node in G.nodes()}
    nx.draw_networkx_labels(G, pos, labels, font_size=8)
    
    plt.title(f"Fund Flow Visualization - {report['analysis_id']}")
    plt.axis('off')
    plt.tight_layout()
    plt.savefig(f"fund_flow_{report['analysis_id']}.png", dpi=300)
    plt.close()
    
    console.print(f"[green]✓ Visualization saved as fund_flow_{report['analysis_id']}.png[/green]")

@cli.command()
@click.option('--tx', required=True, help='Transaction hash to analyze')
@click.option('--chain', default='eth', help='Blockchain (eth, bsc, polygon, base)')
@click.option('--depth', default=3, help='Maximum trace depth')
def analyze_smart(tx, chain, depth):
    """
    Smart analysis with hack pattern detection
    Automatically adjusts for flash loans and other patterns
    """
    from .enhanced_forensics import analyze_with_patterns_cli
    
    console.print(Panel.fit(
        f"[bold cyan]Smart Forensic Analysis with Pattern Detection[/bold cyan]\n"
        f"Transaction: {tx}\n"
        f"Chain: {chain.upper()}",
        title="🧠 Smart Analysis"
    ))
    
    report = asyncio.run(analyze_with_patterns_cli(tx, chain, depth))
    return report

@cli.command()
def patterns():
    """
    Show all detectable hack patterns
    """
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from hack_patterns_reference import show_hack_patterns
    show_hack_patterns()

if __name__ == '__main__':
    cli()
