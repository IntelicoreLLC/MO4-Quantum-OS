"""
MO4 Qubit Mapper - 127-qubit to 22/40-qubit Extraction
Creator: Michael Andrew Bettag / InteliCore LLC

Maps the full IBM Brisbane MO4 circuit (127 qubits) down to:
- 22 qubits for local POC
- 40 qubits for Fujitsu competition

Preserves the core 5D/6D RCD tesseractic structure.
"""

import re
from typing import Dict, List, Tuple
from qiskit import QuantumCircuit


# =============================================================================
# MO4 STRUCTURE MAPPING (from magnum-opus-4.txt analysis)
# =============================================================================

MO4_127_QUBIT_MAP = {
    'core_framework': list(range(0, 8)),      # q[0-7]
    'sii_detection': list(range(8, 16)),      # q[8-15]
    'ree_evolution': list(range(16, 24)),     # q[16-23]
    'edi_energy': list(range(24, 32)),        # q[24-31]
    'ref_entropy': list(range(32, 40)),       # q[32-39]
    'percss_bus': list(range(40, 56)),        # q[40-55]
    'rcd_5d_structure': list(range(56, 96)),  # q[56-95] - CORE 5D RCD
    'application_circuits': list(range(96, 127))  # q[96-126]
}

# Core 5D RCD qubit assignments (from QASM analysis)
RCD_5D_CORE_QUBITS = {
    'origin': 56,        # Core hub (X-Y-Z)
    'x_plus': 57,
    'x_minus': 58,
    'y_plus': 59,
    'y_minus': 60,
    'z_plus': 61,
    'z_minus': 62,
    'w_plus': 65,        # 4th dimension
    'w_minus': 66,
    'w_link1': 67,
    'v_plus': 73,        # 5th dimension
    'v_minus': 74,
    'v_link1': 75,
    'controller': 80     # Tesseractic controller with golden ratio
}


# =============================================================================
# 22-QUBIT POC MAPPING
# =============================================================================

def create_22qubit_mapping() -> Dict[str, List[int]]:
    """
    Create mapping for POC (now 23 qubits to avoid overlapping):
    - q[0-10]: 5D RCD structure (11 qubits)
    - q[11-16]: QCE control layer (6 qubits)
    - q[17-22]: VQE working space for LiH (6 qubits)
    
    Returns:
        Dict mapping components to qubit indices
    """
    return {
        'rcd_5d': {
            'origin': 0,
            'x_plus': 1,
            'x_minus': 2,
            'y_plus': 3,
            'y_minus': 4,
            'z_plus': 5,
            'z_minus': 6,
            'w_plus': 7,     # 4th dimension
            'w_minus': 8,
            'v_plus': 9,     # 5th dimension
            'controller': 10 # Separated from v_plus (was shared at 9)
        },
        'qce_control': {
            'sii_primary': 11,
            'sii_secondary': 12,
            'edi': 13,
            'ree_ref': 14,     # REE and REF share qubit
            'smo': 15,
            'percss': 16
        },
        'vqe_lih': {
            'li_1s': 17,
            'li_2s': 18,
            'h_1s': 19,
            'bonding': 20,
            'antibonding': 21,
            'ansatz': 22
        }
    }


# =============================================================================
# 40-QUBIT FUJITSU MAPPING
# =============================================================================

def create_40qubit_mapping() -> Dict[str, List[int]]:
    """
    Create mapping for 40-qubit Fujitsu:
    - q[0-17]: 6D RCD structure (18 qubits)
    - q[18-29]: Enhanced QCE control (12 qubits)
    - q[30-39]: VQE working space for CH4 (10 qubits)
    
    Returns:
        Dict mapping components to qubit indices
    """
    return {
        'rcd_6d': {
            'origin': 0,
            'x_plus': 1,
            'x_minus': 2,
            'y_plus': 3,
            'y_minus': 4,
            'z_plus': 5,
            'z_minus': 6,
            'w_plus': 7,      # 4th dimension
            'w_minus': 8,
            'v_plus': 9,      # 5th dimension
            'v_minus': 10,
            'u_plus': 11,     # 6th dimension (NEW for Fujitsu)
            'u_minus': 12,
            'xw_linker': 13,  # Cross-dimensional links
            'yv_linker': 14,
            'zu_linker': 15,
            'wv_linker': 16,
            'controller': 17  # 6D controller
        },
        'qce_control': {
            'sii_primary': 18,
            'sii_secondary': 19,
            'fse_feedback': 20,
            'fse_params': 21,
            'edi_high': 22,
            'edi_low': 23,
            'ree_evolution': 24,
            'ree_adaptive': 25,
            'ref_entropy': 26,
            'smo_optimize': 27,
            'percss_anchor': 28,
            'percss_monitor': 29
        },
        'vqe_ch4': {
            'c_2s': 30,
            'c_2p': 31,
            'h1_1s': 32,
            'h2_1s': 33,
            'h3_1s': 34,
            'h4_1s': 35,
            'bonding1': 36,
            'bonding2': 37,
            'ansatz1': 38,
            'ansatz2': 39
        }
    }


# =============================================================================
# EXTRACTION FUNCTIONS
# =============================================================================

def extract_5d_rcd_gates(mo4_qasm_content: str) -> List[str]:
    """
    Extract the core 5D RCD structure gates from MO4 QASM.
    
    Args:
        mo4_qasm_content: Full MO4 QASM circuit as string
    
    Returns:
        List of QASM gate commands for 5D RCD structure
    """
    # Find PHASE 2 section (lines 77-168 in original)
    lines = mo4_qasm_content.split('\n')
    
    rcd_gates = []
    in_rcd_section = False
    
    for line in lines:
        # Detect start of 5D RCD section
        if 'PHASE 2: 5D Tesseractic Structure' in line:
            in_rcd_section = True
            continue
        
        # Detect end of RCD section
        if in_rcd_section and 'PHASE 3' in line:
            break
        
        # Extract relevant gates
        if in_rcd_section:
            # Skip comments and barriers
            if line.strip().startswith('//') or line.strip().startswith('barrier'):
                continue
            
            # Extract gates operating on RCD qubits (q[56-95])
            if any(gate in line for gate in ['h q[', 'cx q[', 'rz(', 'barrier']):
                # Check if qubit indices are in RCD range
                qubit_matches = re.findall(r'q\[(\d+)\]', line)
                if qubit_matches and all(56 <= int(q) <= 95 for q in qubit_matches):
                    rcd_gates.append(line.strip())
    
    return rcd_gates


def remap_qubits_22(gate_line: str, mo4_to_22_map: Dict[int, int]) -> str:
    """
    Remap qubit indices from MO4 127-qubit to 22-qubit POC.
    
    Args:
        gate_line: QASM gate command
        mo4_to_22_map: Mapping from MO4 indices to 22-qubit indices
    
    Returns:
        Remapped QASM gate command
    """
    # Find all qubit references
    def replace_qubit(match):
        old_idx = int(match.group(1))
        new_idx = mo4_to_22_map.get(old_idx, old_idx)  # Keep if not in map
        return f'q[{new_idx}]'
    
    return re.sub(r'q\[(\d+)\]', replace_qubit, gate_line)


def build_mo4_to_22_qubit_map() -> Dict[int, int]:
    """
    Create complete mapping from MO4 127-qubit indices to 22-qubit POC.
    
    Returns:
        Dict mapping MO4 qubit index -> 22-qubit index
    """
    mapping_22 = create_22qubit_mapping()
    mo4_rcd = RCD_5D_CORE_QUBITS
    
    # Map 5D RCD structure
    qubit_map = {
        mo4_rcd['origin']: mapping_22['rcd_5d']['origin'],
        mo4_rcd['x_plus']: mapping_22['rcd_5d']['x_plus'],
        mo4_rcd['x_minus']: mapping_22['rcd_5d']['x_minus'],
        mo4_rcd['y_plus']: mapping_22['rcd_5d']['y_plus'],
        mo4_rcd['y_minus']: mapping_22['rcd_5d']['y_minus'],
        mo4_rcd['z_plus']: mapping_22['rcd_5d']['z_plus'],
        mo4_rcd['z_minus']: mapping_22['rcd_5d']['z_minus'],
        mo4_rcd['w_plus']: mapping_22['rcd_5d']['w_plus'],
        mo4_rcd['w_minus']: mapping_22['rcd_5d']['w_minus'],
        mo4_rcd['v_plus']: mapping_22['rcd_5d']['v_plus'],
        mo4_rcd['controller']: mapping_22['rcd_5d']['controller'],
    }
    
    # Map QCE control qubits (simplified from MO4)
    mo4_sii = MO4_127_QUBIT_MAP['sii_detection']
    qubit_map[mo4_sii[0]] = mapping_22['qce_control']['sii_primary']
    qubit_map[mo4_sii[4]] = mapping_22['qce_control']['sii_secondary']
    
    mo4_edi = MO4_127_QUBIT_MAP['edi_energy']
    qubit_map[mo4_edi[0]] = mapping_22['qce_control']['edi']
    
    # Map PERCSS
    mo4_percss = MO4_127_QUBIT_MAP['percss_bus']
    qubit_map[mo4_percss[0]] = mapping_22['qce_control']['percss']
    
    return qubit_map


def extract_22qubit_circuit_from_mo4(mo4_qasm_path: str) -> QuantumCircuit:
    """
    Extract 22-qubit POC circuit from full MO4 127-qubit QASM.
    
    Args:
        mo4_qasm_path: Path to magnum-opus-4.txt QASM file
    
    Returns:
        Qiskit QuantumCircuit with 22 qubits
    """
    # Read MO4 QASM
    with open(mo4_qasm_path, 'r') as f:
        mo4_content = f.read()
    
    # Extract RCD gates
    rcd_gates = extract_5d_rcd_gates(mo4_content)
    
    # Create qubit mapping
    qubit_map = build_mo4_to_22_qubit_map()
    
    # Create 22-qubit circuit
    qc = QuantumCircuit(22, 16)  # 22 qubits, 16 classical bits
    
    # Remap and add gates
    for gate_line in rcd_gates:
        remapped_gate = remap_qubits_22(gate_line, qubit_map)
        
        # Parse and add gate to circuit
        # This is a simplified parser - full implementation would handle all gate types
        if 'h q[' in remapped_gate:
            qubit = int(re.search(r'q\[(\d+)\]', remapped_gate).group(1))
            qc.h(qubit)
        elif 'cx q[' in remapped_gate:
            qubits = [int(q) for q in re.findall(r'q\[(\d+)\]', remapped_gate)]
            if len(qubits) == 2:
                qc.cx(qubits[0], qubits[1])
        elif 'rz(' in remapped_gate:
            match = re.search(r'rz\(([^)]+)\)\s+q\[(\d+)\]', remapped_gate)
            if match:
                angle_str, qubit_str = match.groups()
                qubit = int(qubit_str)
                
                # Parse angle (handle pi/N format)
                if 'pi' in angle_str:
                    import numpy as np
                    angle = eval(angle_str.replace('pi', 'np.pi'))
                else:
                    angle = float(angle_str)
                
                qc.rz(angle, qubit)
    
    return qc


# =============================================================================
# VALIDATION FUNCTIONS
# =============================================================================

def verify_structural_equivalence(original_stats: Dict, scaled_stats: Dict,
                                  tolerance: float = 0.1) -> bool:
    """
    Verify that scaled circuit preserves tesseractic structure properties.
    
    Args:
        original_stats: Statistics from original MO4 circuit
        scaled_stats: Statistics from scaled 22/40-qubit circuit
        tolerance: Acceptable relative difference
    
    Returns:
        True if circuits are structurally equivalent
    """
    # Check entanglement structure
    if 'entanglement_depth' in original_stats and 'entanglement_depth' in scaled_stats:
        rel_diff = abs(original_stats['entanglement_depth'] - scaled_stats['entanglement_depth'])
        rel_diff /= max(original_stats['entanglement_depth'], 1)
        if rel_diff > tolerance:
            return False
    
    # Check gate count ratios
    if 'total_gates' in original_stats and 'total_gates' in scaled_stats:
        # Scaled version should have proportionally fewer gates
        expected_ratio = scaled_stats['num_qubits'] / original_stats['num_qubits']
        actual_ratio = scaled_stats['total_gates'] / original_stats['total_gates']
        
        if abs(actual_ratio - expected_ratio) / expected_ratio > tolerance:
            return False
    
    return True
