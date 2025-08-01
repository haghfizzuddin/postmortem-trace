"""
Data models for comprehensive hack analysis
"""
from dataclasses import dataclass
from typing import List, Dict, Optional
from datetime import datetime
from decimal import Decimal

@dataclass
class TokenMovement:
    """Track individual token movements with full context"""
    tx_hash: str
    block_number: int
    timestamp: datetime
    from_address: str
    to_address: str
    token_address: str
    token_symbol: str
    amount_raw: int  # Raw amount with decimals
    amount_normalized: Decimal  # Human readable
    usd_value_at_time: Decimal
    gas_used: int
    gas_price: int
    
    # Analysis flags
    is_dex_swap: bool = False
    is_mixer_interaction: bool = False
    is_bridge_transfer: bool = False
    is_cex_deposit: bool = False
    
    # Risk indicators
    risk_flags: List[str] = None
    
    def __post_init__(self):
        if self.risk_flags is None:
            self.risk_flags = []

@dataclass
class AddressProfile:
    """Profile an address involved in the hack"""
    address: str
    first_interaction: datetime
    last_interaction: datetime
    total_received: Dict[str, Decimal]  # token -> amount
    total_sent: Dict[str, Decimal]
    
    # Behavioral analysis
    is_contract: bool
    is_mixer: bool
    is_exchange: bool
    is_bridge: bool
    transaction_count: int
    unique_counterparties: int
    
    # Risk scoring
    risk_score: float
    risk_factors: List[str]
    
    # Labels from external sources
    etherscan_labels: List[str]
    arkham_labels: List[str]
    chainalysis_risk: Optional[str]

@dataclass
class HackAnalysis:
    """Complete hack analysis structure"""
    # Basic info
    incident_name: str
    date: datetime
    initial_tx: str
    total_loss_usd: Decimal
    
    # Detailed tracking
    all_movements: List[TokenMovement]
    involved_addresses: List[AddressProfile]
    
    # Pattern analysis
    laundering_techniques: List[str]
    conversion_chains: List[Dict]  # ETH->USDC->DAI etc
    time_analysis: Dict  # Delays between moves
    
    # Current status
    funds_recovered: Decimal
    funds_frozen: Decimal
    funds_mixed: Decimal
    funds_location_unknown: Decimal
    
    # Action items
    cex_deposit_addresses: List[str]
    high_risk_addresses: List[str]
    recovery_opportunities: List[Dict]
    
    def generate_binance_report(self) -> Dict:
        """Generate report format for Binance security team"""
        return {
            "executive_summary": {
                "incident": self.incident_name,
                "total_loss": f"${self.total_loss_usd:,.2f}",
                "recovery_rate": f"{(self.funds_recovered / self.total_loss_usd * 100):.1f}%",
                "funds_at_risk_on_binance": self._check_binance_exposure()
            },
            "threat_actor_profile": {
                "sophistication": self._assess_sophistication(),
                "techniques": self.laundering_techniques,
                "active_addresses": len([a for a in self.involved_addresses if a.last_interaction > datetime.now()])
            },
            "actionable_intelligence": {
                "freeze_addresses": self.high_risk_addresses,
                "monitor_addresses": [a.address for a in self.involved_addresses if a.risk_score > 0.7],
                "cex_deposits": self.cex_deposit_addresses
            },
            "technical_iocs": self._generate_iocs()
        }
    
    def _assess_sophistication(self) -> str:
        """Assess threat actor sophistication"""
        score = 0
        
        if len(self.laundering_techniques) > 3:
            score += 1
        if any('tornado' in t.lower() for t in self.laundering_techniques):
            score += 1
        if len(self.conversion_chains) > 5:
            score += 1
        if self.funds_mixed > self.total_loss_usd * 0.5:
            score += 2
            
        if score >= 4:
            return "HIGHLY_SOPHISTICATED"
        elif score >= 2:
            return "SOPHISTICATED"
        else:
            return "AMATEUR"
    
    def _check_binance_exposure(self) -> Dict:
        """Check if any addresses interacted with Binance"""
        # In production, check against Binance's hot/cold wallets
        binance_addresses = {
            '0x28c6c06298d514db089934071355e5743bf21d60',  # Binance 14
            '0x21a31ee1afc51d94c2efccaa2092ad1028285549',  # Binance 15
            # ... more addresses
        }
        
        exposed_addresses = []
        for addr in self.involved_addresses:
            if addr.address.lower() in binance_addresses:
                exposed_addresses.append(addr)
        
        return {
            "has_exposure": len(exposed_addresses) > 0,
            "addresses": [a.address for a in exposed_addresses],
            "total_value_at_risk": sum(a.total_received.get('USDT', 0) for a in exposed_addresses)
        }
