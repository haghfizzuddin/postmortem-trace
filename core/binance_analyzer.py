"""
Binance-specific security analysis features
"""
from typing import Dict, List, Set
import requests
from datetime import datetime, timedelta

class BinanceSecurityAnalyzer:
    """Analyzer tailored for Binance security team needs"""
    
    def __init__(self):
        # Binance-specific configurations
        self.binance_hot_wallets = {
            'eth': [
                '0x28c6c06298d514db089934071355e5743bf21d60',
                '0x21a31ee1afc51d94c2efccaa2092ad1028285549',
                '0xdfd5293d8e347dfe59e90efd55b2956a1343963d',
                '0x56eddb7aa87536c09ccc2793473599fd21a8b17f',
                '0x9696f59e4d72e237be84ffd425dcad154bf96976',
            ],
            'bsc': [
                '0x8894e0a0c962cb723c1976a4421c95949be2d4e3',
                '0xe2fc31f816a9b94326492132018c3aecc4a93ae1',
            ]
        }
        
        self.high_risk_protocols = {
            'tornado_cash', 'railgun', 'aztec', 
            'monero_bridges', 'zcash_bridges'
        }
        
    def analyze_for_binance_exposure(self, hack_data: Dict) -> Dict:
        """Analyze hack for Binance-specific risks"""
        report = {
            'risk_level': 'LOW',
            'immediate_actions': [],
            'monitoring_requirements': [],
            'compliance_alerts': [],
            'estimated_binance_exposure': 0
        }
        
        # Check 1: Direct deposits to Binance
        direct_deposits = self._check_direct_deposits(hack_data)
        if direct_deposits:
            report['risk_level'] = 'CRITICAL'
            report['immediate_actions'].append({
                'action': 'FREEZE_ACCOUNTS',
                'addresses': direct_deposits,
                'reason': 'Direct hack proceeds deposit'
            })
        
        # Check 2: Addresses that might deposit soon
        likely_depositors = self._predict_future_deposits(hack_data)
        if likely_depositors:
            report['risk_level'] = max(report['risk_level'], 'HIGH')
            report['monitoring_requirements'].extend(likely_depositors)
        
        # Check 3: Compliance requirements
        if self._involves_sanctioned_entities(hack_data):
            report['compliance_alerts'].append({
                'type': 'OFAC_SANCTION_RISK',
                'details': 'Hack involves Tornado Cash or other sanctioned protocols'
            })
        
        # Check 4: Pattern matching with previous hacks
        similar_patterns = self._match_previous_patterns(hack_data)
        if similar_patterns:
            report['risk_level'] = 'HIGH'
            report['immediate_actions'].append({
                'action': 'ENHANCED_MONITORING',
                'reason': f'Similar to {similar_patterns["hack_name"]} pattern'
            })
        
        return report
    
    def _check_direct_deposits(self, hack_data: Dict) -> List[str]:
        """Check if any hack addresses deposited to Binance"""
        deposits = []
        
        for address in hack_data.get('addresses_involved', []):
            # Check if address sent funds to Binance hot wallets
            for chain, wallets in self.binance_hot_wallets.items():
                if self._has_interaction(address, wallets):
                    deposits.append(address)
        
        return deposits
    
    def _predict_future_deposits(self, hack_data: Dict) -> List[Dict]:
        """Predict which addresses might deposit to Binance"""
        predictions = []
        
        for address in hack_data.get('active_addresses', []):
            risk_score = self._calculate_deposit_probability(address, hack_data)
            if risk_score > 0.7:
                predictions.append({
                    'address': address,
                    'probability': risk_score,
                    'expected_timeframe': '24-72 hours',
                    'monitoring_level': 'HIGH'
                })
        
        return predictions
    
    def _calculate_deposit_probability(self, address: str, hack_data: Dict) -> float:
        """Calculate probability of Binance deposit"""
        score = 0.0
        
        # Factor 1: Time since hack (criminals often wait 30-90 days)
        days_since = (datetime.now() - hack_data['date']).days
        if 30 <= days_since <= 90:
            score += 0.3
        
        # Factor 2: Previous CEX interactions
        if self._has_cex_history(address):
            score += 0.3
        
        # Factor 3: Current holdings
        if self._has_stablecoins(address):
            score += 0.2
        
        # Factor 4: Network analysis
        if self._connected_to_cex_depositors(address, hack_data):
            score += 0.2
        
        return min(score, 1.0)
    
    def generate_realtime_alerts(self, hack_data: Dict) -> List[Dict]:
        """Generate real-time alerts for Binance security team"""
        alerts = []
        
        # Alert 1: Immediate deposit risk
        high_risk_addresses = [
            addr for addr in hack_data['addresses_involved']
            if self._is_approaching_binance(addr)
        ]
        
        if high_risk_addresses:
            alerts.append({
                'severity': 'CRITICAL',
                'type': 'INCOMING_DEPOSIT_RISK',
                'addresses': high_risk_addresses,
                'action': 'PREPARE_FREEZE',
                'eta': '< 1 hour'
            })
        
        # Alert 2: Mixer exit monitoring
        mixer_exits = self._monitor_mixer_exits(hack_data)
        if mixer_exits:
            alerts.append({
                'severity': 'HIGH',
                'type': 'MIXER_EXIT_DETECTED',
                'addresses': mixer_exits,
                'action': 'MONITOR_CLOSELY',
                'note': 'Funds exiting mixer, may attempt CEX deposit'
            })
        
        return alerts
    
    def create_ioc_feed(self, hack_data: Dict) -> Dict:
        """Create Indicators of Compromise for Binance systems"""
        return {
            'version': '1.0',
            'created': datetime.now().isoformat(),
            'hack_id': hack_data['incident_name'],
            'iocs': {
                'addresses': {
                    'high_risk': self._get_high_risk_addresses(hack_data),
                    'medium_risk': self._get_medium_risk_addresses(hack_data),
                    'monitor': self._get_monitor_addresses(hack_data)
                },
                'patterns': {
                    'deposit_patterns': self._extract_deposit_patterns(hack_data),
                    'conversion_patterns': self._extract_conversion_patterns(hack_data),
                    'timing_patterns': self._extract_timing_patterns(hack_data)
                },
                'risk_scores': self._calculate_all_risk_scores(hack_data)
            }
        }
