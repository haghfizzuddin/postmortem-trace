"""
Professional DeFi Forensic Platform v2
Core modules for accurate value tracking and prediction
"""

from .professional_forensics_enhanced import (
    ProfessionalDeFiForensics,
    PatternLearningDB,
    EntityRegistry,
    RiskCalculator
)

from .address_analyzer import AddressAnalyzer

__version__ = "2.0.0"
__all__ = [
    'ProfessionalDeFiForensics',
    'PatternLearningDB',
    'EntityRegistry',
    'RiskCalculator',
    'AddressAnalyzer'
]
