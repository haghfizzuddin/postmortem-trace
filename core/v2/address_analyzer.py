"""
Address analysis module for v2
Analyzes all transactions from/to a suspicious address
"""

import asyncio
from typing import Dict, List, Optional
from decimal import Decimal
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box
from datetime import datetime

from .professional_forensics_enhanced import ProfessionalDeFiForensics, safe_int
from .blockchain_adapter_simple import BlockchainAdapter
from decimal import Decimal
from dataclasses import dataclass
from typing import List

@dataclass
class TokenFlow:
    """Simple token flow for address analysis"""
    tx_hash: str
    from_address: str
    to_address: str
    token_symbol: str
    token_address: str
    amount_raw: int
    amount_decimal: Decimal
    usd_value: Decimal
    block_number: int
    timestamp: int
    gas_used: int
    gas_price: int

console = Console()

class AddressAnalyzer:
    def __init__(self, chain: str = 'eth'):
        self.chain = chain
        self.forensics = ProfessionalDeFiForensics(chain)
        self.blockchain = BlockchainAdapter(chain)
    
    async def analyze_address(self, address: str, lookback_blocks: int = 10000) -> Dict:
        """
        Analyze all activities of a suspicious address
        """
        console.print(f"\n🔍 Analyzing address: {address}")
        console.print(f"📊 Chain: {self.chain.upper()}")
        
        analysis_id = f"ADDR-{self.chain.upper()}-{datetime.now().strftime('%Y%m%d%H%M%S')}-{address[:8]}"
        
        # Get current block
        from utils import BlockchainAPI
        api = BlockchainAPI(self.chain)
        
        # Get current block - Base chain specific handling
        current_block = 18000000  # Ethereum block number
        
        # Base chain has lower block numbers
        if self.chain == 'base':
            current_block = 20000000  # Base is newer, has lower block numbers
            # For safety, just use 0 as start block for Base
            start_block = 0
        else:
            start_block = max(0, current_block - lookback_blocks)
        
        # Get all transactions
        console.print(f"\n[cyan]Fetching transactions from block {start_block}...[/cyan]")
        
        # Get different transaction types
        normal_txs = await self.blockchain.get_normal_transactions(address, start_block)
        token_transfers = await self.blockchain.get_token_transfers(address, start_block)
        internal_txs = await self.blockchain.get_internal_transactions(address, start_block)
        
        console.print(f"Found: {len(normal_txs or [])} normal, {len(token_transfers or [])} token, {len(internal_txs or [])} internal transactions")
        
        # Analyze patterns with enhanced data
        analysis = {
            'address': address,
            'analysis_id': analysis_id,
            'summary': {},
            'incoming_funds': [],
            'outgoing_funds': [],
            'token_holdings': {},
            'interaction_patterns': {
                'top_interactions': [],
                'behavioral_indicators': [],
                'mixer_usage': False,
                'cex_interactions': False
            },
            'risk_assessment': {
                'overall_risk': 5,
                'high_risk_interactions': 0
            },
            'timeline': []
        }
        
        # Process transactions
        all_flows = []
        
        # Normal transactions
        for tx in (normal_txs or []):
            value_wei = safe_int(tx.get('value', '0'))
            if value_wei > 0:
                flow = TokenFlow(
                    tx_hash=tx['hash'],
                    from_address=tx['from'],
                    to_address=tx['to'],
                    token_symbol='ETH',
                    token_address='0x0',
                    amount_raw=value_wei,
                    amount_decimal=Decimal(value_wei) / Decimal(10**18),
                    usd_value=Decimal(value_wei) / Decimal(10**18) * Decimal(3000),  # Placeholder price
                    block_number=safe_int(tx['blockNumber']),
                    timestamp=safe_int(tx['timeStamp']),
                    gas_used=safe_int(tx.get('gasUsed', '21000')),
                    gas_price=safe_int(tx.get('gasPrice', '0'))
                )
                
                # Categorize
                if tx['to'].lower() == address.lower():
                    analysis['incoming_funds'].append(flow)
                else:
                    analysis['outgoing_funds'].append(flow)
                
                all_flows.append(flow)
        
        # Token transfers
        for tx in (token_transfers or []):
            decimals = safe_int(tx.get('tokenDecimal', '18'))
            value_raw = safe_int(tx.get('value', '0'))
            if value_raw > 0:
                value_decimal = Decimal(value_raw) / Decimal(10**decimals)
                
                flow = TokenFlow(
                    tx_hash=tx['hash'],
                    from_address=tx['from'],
                    to_address=tx['to'],
                    token_symbol=tx.get('tokenSymbol', 'UNKNOWN'),
                    token_address=tx.get('contractAddress', ''),
                    amount_raw=value_raw,
                    amount_decimal=value_decimal,
                    usd_value=await self.forensics._get_usd_value(tx.get('tokenSymbol', 'UNKNOWN'), value_decimal),
                    block_number=safe_int(tx['blockNumber']),
                    timestamp=safe_int(tx['timeStamp']),
                    gas_used=safe_int(tx.get('gasUsed', '21000')),
                    gas_price=safe_int(tx.get('gasPrice', '0'))
                )
                
                # Track token holdings
                token = tx.get('tokenSymbol', 'UNKNOWN')
                if token not in analysis['token_holdings']:
                    analysis['token_holdings'][token] = {
                        'balance': Decimal(0),
                        'in_count': 0,
                        'out_count': 0,
                        'total_in': Decimal(0),
                        'total_out': Decimal(0)
                    }
                
                if tx['to'].lower() == address.lower():
                    analysis['incoming_funds'].append(flow)
                    analysis['token_holdings'][token]['balance'] += value_decimal
                    analysis['token_holdings'][token]['in_count'] += 1
                    analysis['token_holdings'][token]['total_in'] += value_decimal
                else:
                    analysis['outgoing_funds'].append(flow)
                    analysis['token_holdings'][token]['balance'] -= value_decimal
                    analysis['token_holdings'][token]['out_count'] += 1
                    analysis['token_holdings'][token]['total_out'] += value_decimal
                
                all_flows.append(flow)
        
        # Calculate summary statistics
        total_in_usd = sum(f.usd_value for f in analysis['incoming_funds'])
        total_out_usd = sum(f.usd_value for f in analysis['outgoing_funds'])
        
        analysis['summary'] = {
            'total_transactions': len(all_flows),
            'total_received_usd': float(total_in_usd),
            'total_sent_usd': float(total_out_usd),
            'net_flow_usd': float(total_in_usd - total_out_usd),
            'unique_counterparties': len(set(
                f.from_address for f in analysis['incoming_funds'] if f.from_address.lower() != address.lower()
            ).union(set(
                f.to_address for f in analysis['outgoing_funds'] if f.to_address.lower() != address.lower()
            ))),
            'first_activity': min(f.timestamp for f in all_flows) if all_flows else 0,
            'last_activity': max(f.timestamp for f in all_flows) if all_flows else 0,
            'active_days': (max(f.timestamp for f in all_flows) - min(f.timestamp for f in all_flows)) // 86400 if all_flows else 0
        }
        
        # Identify patterns
        analysis['interaction_patterns'] = self._identify_patterns(all_flows, address)
        
        # Risk assessment
        analysis['risk_assessment'] = self._assess_address_risk(analysis, all_flows)
        
        # Create timeline
        analysis['timeline'] = self._create_timeline(all_flows)
        
        return analysis
    
    def _count_high_risk_interactions(self, flows: List[TokenFlow]) -> int:
        """Count interactions with high-risk entities"""
        high_risk_count = 0
        mixer_addresses = ['tornado', 'mixer']
        
        for flow in flows:
            for mixer in mixer_addresses:
                if mixer in flow.to_address.lower():
                    high_risk_count += 1
                    break
        
        return high_risk_count
    
    def _create_enhanced_timeline(self, flows: List[TokenFlow], address: str) -> List[Dict]:
        """Create enhanced timeline for display"""
        timeline = []
        sorted_flows = sorted(flows, key=lambda x: x.timestamp, reverse=True)
        
        for flow in sorted_flows[:20]:  # Latest 20
            timeline.append({
                'timestamp': flow.timestamp,
                'direction': 'out' if flow.from_address.lower() == address.lower() else 'in',
                'value': float(flow.usd_value),
                'token': flow.token_symbol,
                'tx_hash': flow.tx_hash,
                'counterparty': flow.to_address if flow.from_address.lower() == address.lower() else flow.from_address
            })
        
        return timeline
    
    async def _analyze_patterns(self, address: str, flows: List[TokenFlow]) -> Dict:
        """Analyze interaction patterns with enhanced structure"""
        patterns = self._identify_patterns(flows, address)
        
        # Calculate top interactions
        interaction_counts = defaultdict(lambda: {'count': 0, 'total_value': 0})
        
        for flow in flows:
            counterparty = flow.to_address if flow.from_address.lower() == address.lower() else flow.from_address
            interaction_counts[counterparty]['count'] += 1
            interaction_counts[counterparty]['total_value'] += float(flow.usd_value)
        
        # Get top 10 interactions
        top_interactions = []
        for addr, data in sorted(interaction_counts.items(), key=lambda x: x[1]['total_value'], reverse=True)[:10]:
            # Identify entity type
            entity_type = self._identify_entity_type(addr)
            
            top_interactions.append({
                'address': addr,
                'entity_type': entity_type,
                'count': data['count'],
                'total_value': data['total_value']
            })
        
        # Check for specific patterns
        mixer_usage = any('tornado' in f.to_address.lower() or 'mixer' in f.to_address.lower() for f in flows)
        cex_interactions = any(self._is_cex_address(f.to_address) for f in flows)
        
        # Build behavioral indicators
        indicators = []
        if patterns.get('high_frequency_trading'):
            indicators.append("High-frequency trading pattern detected")
        if patterns.get('round_number_amounts'):
            indicators.append("Multiple round-number transfers (possible structuring)")
        if mixer_usage:
            indicators.append("Mixer/privacy protocol usage detected")
        if patterns.get('rapid_movements'):
            indicators.append("Rapid fund movements detected")
        
        return {
            'top_interactions': top_interactions,
            'behavioral_indicators': indicators,
            'mixer_usage': mixer_usage,
            'cex_interactions': cex_interactions,
            **patterns  # Include original patterns
        }
    
    def _identify_entity_type(self, address: str) -> str:
        """Identify the type of entity"""
        addr_lower = address.lower()
        
        # Known DEX routers
        if any(dex in addr_lower for dex in ['7a250d56', 'e592427a']):
            return 'DEX'
        
        # Known CEX addresses
        if self._is_cex_address(address):
            return 'CEX'
        
        # Mixer detection
        if any(mixer in addr_lower for mixer in ['tornado', 'mixer']):
            return 'Mixer'
        
        # Bridge detection
        if any(bridge in addr_lower for bridge in ['bridge', 'portal']):
            return 'Bridge'
        
        # Contract vs EOA (simplified)
        # In production, would check actual contract code
        if len(address) == 42:  # Standard address length
            return 'EOA'  # Externally Owned Account
        
        return 'Unknown'
    
    def _is_cex_address(self, address: str) -> bool:
        """Check if address belongs to a CEX"""
        cex_addresses = [
            '28c6c06298d514db089934071355e5743bf21d60',  # Binance
            '2910543af39aba0cd09dbb2d50200b3e800a63d2',  # Kraken
            '0a869d79a7052c7f1b55a8ebabbea3420f0d1e13'   # KuCoin
        ]
        return any(cex in address.lower() for cex in cex_addresses)
    
    def _identify_patterns(self, flows: List[TokenFlow], address: str) -> Dict:
        """Identify suspicious patterns"""
        patterns = {
            'rapid_movements': [],
            'mixing_activity': [],
            'large_transfers': [],
            'suspicious_tokens': [],
            'time_patterns': {}
        }
        
        # Check for rapid movements (multiple txs in short time)
        sorted_flows = sorted(flows, key=lambda x: x.timestamp)
        for i in range(1, len(sorted_flows)):
            time_diff = sorted_flows[i].timestamp - sorted_flows[i-1].timestamp
            if time_diff < 300:  # Less than 5 minutes
                patterns['rapid_movements'].append({
                    'tx1': sorted_flows[i-1].tx_hash,
                    'tx2': sorted_flows[i].tx_hash,
                    'time_diff_seconds': time_diff
                })
        
        # Check for mixer interactions
        for flow in flows:
            if any(tag in flow.entity_tags for tag in ['Mixer', 'Tornado']):
                patterns['mixing_activity'].append({
                    'tx_hash': flow.tx_hash,
                    'mixer': flow.entity_tags[0],
                    'amount': float(flow.amount_decimal),
                    'token': flow.token_symbol
                })
        
        # Large transfers (>$100k)
        for flow in flows:
            if flow.usd_value > 100000:
                patterns['large_transfers'].append({
                    'tx_hash': flow.tx_hash,
                    'amount_usd': float(flow.usd_value),
                    'token': flow.token_symbol,
                    'direction': 'incoming' if flow.to_address.lower() == address.lower() else 'outgoing'
                })
        
        return patterns
    
    def _assess_address_risk(self, analysis: Dict, flows: List[TokenFlow]) -> Dict:
        """Assess risk level of the address"""
        risk_score = 0.0
        risk_factors = []
        
        # Factor 1: High value movements
        if analysis['summary']['total_received_usd'] > 1000000:
            risk_score += 0.2
            risk_factors.append("High value received (>$1M)")
        
        # Factor 2: Rapid movements
        if len(analysis['interaction_patterns']['rapid_movements']) > 5:
            risk_score += 0.3
            risk_factors.append("Multiple rapid movements detected")
        
        # Factor 3: Mixer usage
        if analysis['interaction_patterns']['mixing_activity']:
            risk_score += 0.4
            risk_factors.append("Mixer interactions detected")
        
        # Factor 4: Suspicious token activity
        suspicious_tokens = ['TORN', 'XMR', 'ZEC']  # Privacy tokens
        for token in analysis['token_holdings']:
            if any(st in token.upper() for st in suspicious_tokens):
                risk_score += 0.1
                risk_factors.append(f"Privacy token activity: {token}")
        
        # Factor 5: Short lifespan with high activity
        if analysis['summary']['active_days'] < 7 and analysis['summary']['total_transactions'] > 50:
            risk_score += 0.2
            risk_factors.append("High activity in short timespan")
        
        return {
            'risk_score': min(risk_score, 1.0),
            'risk_level': 'CRITICAL' if risk_score > 0.7 else 'HIGH' if risk_score > 0.5 else 'MEDIUM' if risk_score > 0.3 else 'LOW',
            'risk_factors': risk_factors
        }
    
    def _create_timeline(self, flows: List[TokenFlow]) -> List[Dict]:
        """Create activity timeline"""
        timeline = []
        sorted_flows = sorted(flows, key=lambda x: x.timestamp)
        
        for flow in sorted_flows[:20]:  # Latest 20 for display
            timeline.append({
                'timestamp': datetime.fromtimestamp(flow.timestamp).isoformat(),
                'tx_hash': flow.tx_hash,
                'type': 'incoming' if flow.to_address == flow.to_address else 'outgoing',
                'amount': f"{flow.amount_decimal:.4f} {flow.token_symbol}",
                'usd_value': float(flow.usd_value),
                'counterparty': flow.from_address if flow.to_address == flow.to_address else flow.to_address
            })
        
        return timeline
    
    def display_analysis(self, analysis: Dict):
        """Display address analysis results using semi-enhanced format"""
        from .address_display import display_address_analysis
        display_address_analysis(analysis)


# Add to CLI
async def analyze_address_command(address: str, chain: str = 'eth', lookback: int = 10000):
    """CLI command to analyze an address"""
    analyzer = AddressAnalyzer(chain)
    analysis = await analyzer.analyze_address(address, lookback)
    analyzer.display_analysis(analysis)
    return analysis
