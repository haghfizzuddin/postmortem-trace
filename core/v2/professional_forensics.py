"""
Professional DeFi Forensic Platform - Core Value Tracking Engine
Addresses all 4 objectives:
1. Track VALUE, not volume
2. Predict fund movements
3. Support compliance
4. Learn from patterns
"""

from typing import Dict, List, Optional, Set, Tuple, Union
from decimal import Decimal
from dataclasses import dataclass, field
from datetime import datetime
import json
import hashlib
from collections import defaultdict
import pandas as pd
import numpy as np
from web3 import Web3
import asyncio
import aiohttp

# Use existing utilities
from .blockchain_adapter_simple import BlockchainAdapter


def safe_int(value: Union[str, int], default: int = 0) -> int:
    """Safely convert hex or decimal strings to int"""
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        if value.startswith('0x'):
            return int(value, 16)
        else:
            return int(value) if value else default
    return default


@dataclass
class TokenFlow:
    """Represents a single token movement with proper value tracking"""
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
    
    # Value tracking fields
    is_conversion: bool = False
    conversion_pair: Optional[Tuple[str, str]] = None
    conversion_rate: Optional[Decimal] = None
    
    # Compliance fields
    risk_score: float = 0.0
    flags: List[str] = field(default_factory=list)
    entity_tags: List[str] = field(default_factory=list)
    
    def __hash__(self):
        """Unique identifier for deduplication"""
        return hash(f"{self.tx_hash}:{self.from_address}:{self.to_address}:{self.token_address}")

@dataclass
class FundPath:
    """Represents a complete path of fund movement"""
    path_id: str
    flows: List[TokenFlow]
    total_usd_value: Decimal
    start_timestamp: int
    end_timestamp: int
    addresses_touched: Set[str]
    
    # Pattern analysis
    pattern_score: float = 0.0
    predicted_next_actions: List[Dict] = field(default_factory=list)
    
class ProfessionalDeFiForensics:
    def __init__(self, chain: str = 'eth'):
        self.chain = chain
        self.w3 = Web3(Web3.HTTPProvider(self._get_rpc_url(chain)))
        
        # Use blockchain adapter
        self.blockchain = BlockchainAdapter(chain)
        
        # Value tracking
        self.processed_flows: Dict[str, TokenFlow] = {}
        self.value_paths: List[FundPath] = []
        
        # Price oracle integration
        self.price_cache: Dict[str, Decimal] = {}
        self.token_info_cache: Dict[str, Dict] = {}
        
        # Pattern learning database
        self.pattern_db = PatternLearningDB()
        
        # Compliance support
        self.entity_registry = EntityRegistry()
        self.risk_calculator = RiskCalculator()
        
    async def trace_hack_value(self, initial_tx: str, max_depth: int = 10) -> Dict:
        """
        Main entry point - traces hack with proper value tracking
        Returns comprehensive forensic report
        """
        print(f"🔍 Starting Professional Forensic Analysis")
        print(f"📊 Transaction: {initial_tx}")
        
        # Initialize analysis
        analysis_id = self._generate_analysis_id(initial_tx)
        start_time = datetime.now()
        
        # Phase 1: Initial transaction analysis
        initial_flow = await self._analyze_initial_transaction(initial_tx)
        if not initial_flow:
            return {"error": "Failed to analyze initial transaction"}
        
        # Phase 2: Recursive value tracking
        all_flows = await self._trace_value_recursively(
            initial_flow, 
            max_depth,
            track_conversions=True
        )
        
        # Phase 3: Build fund paths
        fund_paths = self._build_fund_paths(all_flows)
        
        # Phase 4: Pattern analysis and prediction
        predictions = await self._analyze_and_predict(fund_paths)
        
        # Phase 5: Generate compliance report
        compliance_data = self._generate_compliance_report(
            fund_paths,
            analysis_id
        )
        
        # Phase 6: Learn from this hack
        self.pattern_db.learn_from_hack(fund_paths, initial_tx)
        
        # Generate final report
        return self._compile_forensic_report(
            analysis_id=analysis_id,
            initial_flow=initial_flow,
            fund_paths=fund_paths,
            predictions=predictions,
            compliance_data=compliance_data,
            execution_time=(datetime.now() - start_time).total_seconds()
        )
    
    async def _analyze_initial_transaction(self, tx_hash: str) -> Optional[TokenFlow]:
        """Analyze the initial hack transaction"""
        try:
            # Use blockchain adapter
            tx_data = await self.blockchain.get_transaction_details(tx_hash)
            if not tx_data:
                return None
            
            tx = tx_data['transaction']
            receipt = tx_data['receipt']
            block = tx_data['block']
            
            # Decode the transaction
            value_str = tx.get('value', '0')
            if value_str and value_str != '0':
                # Native token transfer
                value_wei = safe_int(value_str)
                if value_wei > 0:
                    token_flow = TokenFlow(
                        tx_hash=tx_hash,
                        from_address=tx['from'],
                        to_address=tx['to'],
                        token_symbol='ETH',
                        token_address='0x0',
                        amount_raw=value_wei,
                        amount_decimal=Decimal(value_wei) / Decimal(10**18),
                        usd_value=await self._get_usd_value('ETH', Decimal(value_wei) / Decimal(10**18)),
                        block_number=safe_int(tx.get('blockNumber', '0')),
                        timestamp=block['timestamp'],
                        gas_used=receipt['gasUsed'],
                        gas_price=safe_int(tx.get('gasPrice', '0'))
                    )
                else:
                    # Likely a token transfer
                    token_flow = await self._decode_token_transfer(tx, receipt, block)
            else:
                # No native value, must be a token transfer
                token_flow = await self._decode_token_transfer(tx, receipt, block)
            
            # Initial risk assessment
            token_flow.risk_score = self.risk_calculator.calculate_initial_risk(token_flow)
            
            return token_flow
            
        except Exception as e:
            print(f"❌ Error analyzing initial transaction: {e}")
            return None
    
    async def _trace_value_recursively(
        self, 
        initial_flow: TokenFlow, 
        max_depth: int,
        track_conversions: bool = True
    ) -> List[TokenFlow]:
        """
        Recursively trace value movements, handling conversions properly
        This is the key improvement over the original tracer
        """
        all_flows = [initial_flow]
        processed_addresses = set()
        
        # BFS queue: (address, depth, parent_flow)
        queue = [(initial_flow.to_address, 0, initial_flow)]
        
        while queue:
            current_address, depth, parent_flow = queue.pop(0)
            
            if depth >= max_depth or current_address in processed_addresses:
                continue
                
            processed_addresses.add(current_address)
            
            # Get all transactions from this address
            outgoing_flows = await self._get_outgoing_flows(
                current_address,
                start_block=parent_flow.block_number,
                parent_flow=parent_flow
            )
            
            for flow in outgoing_flows:
                # Check if this is a conversion (swap)
                if track_conversions and self._is_conversion(flow, parent_flow):
                    flow.is_conversion = True
                    flow.conversion_pair = (parent_flow.token_symbol, flow.token_symbol)
                    # Avoid division by zero when calculating conversion rate
                    if parent_flow.usd_value > 0:
                        flow.conversion_rate = flow.usd_value / parent_flow.usd_value
                    else:
                        flow.conversion_rate = Decimal('0')
                
                # Risk scoring
                flow.risk_score = self.risk_calculator.calculate_flow_risk(
                    flow, 
                    parent_flow,
                    depth
                )
                
                # Entity identification
                flow.entity_tags = self.entity_registry.identify_entity(flow.to_address)
                
                # Add to results
                flow_hash = hash(flow)
                if flow_hash not in self.processed_flows:
                    self.processed_flows[flow_hash] = flow
                    all_flows.append(flow)
                    
                    # Continue tracing
                    queue.append((flow.to_address, depth + 1, flow))
        
        return all_flows
    
    def _build_fund_paths(self, flows: List[TokenFlow]) -> List[FundPath]:
        """
        Build coherent fund paths from individual flows
        This solves the double-counting issue
        """
        # Group flows by value continuity
        paths = []
        used_flows = set()
        
        # Start from initial flows
        initial_flows = [f for f in flows if f.from_address == flows[0].from_address]
        
        for initial in initial_flows:
            if hash(initial) in used_flows:
                continue
                
            # Build path
            path_flows = [initial]
            current_value = initial.usd_value
            current_address = initial.to_address
            used_flows.add(hash(initial))
            
            # Follow the value
            while True:
                # Find next flows from current address
                next_flows = [
                    f for f in flows 
                    if f.from_address == current_address 
                    and hash(f) not in used_flows
                ]
                
                if not next_flows:
                    break
                
                # Smart selection: follow the value
                if any(f.is_conversion for f in next_flows):
                    # Prioritize conversions
                    next_flow = next(f for f in next_flows if f.is_conversion)
                else:
                    # Take the highest value flow
                    next_flow = max(next_flows, key=lambda f: f.usd_value)
                
                path_flows.append(next_flow)
                used_flows.add(hash(next_flow))
                current_address = next_flow.to_address
                
                # Track value changes
                if next_flow.is_conversion:
                    current_value = next_flow.usd_value
            
            # Create fund path
            path = FundPath(
                path_id=hashlib.md5(f"{initial.tx_hash}:{len(paths)}".encode()).hexdigest(),
                flows=path_flows,
                total_usd_value=current_value,
                start_timestamp=path_flows[0].timestamp,
                end_timestamp=path_flows[-1].timestamp,
                addresses_touched=set(f.to_address for f in path_flows)
            )
            
            paths.append(path)
        
        return paths
    
    async def _analyze_and_predict(self, fund_paths: List[FundPath]) -> Dict:
        """
        Analyze patterns and predict next moves
        This is objective #2: Predict, don't just report
        """
        predictions = {
            'likely_next_actions': [],
            'risk_addresses': [],
            'time_predictions': {},
            'confidence_scores': {}
        }
        
        for path in fund_paths:
            # Get historical patterns similar to this path
            similar_patterns = self.pattern_db.find_similar_patterns(path)
            
            if similar_patterns:
                # Analyze what happened next in similar cases
                next_actions = self._analyze_historical_next_steps(similar_patterns)
                
                # Generate predictions
                path_predictions = {
                    'path_id': path.path_id,
                    'current_location': path.flows[-1].to_address,
                    'predicted_actions': []
                }
                
                for action, probability in next_actions.items():
                    if probability > 0.3:  # 30% threshold
                        prediction = {
                            'action': action,
                            'probability': probability,
                            'estimated_timeframe': self._estimate_timeframe(action, similar_patterns),
                            'recommended_response': self._get_recommended_response(action)
                        }
                        path_predictions['predicted_actions'].append(prediction)
                
                predictions['likely_next_actions'].append(path_predictions)
            
            # Identify high-risk addresses
            for flow in path.flows:
                if flow.risk_score > 0.7:
                    predictions['risk_addresses'].append({
                        'address': flow.to_address,
                        'risk_score': flow.risk_score,
                        'reason': flow.flags,
                        'entities': flow.entity_tags
                    })
        
        return predictions
    
    def _generate_compliance_report(
        self, 
        fund_paths: List[FundPath],
        analysis_id: str
    ) -> Dict:
        """
        Generate law enforcement ready report
        This is objective #3: Support compliance
        """
        report = {
            'case_id': analysis_id,
            'report_timestamp': datetime.now().isoformat(),
            'executive_summary': {},
            'fund_flows': [],
            'entity_interactions': [],
            'evidence_chain': [],
            'recommended_actions': []
        }
        
        # Executive Summary
        total_stolen = sum(p.total_usd_value for p in fund_paths)
        unique_addresses = set()
        for path in fund_paths:
            unique_addresses.update(path.addresses_touched)
        
        report['executive_summary'] = {
            'total_value_stolen_usd': float(total_stolen),
            'number_of_fund_paths': len(fund_paths),
            'unique_addresses_involved': len(unique_addresses),
            'identified_entities': self._count_identified_entities(fund_paths),
            'high_risk_addresses': self._count_high_risk_addresses(fund_paths)
        }
        
        # Detailed fund flows with evidence
        for path in fund_paths:
            path_report = {
                'path_id': path.path_id,
                'value_usd': float(path.total_usd_value),
                'duration_hours': (path.end_timestamp - path.start_timestamp) / 3600,
                'hop_count': len(path.flows),
                'flows': []
            }
            
            for i, flow in enumerate(path.flows):
                flow_evidence = {
                    'sequence': i + 1,
                    'transaction_hash': flow.tx_hash,
                    'from': flow.from_address,
                    'to': flow.to_address,
                    'value': {
                        'amount': str(flow.amount_decimal),
                        'token': flow.token_symbol,
                        'usd_value': float(flow.usd_value)
                    },
                    'timestamp': datetime.fromtimestamp(flow.timestamp).isoformat(),
                    'block_number': flow.block_number,
                    'risk_indicators': flow.flags,
                    'identified_entities': flow.entity_tags,
                    'etherscan_link': f"https://etherscan.io/tx/{flow.tx_hash}"
                }
                path_report['flows'].append(flow_evidence)
            
            report['fund_flows'].append(path_report)
        
        # Entity interactions
        entities = defaultdict(list)
        for path in fund_paths:
            for flow in path.flows:
                for entity in flow.entity_tags:
                    entities[entity].append({
                        'address': flow.to_address,
                        'interaction_time': datetime.fromtimestamp(flow.timestamp).isoformat(),
                        'value_usd': float(flow.usd_value),
                        'tx_hash': flow.tx_hash
                    })
        
        report['entity_interactions'] = dict(entities)
        
        # Recommended actions for law enforcement
        report['recommended_actions'] = self._generate_le_recommendations(fund_paths)
        
        return report
    
    def _compile_forensic_report(self, **kwargs) -> Dict:
        """Compile the final comprehensive forensic report"""
        report = {
            'analysis_id': kwargs['analysis_id'],
            'execution_time_seconds': kwargs['execution_time'],
            'initial_transaction': {
                'hash': kwargs['initial_flow'].tx_hash,
                'value_usd': float(kwargs['initial_flow'].usd_value),
                'token': kwargs['initial_flow'].token_symbol,
                'timestamp': datetime.fromtimestamp(kwargs['initial_flow'].timestamp).isoformat()
            },
            'value_tracking': {
                'total_paths_traced': len(kwargs['fund_paths']),
                'total_unique_value_usd': float(sum(p.total_usd_value for p in kwargs['fund_paths'])),
                'conversion_events': self._count_conversions(kwargs['fund_paths']),
                'value_loss_to_fees': self._calculate_fee_losses(kwargs['fund_paths'])
            },
            'predictions': kwargs['predictions'],
            'compliance_package': kwargs['compliance_data'],
            'pattern_insights': self.pattern_db.get_insights_summary(),
            'recovery_opportunities': self._identify_recovery_opportunities(kwargs['fund_paths']),
            'visualization_data': self._prepare_visualization_data(kwargs['fund_paths'])
        }
        
        return report
    
    # Helper methods
    async def _get_usd_value(self, token: str, amount: Decimal) -> Decimal:
        """Get USD value using price oracles"""
        # In production, integrate with Chainlink or CoinGecko
        # For now, use cached prices
        if token not in self.price_cache:
            # Fetch from API
            price = await self._fetch_token_price(token)
            self.price_cache[token] = Decimal(str(price))
        
        return amount * self.price_cache[token]
    
    def _is_conversion(self, flow: TokenFlow, parent_flow: TokenFlow) -> bool:
        """Detect if this is a token conversion"""
        # Check if it's a DEX interaction
        dex_addresses = {
            '0x7a250d5630b4cf539739df2c5dacb4c659f2488d',  # Uniswap V2
            '0xe592427a0aece92de3edee1f18e0157c05861564',  # Uniswap V3
            '0xd9e1ce17f2641f24ae83637ab66a2cca9c378b9f',  # SushiSwap
            '0x1111111254fb6c44bac0bed2854e76f90643097d',  # 1inch
        }
        
        # Simple heuristic: different token and similar USD value
        if flow.token_symbol != parent_flow.token_symbol:
            # Avoid division by zero
            if parent_flow.usd_value > 0 and flow.usd_value > 0:
                value_ratio = flow.usd_value / parent_flow.usd_value
                if 0.9 <= value_ratio <= 1.1:  # Within 10% value
                    return True
        
        return flow.to_address.lower() in dex_addresses
    
    def _generate_analysis_id(self, tx_hash: str) -> str:
        """Generate unique analysis ID"""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        hash_short = tx_hash[:8]
        return f"FOR-{self.chain.upper()}-{timestamp}-{hash_short}"
    
    def _get_rpc_url(self, chain: str) -> str:
        """Get RPC URL for chain from config"""
        # Import the existing config
        from config import CHAINS
        return CHAINS.get(chain, CHAINS['eth'])['rpc_url']
    
    # Stub methods for demo - implement with actual logic
    async def _decode_token_transfer(self, tx, receipt, block) -> TokenFlow:
        """Decode token transfer from logs"""
        # Implementation would decode ERC20 Transfer events
        return TokenFlow(
            tx_hash=tx['hash'].hex() if hasattr(tx['hash'], 'hex') else tx['hash'],
            from_address=tx['from'],
            to_address=tx['to'],
            token_symbol='UNKNOWN',
            token_address='0x0',
            amount_raw=0,
            amount_decimal=Decimal(0),
            usd_value=Decimal(0),
            block_number=safe_int(tx['blockNumber']),
            timestamp=block['timestamp'],
            gas_used=receipt['gasUsed'],
            gas_price=safe_int(tx.get('gasPrice', '0'))
        )
    
    async def _get_outgoing_flows(self, address: str, start_block: int, parent_flow: TokenFlow) -> List[TokenFlow]:
        """Get outgoing transactions from address"""
        flows = []
        
        try:
            # Get all transaction types
            normal_txs = await self.blockchain.get_normal_transactions(address, start_block)
            internal_txs = await self.blockchain.get_internal_transactions(address, start_block)
            token_transfers = await self.blockchain.get_token_transfers(address, start_block)
            
            # Debug output
            print(f"\n🔍 Checking {address[:10]}... from block {start_block}")
            print(f"   Found: {len(normal_txs or [])} normal, {len(token_transfers or [])} token, {len(internal_txs or [])} internal txs")
            
            # Process normal transactions
            for tx in (normal_txs or [])[:20]:  # Increased limit to catch more movements
                if tx['from'].lower() == address.lower() and tx.get('to'):
                    value_wei = safe_int(tx.get('value', '0'))
                    if value_wei > 0:  # Only track value transfers
                        flow = TokenFlow(
                            tx_hash=tx['hash'],
                            from_address=tx['from'],
                            to_address=tx['to'],
                            token_symbol='ETH',
                            token_address='0x0',
                            amount_raw=value_wei,
                            amount_decimal=Decimal(value_wei) / Decimal(10**18),
                            usd_value=await self._get_usd_value('ETH', Decimal(value_wei) / Decimal(10**18)),
                            block_number=safe_int(tx['blockNumber']),
                            timestamp=safe_int(tx['timeStamp']),
                            gas_used=safe_int(tx.get('gasUsed', '21000')),
                            gas_price=safe_int(tx.get('gasPrice', '0'))
                        )
                        flows.append(flow)
                        print(f"   → Normal: {tx['to'][:10]}... ({value_wei/10**18:.4f} ETH)")
            
            # Process internal transactions (important for contract interactions)
            for tx in (internal_txs or [])[:20]:
                if tx['from'].lower() == address.lower() and tx.get('to'):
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
                            usd_value=await self._get_usd_value('ETH', Decimal(value_wei) / Decimal(10**18)),
                            block_number=safe_int(tx['blockNumber']),
                            timestamp=safe_int(tx['timeStamp']),
                            gas_used=safe_int(tx.get('gasUsed', '21000')),
                            gas_price=safe_int(tx.get('gasPrice', '0')),
                            flags=['INTERNAL_TX']
                        )
                        flows.append(flow)
                        print(f"   → Internal: {tx['to'][:10]}... ({value_wei/10**18:.4f} ETH)")
            
            # Process token transfers
            for tx in (token_transfers or [])[:30]:  # Increased limit
                if tx['from'].lower() == address.lower() and tx.get('to'):
                    decimals = safe_int(tx.get('tokenDecimal', '18'))
                    value_raw = safe_int(tx['value'])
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
                            usd_value=await self._get_usd_value(tx.get('tokenSymbol', 'UNKNOWN'), value_decimal),
                            block_number=safe_int(tx['blockNumber']),
                            timestamp=safe_int(tx['timeStamp']),
                            gas_used=safe_int(tx.get('gasUsed', '21000')),
                            gas_price=safe_int(tx.get('gasPrice', '0'))
                        )
                        flows.append(flow)
                        print(f"   → Token: {tx['to'][:10]}... ({tx.get('tokenSymbol', 'UNKNOWN')})")
            
        except Exception as e:
            print(f"Error getting outgoing flows: {e}")
            import traceback
            traceback.print_exc()
        
        return flows
    
    async def _fetch_token_price(self, token: str) -> float:
        """Fetch token price from oracle"""
        # Default prices for demo
        prices = {
            'ETH': 3000.0,
            'WETH': 3000.0,
            'USDC': 1.0,
            'USDT': 1.0,
            'DAI': 1.0,
            'AXS': 50.0,  # Axie Infinity token
            'SLP': 0.01,  # Smooth Love Potion
            'UNKNOWN': 0.0,  # Default for unknown tokens
        }
        return prices.get(token, 0.0)
    
    def _analyze_historical_next_steps(self, similar_patterns: List[Dict]) -> Dict[str, float]:
        """Analyze what happened next in similar historical cases"""
        next_actions = defaultdict(float)
        
        for pattern_data in similar_patterns:
            pattern = pattern_data['pattern']
            weight = pattern_data['similarity']
            
            # Aggregate next actions weighted by similarity
            if 'next_actions' in pattern:
                for action in pattern['next_actions']:
                    next_actions[action] += weight
        
        # Normalize to probabilities
        total = sum(next_actions.values())
        if total > 0:
            for action in next_actions:
                next_actions[action] /= total
        
        return dict(next_actions)
    
    def _estimate_timeframe(self, action: str, similar_patterns: List[Dict]) -> str:
        """Estimate timeframe for predicted action"""
        timeframes = {
            'mixer_deposit': '2-4 hours',
            'cex_deposit': '12-24 hours',
            'bridge_transfer': '4-8 hours',
            'defi_interaction': '1-2 hours'
        }
        return timeframes.get(action, '24-48 hours')
    
    def _get_recommended_response(self, action: str) -> str:
        """Get recommended response for predicted action"""
        responses = {
            'mixer_deposit': 'Alert Chainalysis/TRM Labs immediately',
            'cex_deposit': 'Contact exchange compliance team',
            'bridge_transfer': 'Setup cross-chain monitoring',
            'defi_interaction': 'Monitor DeFi protocol for exit'
        }
        return responses.get(action, 'Continue monitoring')
    
    def _count_identified_entities(self, fund_paths: List[FundPath]) -> int:
        """Count identified entities"""
        entities = set()
        for path in fund_paths:
            for flow in path.flows:
                entities.update(flow.entity_tags)
        return len(entities)
    
    def _count_high_risk_addresses(self, fund_paths: List[FundPath]) -> int:
        """Count high risk addresses"""
        high_risk = set()
        for path in fund_paths:
            for flow in path.flows:
                if flow.risk_score > 0.7:
                    high_risk.add(flow.to_address)
        return len(high_risk)
    
    def _count_conversions(self, fund_paths: List[FundPath]) -> int:
        """Count conversion events"""
        return sum(1 for path in fund_paths for flow in path.flows if flow.is_conversion)
    
    def _calculate_fee_losses(self, fund_paths: List[FundPath]) -> float:
        """Calculate value lost to fees"""
        # Simplified calculation
        total_fees = 0
        for path in fund_paths:
            for flow in path.flows:
                # Estimate gas fees
                gas_cost = flow.gas_used * flow.gas_price / 10**18 * 3000  # ETH price
                total_fees += gas_cost
        return total_fees
    
    def _generate_le_recommendations(self, fund_paths: List[FundPath]) -> List[str]:
        """Generate law enforcement recommendations"""
        recommendations = []
        
        # Check for CEX interactions
        cex_found = False
        for path in fund_paths:
            for flow in path.flows:
                if 'CEX' in flow.entity_tags:
                    cex_found = True
                    recommendations.append(f"Contact {flow.entity_tags[0]} compliance immediately")
        
        if not cex_found:
            recommendations.append("No CEX deposits detected yet - continue monitoring")
        
        # Check for mixer usage
        mixer_found = False
        for path in fund_paths:
            for flow in path.flows:
                if 'Mixer' in flow.entity_tags:
                    mixer_found = True
                    recommendations.append("Engage blockchain analytics firms for mixer analysis")
        
        return recommendations
    
    def _identify_recovery_opportunities(self, fund_paths: List[FundPath]) -> List[Dict]:
        """Identify fund recovery opportunities"""
        opportunities = []
        
        for path in fund_paths:
            last_flow = path.flows[-1]
            
            # Check if funds are at CEX
            if 'CEX' in last_flow.entity_tags:
                opportunities.append({
                    'description': f"Funds at {last_flow.entity_tags[0]}",
                    'action': 'Contact exchange compliance team',
                    'value_usd': float(last_flow.usd_value),
                    'urgency': 'HIGH'
                })
        
        return opportunities
    
    def _prepare_visualization_data(self, fund_paths: List[FundPath]) -> Dict:
        """Prepare data for visualization"""
        nodes = []
        edges = []
        
        for path in fund_paths:
            for flow in path.flows:
                # Add nodes
                if flow.from_address not in [n['id'] for n in nodes]:
                    nodes.append({
                        'id': flow.from_address,
                        'label': flow.from_address[:8] + '...',
                        'type': 'address'
                    })
                
                if flow.to_address not in [n['id'] for n in nodes]:
                    nodes.append({
                        'id': flow.to_address,
                        'label': flow.to_address[:8] + '...',
                        'type': 'address',
                        'entities': flow.entity_tags
                    })
                
                # Add edge
                edges.append({
                    'from': flow.from_address,
                    'to': flow.to_address,
                    'value': float(flow.usd_value),
                    'token': flow.token_symbol,
                    'tx_hash': flow.tx_hash
                })
        
        return {'nodes': nodes, 'edges': edges}


class PatternLearningDB:
    """
    Pattern learning database
    This is objective #4: Learn from patterns
    """
    def __init__(self):
        self.patterns = []
        self.pattern_index = {}
        
    def learn_from_hack(self, fund_paths: List[FundPath], initial_tx: str):
        """Learn patterns from this hack"""
        for path in fund_paths:
            pattern = self._extract_pattern(path)
            pattern['source_hack'] = initial_tx
            pattern['timestamp'] = datetime.now().isoformat()
            
            self.patterns.append(pattern)
            self._index_pattern(pattern)
    
    def find_similar_patterns(self, path: FundPath) -> List[Dict]:
        """Find similar historical patterns"""
        current_pattern = self._extract_pattern(path)
        similar = []
        
        for historical in self.patterns:
            similarity = self._calculate_similarity(current_pattern, historical)
            if similarity > 0.7:  # 70% similarity threshold
                similar.append({
                    'pattern': historical,
                    'similarity': similarity
                })
        
        return sorted(similar, key=lambda x: x['similarity'], reverse=True)
    
    def _extract_pattern(self, path: FundPath) -> Dict:
        """Extract pattern features from fund path"""
        return {
            'hop_count': len(path.flows),
            'duration_hours': (path.end_timestamp - path.start_timestamp) / 3600,
            'conversion_count': sum(1 for f in path.flows if f.is_conversion),
            'unique_tokens': len(set(f.token_symbol for f in path.flows)),
            'entity_types': list(set(tag for f in path.flows for tag in f.entity_tags)),
            'avg_hop_time': (path.end_timestamp - path.start_timestamp) / len(path.flows) if path.flows else 0,
            'risk_progression': [f.risk_score for f in path.flows],
            'value_retention': float(path.flows[-1].usd_value / path.flows[0].usd_value) if path.flows else 1.0
        }
    
    def _calculate_similarity(self, pattern1: Dict, pattern2: Dict) -> float:
        """Calculate similarity between two patterns"""
        # Simple similarity based on key features
        scores = []
        
        # Hop count similarity
        hop_diff = abs(pattern1['hop_count'] - pattern2['hop_count'])
        scores.append(1.0 - min(hop_diff / 10, 1.0))
        
        # Duration similarity
        duration_diff = abs(pattern1['duration_hours'] - pattern2['duration_hours'])
        scores.append(1.0 - min(duration_diff / 24, 1.0))
        
        # Entity overlap
        entity_overlap = len(set(pattern1['entity_types']) & set(pattern2['entity_types']))
        max_entities = max(len(pattern1['entity_types']), len(pattern2['entity_types']))
        scores.append(entity_overlap / max_entities if max_entities > 0 else 0)
        
        return sum(scores) / len(scores)
    
    def get_insights_summary(self) -> Dict:
        """Get summary of learned patterns"""
        if not self.patterns:
            return {'message': 'No patterns learned yet'}
        
        return {
            'total_patterns': len(self.patterns),
            'common_hop_counts': self._get_common_values([p['hop_count'] for p in self.patterns]),
            'average_duration_hours': np.mean([p['duration_hours'] for p in self.patterns]),
            'common_entities': self._get_common_entities(),
            'typical_value_retention': np.mean([p['value_retention'] for p in self.patterns])
        }
    
    def _get_common_values(self, values: List) -> List:
        """Get most common values"""
        from collections import Counter
        return [v for v, _ in Counter(values).most_common(5)]
    
    def _get_common_entities(self) -> List[str]:
        """Get most commonly seen entities"""
        all_entities = []
        for pattern in self.patterns:
            all_entities.extend(pattern['entity_types'])
        
        from collections import Counter
        return [e for e, _ in Counter(all_entities).most_common(10)]
    
    def _index_pattern(self, pattern: Dict):
        """Index pattern for fast retrieval"""
        # Index by entity types
        for entity in pattern['entity_types']:
            if entity not in self.pattern_index:
                self.pattern_index[entity] = []
            self.pattern_index[entity].append(pattern)


class EntityRegistry:
    """Registry of known entities (exchanges, mixers, protocols)"""
    def __init__(self):
        self.entities = {
            # Exchanges
            '0x28c6c06298d514db089934071355e5743bf21d60': ['Binance', 'CEX'],
            '0x2910543af39aba0cd09dbb2d50200b3e800a63d2': ['Kraken', 'CEX'],
            '0x0a869d79a7052c7f1b55a8ebabbea3420f0d1e13': ['KuCoin', 'CEX'],
            
            # Mixers
            '0xd90e2f925da726b50c4ed8d0fb90ad053324f31b': ['Tornado.Cash', 'Mixer'],
            '0x23773e65ed146a459791799d01336db287f25334': ['Tornado.Cash', 'Mixer'],
            
            # DeFi Protocols
            '0x7a250d5630b4cf539739df2c5dacb4c659f2488d': ['Uniswap', 'DEX'],
            '0xe592427a0aece92de3edee1f18e0157c05861564': ['Uniswap V3', 'DEX'],
            
            # Bridges
            '0x4dbd4fc535ac27206064b68ffcf827b0a60bab3f': ['Arbitrum Bridge', 'Bridge'],
            '0x401f6c983ea34274ec46f84d70b31c151321188b': ['Polygon Bridge', 'Bridge'],
        }
    
    def identify_entity(self, address: str) -> List[str]:
        """Identify known entities"""
        return self.entities.get(address.lower(), [])
    
    def add_entity(self, address: str, tags: List[str]):
        """Add new entity to registry"""
        self.entities[address.lower()] = tags


class RiskCalculator:
    """Calculate risk scores for transactions and addresses"""
    def calculate_initial_risk(self, flow: TokenFlow) -> float:
        """Calculate initial risk score"""
        score = 0.0
        
        # Large value transfers are higher risk
        if flow.usd_value > Decimal('1000000'):  # $1M+
            score += 0.3
        elif flow.usd_value > Decimal('100000'):  # $100k+
            score += 0.2
        
        # Check if from known exploit address
        # In production, check against exploit database
        
        return min(score, 1.0)
    
    def calculate_flow_risk(self, flow: TokenFlow, parent_flow: TokenFlow, depth: int) -> float:
        """Calculate risk score for a flow"""
        base_score = parent_flow.risk_score * 0.8  # Inherit 80% of parent risk
        
        # Rapid movements increase risk
        time_diff = flow.timestamp - parent_flow.timestamp
        if time_diff < 300:  # Less than 5 minutes
            base_score += 0.2
        
        # Multiple hops increase risk
        base_score += depth * 0.05
        
        # Conversion adds risk
        if flow.is_conversion:
            base_score += 0.1
        
        return min(base_score, 1.0)
