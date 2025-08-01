"""
Enhanced transaction tracer with proper value tracking
"""
from typing import Dict, List, Optional, Set, Tuple
from decimal import Decimal
from web3 import Web3
from utils import BlockchainAPI, format_address, format_value
from config import CHAINS, TORNADO_CASH_CONTRACTS, BRIDGE_CONTRACTS
import time

class EnhancedTracer:
    def __init__(self, chain: str = 'eth'):
        self.chain = chain
        self.api = BlockchainAPI(chain)
        self.w3 = Web3(Web3.HTTPProvider(CHAINS[chain]['rpc_url']))
        
        # Track unique movements to avoid double counting
        self.processed_txs: Set[str] = set()
        self.value_flows: Dict[str, Dict] = {}
        
        # Token price feeds (in production, use Chainlink or CoinGecko)
        self.token_prices = {
            'ETH': 3000,
            'WETH': 3000,
            'USDC': 1,
            'USDT': 1,
            'DAI': 1,
            'WBTC': 50000,
        }
        
        # Token decimals mapping
        self.token_decimals = {
            'ETH': 18,
            'WETH': 18,
            'USDC': 6,
            'USDT': 6,
            'DAI': 18,
            'WBTC': 8,
            'SAND': 18,
            'REVV': 18,
        }
    
    def trace_with_value_tracking(self, tx_hash: str, depth: int = 5) -> Dict:
        """Enhanced tracing that properly tracks value movements"""
        print(f"\n🔍 Enhanced analysis of: {tx_hash}")
        
        # Get initial transaction
        tx = self.api.get_transaction(tx_hash)
        if not tx:
            return {"error": "Transaction not found"}
        
        # Initialize tracking
        result = {
            "initial_tx": tx_hash,
            "chain": self.chain,
            "stolen_value_usd": 0,
            "current_holdings": {},  # Where funds are now
            "conversion_events": [],  # Token swaps/conversions
            "mixer_interactions": [],
            "bridge_transfers": [],
            "unique_addresses": set(),
            "fund_flow_summary": {},
            "risk_addresses": []
        }
        
        # Start recursive tracing
        self._trace_with_conversions(tx, depth, 0, result)
        
        return self._generate_comprehensive_report(result)
    
    def _trace_with_conversions(self, tx: Dict, max_depth: int, 
                               current_depth: int, result: Dict):
        """Trace funds including DEX swaps and conversions"""
        if current_depth >= max_depth:
            return
        
        tx_hash = tx.get('hash', '')
        if tx_hash in self.processed_txs:
            return
        
        self.processed_txs.add(tx_hash)
        
        # Analyze transaction type
        tx_analysis = self._analyze_transaction(tx)
        
        if tx_analysis['type'] == 'swap':
            # Token conversion detected
            result['conversion_events'].append({
                'depth': current_depth,
                'from_token': tx_analysis['from_token'],
                'to_token': tx_analysis['to_token'],
                'from_amount': tx_analysis['from_amount'],
                'to_amount': tx_analysis['to_amount'],
                'usd_value': self._calculate_usd_value(
                    tx_analysis['from_token'], 
                    tx_analysis['from_amount']
                ),
                'dex': tx_analysis['dex'],
                'tx_hash': tx_hash
            })
        
        # Continue tracing based on transaction type
        # ... (implementation continues)
    
    def _analyze_transaction(self, tx: Dict) -> Dict:
        """Identify transaction type and extract relevant data"""
        # Check if it's a DEX swap
        to_address = tx.get('to', '').lower()
        
        # Common DEX routers
        dex_routers = {
            '0x7a250d5630b4cf539739df2c5dacb4c659f2488d': 'Uniswap V2',
            '0xe592427a0aece92de3edee1f18e0157c05861564': 'Uniswap V3',
            '0xd9e1ce17f2641f24ae83637ab66a2cca9c378b9f': 'SushiSwap',
            '0x1111111254fb6c44bac0bed2854e76f90643097d': '1inch',
        }
        
        if to_address in dex_routers:
            # This is likely a swap
            return self._decode_swap_data(tx, dex_routers[to_address])
        
        # Check for direct transfers
        return self._analyze_direct_transfer(tx)
    
    def _calculate_usd_value(self, token: str, amount: Decimal) -> float:
        """Calculate USD value of tokens"""
        price = self.token_prices.get(token, 0)
        return float(amount) * price
    
    def _identify_money_laundering_patterns(self, result: Dict) -> List[Dict]:
        """Identify common laundering patterns"""
        patterns = []
        
        # Pattern 1: Rapid token swapping
        swap_frequency = len(result['conversion_events'])
        if swap_frequency > 5:
            patterns.append({
                'type': 'excessive_swapping',
                'severity': 'high',
                'description': f'Detected {swap_frequency} token swaps - possible obfuscation'
            })
        
        # Pattern 2: Mixer usage after swaps
        mixer_after_swap = any(
            m['timestamp'] > s['timestamp'] 
            for m in result['mixer_interactions'] 
            for s in result['conversion_events']
        )
        if mixer_after_swap:
            patterns.append({
                'type': 'swap_then_mix',
                'severity': 'critical',
                'description': 'Funds swapped then sent to mixer - classic laundering'
            })
        
        # Pattern 3: Split and convert
        if len(result['unique_addresses']) > 10 and swap_frequency > 3:
            patterns.append({
                'type': 'split_and_swap',
                'severity': 'high',
                'description': 'Funds split across addresses then converted - layering technique'
            })
        
        return patterns
    
    def _generate_comprehensive_report(self, result: Dict) -> Dict:
        """Generate a comprehensive analysis report"""
        # Calculate total stolen value
        total_usd = sum(e['usd_value'] for e in result['conversion_events'])
        
        # Identify current locations of funds
        current_locations = self._track_current_fund_locations(result)
        
        # Generate risk assessment
        ml_patterns = self._identify_money_laundering_patterns(result)
        
        return {
            'summary': {
                'total_stolen_usd': total_usd,
                'unique_addresses': len(result['unique_addresses']),
                'conversion_events': len(result['conversion_events']),
                'mixer_usage': len(result['mixer_interactions']),
                'risk_score': self._calculate_risk_score(result),
                'ml_patterns_detected': ml_patterns
            },
            'current_fund_status': current_locations,
            'detailed_flow': result,
            'recovery_opportunities': self._identify_recovery_points(result),
            'recommendations': self._generate_recommendations(result)
        }
    
    def _track_current_fund_locations(self, result: Dict) -> Dict:
        """Identify where funds currently reside"""
        locations = {
            'exchanges': [],
            'mixers': [],
            'defi_protocols': [],
            'unknown_wallets': [],
            'bridges': []
        }
        
        # Analyze final destinations
        # ... (implementation)
        
        return locations
    
    def _identify_recovery_points(self, result: Dict) -> List[Dict]:
        """Identify opportunities for fund recovery"""
        recovery_points = []
        
        # Check for CEX deposits
        for addr in result['unique_addresses']:
            if self._is_exchange_address(addr):
                recovery_points.append({
                    'type': 'cex_deposit',
                    'address': addr,
                    'exchange': self._identify_exchange(addr),
                    'action': 'Contact exchange compliance team'
                })
        
        # Check for DeFi protocol interactions
        # ... (more checks)
        
        return recovery_points
    
    def _generate_recommendations(self, result: Dict) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []
        
        if result['mixer_interactions']:
            recommendations.append(
                "Work with Chainalysis/TRM Labs for mixer analysis"
            )
        
        if any(addr for addr in result['unique_addresses'] 
               if self._is_exchange_address(addr)):
            recommendations.append(
                "Immediately contact exchange compliance teams with evidence"
            )
        
        # More recommendations based on patterns
        
        return recommendations
