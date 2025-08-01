"""
Report generation functionality
"""
from datetime import datetime
from typing import Dict, List, Optional
import os
from config import DEFAULT_OUTPUT_DIR, CHAINS
from utils import format_address, format_value, format_timestamp

class ReportGenerator:
    def __init__(self):
        self.template = self._load_template()
        
    def _load_template(self) -> str:
        """Load report template"""
        # For now, return a hardcoded template
        # In production, load from templates/report_template.md
        return """# DeFi Hack Post-Mortem Report

## Executive Summary
{executive_summary}

## Incident Overview
- **Date**: {incident_date}
- **Initial Transaction**: [{tx_hash}]({tx_link})
- **Chain**: {chain}
- **Total Loss**: {total_loss}
- **Status**: {status}

## Attack Vector
{attack_vector}

## Fund Flow Analysis

### Transaction Trace
{transaction_trace}

### Key Addresses
{key_addresses}

### Mixer Interactions
{mixer_analysis}

### Cross-Chain Movements
{bridge_analysis}

## Timeline
{timeline}

## Visualizations
{visualizations}

## Recovery Efforts
{recovery_efforts}

## Recommendations
{recommendations}

## Technical Details
{technical_details}

---
*Report generated on {report_date} using DeFi Hack Forensics Toolkit*
"""
    
    def generate_report(self, analysis_data: Dict, output_path: Optional[str] = None) -> str:
        """Generate a comprehensive report from analysis data"""
        # Prepare report data
        report_data = self._prepare_report_data(analysis_data)
        
        # Fill template
        report_content = self.template.format(**report_data)
        
        # Save report
        if output_path:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            with open(output_path, 'w') as f:
                f.write(report_content)
            print(f"\n📄 Report saved to: {output_path}")
        
        return report_content
    
    def _prepare_report_data(self, analysis: Dict) -> Dict:
        """Prepare data for report template"""
        # Extract chain and transaction info
        chain = analysis.get('chain', 'eth')
        chain_config = CHAINS.get(chain, CHAINS['eth'])
        tx_hash = analysis.get('initial_tx', 'Unknown')
        
        # Calculate totals
        traces = analysis.get('trace_result', {}).get('traces', [])
        total_value = sum(int(t.get('value', '0')) for t in traces)
        
        # Prepare sections
        report_data = {
            'executive_summary': self._generate_executive_summary(analysis),
            'incident_date': self._get_incident_date(analysis),
            'tx_hash': tx_hash,
            'tx_link': f"{chain_config['explorer_url']}/tx/{tx_hash}",
            'chain': chain_config['name'],
            'total_loss': format_value(total_value, chain_config['decimals'], chain_config['native_token']),
            'status': analysis.get('status', 'Under Investigation'),
            'attack_vector': self._describe_attack_vector(analysis),
            'transaction_trace': self._format_transaction_trace(traces),
            'key_addresses': self._format_key_addresses(analysis),
            'mixer_analysis': self._format_mixer_analysis(analysis),
            'bridge_analysis': self._format_bridge_analysis(analysis),
            'timeline': self._generate_timeline(analysis),
            'visualizations': self._generate_visualizations(analysis),
            'recovery_efforts': analysis.get('recovery_efforts', 'No recovery efforts reported'),
            'recommendations': self._generate_recommendations(analysis),
            'technical_details': self._format_technical_details(analysis),
            'report_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')
        }
        
        return report_data
    
    def _generate_executive_summary(self, analysis: Dict) -> str:
        """Generate executive summary"""
        parts = []
        
        # Basic incident info
        total_txs = len(analysis.get('trace_result', {}).get('traces', []))
        mixer_detected = analysis.get('mixer_analysis', {}).get('has_mixer_interaction', False)
        bridge_detected = analysis.get('bridge_analysis', {}).get('bridge_detected', False)
        
        parts.append(f"This report analyzes a DeFi incident involving {total_txs} traced transactions.")
        
        if mixer_detected:
            parts.append("⚠️ **Mixer Usage Detected**: The attacker used privacy protocols to obscure fund trails.")
        
        if bridge_detected:
            parts.append("🌉 **Cross-Chain Activity**: Funds were moved across multiple blockchains.")
        
        # Risk assessment
        risk_score = analysis.get('mixer_analysis', {}).get('risk_score', 0)
        if risk_score > 70:
            parts.append("🔴 **High Risk**: This incident shows sophisticated money laundering techniques.")
        elif risk_score > 40:
            parts.append("🟡 **Medium Risk**: Some obfuscation techniques were employed.")
        
        return " ".join(parts)
    
    def _get_incident_date(self, analysis: Dict) -> str:
        """Extract incident date from analysis"""
        traces = analysis.get('trace_result', {}).get('traces', [])
        if traces and 'timestamp' in traces[0]:
            return format_timestamp(int(traces[0]['timestamp']))
        return "Unknown"
    
    def _describe_attack_vector(self, analysis: Dict) -> str:
        """Describe the attack vector based on analysis"""
        # This would be enhanced with actual attack classification
        return analysis.get('attack_vector', 'Attack vector analysis pending. Common vectors include flash loan attacks, reentrancy, or price manipulation.')
    
    def _format_transaction_trace(self, traces: List[Dict]) -> str:
        """Format transaction traces for report"""
        if not traces:
            return "No transaction traces available."
        
        lines = ["```"]
        for i, trace in enumerate(traces[:20]):  # Limit to 20 for readability
            depth = trace.get('depth', 0)
            indent = "  " * depth
            from_addr = format_address(trace.get('from', ''))
            to_addr = format_address(trace.get('to', ''))
            value = format_value(int(trace.get('value', '0')))
            
            lines.append(f"{indent}[{i+1}] {from_addr} → {to_addr} ({value})")
            
            if trace.get('type') == 'token':
                lines.append(f"{indent}    Token: {trace.get('token', 'Unknown')}")
        
        if len(traces) > 20:
            lines.append(f"... and {len(traces) - 20} more transactions")
        
        lines.append("```")
        return "\n".join(lines)
    
    def _format_key_addresses(self, analysis: Dict) -> str:
        """Format key addresses section"""
        addresses = analysis.get('trace_result', {}).get('addresses_involved', [])
        
        if not addresses:
            return "No addresses identified."
        
        lines = ["| Address | Role | Risk Level |", "|---------|------|------------|"]
        
        for addr in addresses[:10]:  # Top 10 addresses
            # Determine role (simplified)
            role = "Intermediate"
            if addr == analysis.get('attacker_address'):
                role = "**Attacker**"
            elif addr in str(analysis.get('mixer_analysis', {})):
                role = "Mixer"
            
            # Risk level (simplified)
            risk = "Medium"
            
            lines.append(f"| {format_address(addr, short=False)} | {role} | {risk} |")
        
        return "\n".join(lines)
    
    def _format_mixer_analysis(self, analysis: Dict) -> str:
        """Format mixer analysis section"""
        mixer_data = analysis.get('mixer_analysis', {})
        
        if not mixer_data.get('has_mixer_interaction'):
            return "No mixer interactions detected."
        
        parts = [
            f"⚠️ **Mixer Activity Detected**",
            f"- Total mixer transactions: {len(mixer_data.get('mixer_transactions', []))}",
            f"- Risk score: {mixer_data.get('risk_score', 0):.1f}/100",
            f"- Summary: {mixer_data.get('summary', 'N/A')}"
        ]
        
        # Add specific mixer details
        if mixer_data.get('tornado_cash_deposits'):
            parts.append(f"\n**Tornado Cash Deposits**: {len(mixer_data['tornado_cash_deposits'])}")
        
        return "\n".join(parts)
    
    def _format_bridge_analysis(self, analysis: Dict) -> str:
        """Format bridge analysis section"""
        bridge_data = analysis.get('bridge_analysis', {})
        
        if not bridge_data.get('bridge_detected'):
            return "No cross-chain bridge activity detected."
        
        parts = [
            f"🌉 **Cross-Chain Activity Detected**",
            f"- Bridge used: {bridge_data.get('bridge_name', 'Unknown')}",
            f"- Source chain: {bridge_data.get('source_chain', 'Unknown')}",
            f"- Possible destinations: {', '.join(bridge_data.get('destination_chains_checked', []))}"
        ]
        
        return "\n".join(parts)
    
    def _generate_timeline(self, analysis: Dict) -> str:
        """Generate incident timeline"""
        traces = analysis.get('trace_result', {}).get('traces', [])
        
        if not traces:
            return "Timeline not available."
        
        lines = ["```mermaid", "timeline", "    title Incident Timeline"]
        
        # Add key events
        for i, trace in enumerate(traces[:5]):  # First 5 key transactions
            if 'timestamp' in trace:
                time_str = format_timestamp(int(trace['timestamp']))
                value = format_value(int(trace.get('value', '0')))
                lines.append(f"    {time_str} : Transaction {i+1} ({value})")
        
        lines.append("```")
        return "\n".join(lines)
    
    def _generate_visualizations(self, analysis: Dict) -> str:
        """Generate visualization section"""
        # This would include actual chart generation
        return """### Fund Flow Diagram
```mermaid
graph LR
    A[Attacker] -->|Initial TX| B[Contract]
    B -->|Exploit| C[Stolen Funds]
    C -->|Transfer| D[Mixer]
    D -->|Obfuscated| E[Unknown]
```

*Note: For detailed visualizations, use the `--visualize` flag when running the analysis.*"""
    
    def _generate_recommendations(self, analysis: Dict) -> str:
        """Generate recommendations based on analysis"""
        recommendations = []
        
        # Basic recommendations
        recommendations.append("1. **Immediate Actions**:")
        recommendations.append("   - Monitor identified addresses for further activity")
        recommendations.append("   - Contact relevant exchanges to flag suspicious addresses")
        recommendations.append("   - Prepare detailed incident report for law enforcement")
        
        if analysis.get('mixer_analysis', {}).get('has_mixer_interaction'):
            recommendations.append("\n2. **Mixer-Related Actions**:")
            recommendations.append("   - Work with blockchain analytics firms to trace through mixers")
            recommendations.append("   - Monitor mixer exit addresses")
        
        if analysis.get('bridge_analysis', {}).get('bridge_detected'):
            recommendations.append("\n3. **Cross-Chain Actions**:")
            recommendations.append("   - Coordinate with teams on destination chains")
            recommendations.append("   - Monitor bridge exit points on all possible chains")
        
        recommendations.append("\n4. **Long-term Security**:")
        recommendations.append("   - Audit similar contracts for the same vulnerability")
        recommendations.append("   - Implement monitoring for similar attack patterns")
        recommendations.append("   - Enhance security protocols and response procedures")
        
        return "\n".join(recommendations)
    
    def _format_technical_details(self, analysis: Dict) -> str:
        """Format technical details section"""
        details = [
            "### Analysis Metadata",
            f"- Analysis timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}",
            f"- Toolkit version: 1.0.0",
            f"- Chains analyzed: {', '.join(analysis.get('chains_analyzed', ['eth']))}",
            f"- Total transactions analyzed: {len(analysis.get('trace_result', {}).get('traces', []))}",
            f"- Depth reached: {analysis.get('trace_result', {}).get('depth_reached', 0)}",
            "",
            "### Raw Data",
            "Raw analysis data is available in JSON format for further investigation."
        ]
        
        return "\n".join(details)
    
    def generate_quick_summary(self, analysis: Dict) -> str:
        """Generate a quick summary for CLI output"""
        summary = [
            "\n" + "=" * 60,
            "QUICK SUMMARY",
            "=" * 60
        ]
        
        # Basic info
        tx_hash = analysis.get('initial_tx', 'Unknown')
        chain = analysis.get('chain', 'eth')
        total_txs = len(analysis.get('trace_result', {}).get('traces', []))
        
        summary.extend([
            f"Transaction: {tx_hash}",
            f"Chain: {chain}",
            f"Transactions traced: {total_txs}"
        ])
        
        # Mixer detection
        if analysis.get('mixer_analysis', {}).get('has_mixer_interaction'):
            risk_score = analysis.get('mixer_analysis', {}).get('risk_score', 0)
            summary.append(f"\n⚠️  MIXER DETECTED - Risk Score: {risk_score:.1f}/100")
        
        # Bridge detection
        if analysis.get('bridge_analysis', {}).get('bridge_detected'):
            bridge_name = analysis.get('bridge_analysis', {}).get('bridge_name', 'Unknown')
            summary.append(f"\n🌉 BRIDGE DETECTED - {bridge_name}")
        
        summary.append("=" * 60 + "\n")
        
        return "\n".join(summary)
