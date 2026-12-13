"""
QCE Framework Package
Quantum Cosmological Engineering for Adaptive Error Mitigation

Creator: Michael Andrew Bettag / InteliCore LLC
For: Fujitsu Quantum Simulator Challenge 2026
"""

from .equations import (
    FSEFeedback,
    SIIDetector,
    EDITracker,
    PERCSSAnchor,
    REEController,
    REFMonitor,
    SMOOptimizer,
)
from .rcd_builder import RCDBuilder
from .mo4_mapper import (
    create_22qubit_mapping,
    create_40qubit_mapping,
    extract_22qubit_circuit_from_mo4,
    build_mo4_to_22_qubit_map,
)

__all__ = [
    # Core equations
    'FSEFeedback',
    'SIIDetector',
    'EDITracker',
    'PERCSSAnchor',
    'REEController',
    'REFMonitor',
    'SMOOptimizer',
    # Structure builder
    'RCDBuilder',
    # Mapping utilities
    'create_22qubit_mapping',
    'create_40qubit_mapping',
    'extract_22qubit_circuit_from_mo4',
    'build_mo4_to_22_qubit_map',
]

__version__ = '1.0.0'
__author__ = 'Michael Andrew Bettag'
__license__ = 'Proprietary - InteliCore LLC'
