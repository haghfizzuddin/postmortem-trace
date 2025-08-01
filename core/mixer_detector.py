"""
Mixer detection functionality
"""
from typing import Dict, List, Set, Optional
from config import TORNADO_CASH_CONTRACTS
from utils import BlockchainAPI, format_address

class MixerDetector:
    def __init__(self, chain: str = 'eth'):
        self.chain = chain
        self.api = BlockchainAPI(chain)
        self.known_mixers = self._load_known_mixers()
        
    def _load_known_mixers(self) -> Set[str]:
        """Load known mixer addresses"""
        mixers = set()
        
        # Add Tornado Cash addresses
        if self.chain in TORNADO_CASH_CONTRACTS:
            for amount, address in TORNADO_CASH_CONTRACTS[self.chain].items():
                mixers.add(address.lower())
        
        # Add other known mixers
        other_mixers = {
            'eth': [
                '0x8589427373D6D84E98730D7795D8f6f8731FDA16',  # Tornado.cash: TORN Token
                '0x722122dF12D4e14e13Ac3b6895a86e84145b6967',  # Tornado.cash: Proxy
            ],
            'bsc': [
                '0x0D5550d52428E7e3175bfc9550207e4ad3859b17',  # Tornado.cash BSC Proxy
            ]
        }
        
        if self.chain in other_mixers:
            for addr in other_mixers[self.chain]:
                mixers.add(addr.lower())
        
        return mixers
    
    def check_address_mixer_interaction(self, address: str) -> Dict:
        """Check if an address has interacted with known mixers"""
        print(f"\n🔍 Checking mixer interactions for: {format_address(address, short=False)}")
        
        result = {
            "address": address,
            "has_mixer_interaction": False,
            "mixer_transactions": [],
            "tornado_cash_deposits": [],
            "tornado_cash_withdrawals": [],
            "risk_score": 0.0,
            "summary": ""
        }
        
        # Get all transactions
        transactions = self.api.get_normal_transactions(address)
        
        # Check each transaction
        for tx in transactions:
            to_addr = tx.get('to', '').lower()
            from_addr = tx.get('from', '').lower()
            
            # Check if transaction involves a mixer
            if to_addr in self.known_mixers or from_addr in self.known_mixers:
                result['has_mixer_interaction'] = True
                
                mixer_tx = {
                    "hash": tx['hash'],
                    "type": "deposit" if from_addr == address.lower() else "withdrawal",
                    "mixer_address": to_addr if from_addr == address.lower() else from_addr,
                    "value": tx.get('value', '0'),
                    "timestamp": tx.get('timeStamp', ''),
                    "block": tx.get('blockNumber', '')
                }
                
                result['mixer_transactions'].append(mixer_tx)
                
                # Categorize Tornado Cash interactions
                if to_addr in self.known_mixers and from_addr == address.lower():
                    result['tornado_cash_deposits'].append(mixer_tx)
                elif from_addr in self.known_mixers and to_addr == address.lower():
                    result['tornado_cash_withdrawals'].append(mixer_tx)
        
        # Calculate risk score
        result['risk_score'] = self._calculate_mixer_risk_score(result)
        
        # Generate summary
        result['summary'] = self._generate_mixer_summary(result)
        
        return result
    
    def _calculate_mixer_risk_score(self, analysis: Dict) -> float:
        """Calculate risk score based on mixer interactions"""
        score = 0.0
        
        # Base score for any mixer interaction
        if analysis['has_mixer_interaction']:
            score = 50.0
        
        # Additional score based on number of interactions
        interaction_count = len(analysis['mixer_transactions'])
        if interaction_count > 0:
            score += min(interaction_count * 5, 30)  # Max 30 points
        
        # Higher risk for deposits (hiding source)
        deposit_count = len(analysis['tornado_cash_deposits'])
        if deposit_count > 0:
            score += min(deposit_count * 10, 20)  # Max 20 points
        
        return min(score, 100.0)  # Cap at 100
    
    def _generate_mixer_summary(self, analysis: Dict) -> str:
        """Generate human-readable summary"""
        if not analysis['has_mixer_interaction']:
            return "No mixer interactions detected."
        
        parts = []
        
        total_interactions = len(analysis['mixer_transactions'])
        parts.append(f"Found {total_interactions} mixer interaction(s)")
        
        deposits = len(analysis['tornado_cash_deposits'])
        withdrawals = len(analysis['tornado_cash_withdrawals'])
        
        if deposits > 0:
            parts.append(f"{deposits} deposit(s) to Tornado Cash")
        if withdrawals > 0:
            parts.append(f"{withdrawals} withdrawal(s) from Tornado Cash")
        
        risk_level = "LOW"
        if analysis['risk_score'] > 70:
            risk_level = "HIGH"
        elif analysis['risk_score'] > 40:
            risk_level = "MEDIUM"
        
        parts.append(f"Risk Score: {analysis['risk_score']:.1f}/100 ({risk_level})")
        
        return ". ".join(parts)
    
    def check_transaction_mixer_involvement(self, tx_hash: str) -> Dict:
        """Check if a specific transaction involves mixers"""
        tx = self.api.get_transaction(tx_hash)
        if not tx:
            return {"error": "Transaction not found"}
        
        result = {
            "transaction": tx_hash,
            "involves_mixer": False,
            "mixer_type": None,
            "mixer_address": None,
            "direction": None
        }
        
        to_addr = tx.get('to', '').lower()
        from_addr = tx.get('from', '').lower()
        
        if to_addr in self.known_mixers:
            result['involves_mixer'] = True
            result['mixer_address'] = to_addr
            result['direction'] = "deposit"
            result['mixer_type'] = self._identify_mixer_type(to_addr)
        elif from_addr in self.known_mixers:
            result['involves_mixer'] = True
            result['mixer_address'] = from_addr
            result['direction'] = "withdrawal"
            result['mixer_type'] = self._identify_mixer_type(from_addr)
        
        return result
    
    def _identify_mixer_type(self, address: str) -> str:
        """Identify the type of mixer"""
        address = address.lower()
        
        # Check Tornado Cash
        for chain_contracts in TORNADO_CASH_CONTRACTS.values():
            for amount, contract in chain_contracts.items():
                if contract.lower() == address:
                    return f"Tornado Cash ({amount} ETH)"
        
        # Default
        return "Unknown Mixer"
    
    def analyze_mixer_patterns(self, addresses: List[str]) -> Dict:
        """Analyze mixer usage patterns across multiple addresses"""
        pattern_analysis = {
            "total_addresses": len(addresses),
            "addresses_with_mixer": 0,
            "total_mixer_transactions": 0,
            "common_mixers": {},
            "risk_distribution": {
                "high": 0,
                "medium": 0,
                "low": 0
            }
        }
        
        for address in addresses:
            result = self.check_address_mixer_interaction(address)
            
            if result['has_mixer_interaction']:
                pattern_analysis['addresses_with_mixer'] += 1
                pattern_analysis['total_mixer_transactions'] += len(result['mixer_transactions'])
                
                # Count mixer usage
                for tx in result['mixer_transactions']:
                    mixer = tx['mixer_address']
                    pattern_analysis['common_mixers'][mixer] = \
                        pattern_analysis['common_mixers'].get(mixer, 0) + 1
                
                # Risk distribution
                if result['risk_score'] > 70:
                    pattern_analysis['risk_distribution']['high'] += 1
                elif result['risk_score'] > 40:
                    pattern_analysis['risk_distribution']['medium'] += 1
                else:
                    pattern_analysis['risk_distribution']['low'] += 1
        
        return pattern_analysis
