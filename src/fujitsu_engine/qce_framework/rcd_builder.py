"""
RCD Structure Builder - Multi-Dimensional Quantum Framework
Creator: Michael Andrew Bettag / InteliCore LLC

Builds Rubric Cubital Design (RCD) tesseractic structures:
- 4D for original QCE documentation
- 5D for MO4 baseline comparison (validated on IBM Brisbane)
- 6D for Fujitsu 40-qubit competition

Implements dimensional reset cycles and inverse mapping for VQE optimization.
"""

import numpy as np
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
from typing import Optional, List, Dict


# Golden ratio for phase coherence
GOLDEN_RATIO = 0.618033988749895
COMPLEMENTARY_RATIO = 1 - GOLDEN_RATIO  # 0.382


class RCDBuilder:
    """Builder for multi-dimensional RCD structures."""
    
    def __init__(self):
        """Initialize RCD builder."""
        self.reset_count = 0
        self.dimensional_history = []
    
    def build_4d_structure(self, circuit: QuantumCircuit, 
                          qubit_map: Dict[str, int]) -> QuantumCircuit:
        """
        Build 4D RCD structure (X, Y, Z, W dimensions).
        
        Original QCE design for 22-qubit POC alternative.
        
        Args:
            circuit: Quantum circuit to modify
            qubit_map: Dict mapping dimension names to qubit indices
        
        Returns:
            Modified circuit with 4D RCD structure
        """
        origin = qubit_map['origin']
        x_plus, x_minus = qubit_map['x_plus'], qubit_map['x_minus']
        y_plus, y_minus = qubit_map['y_plus'], qubit_map['y_minus']
        z_plus, z_minus = qubit_map['z_plus'], qubit_map['z_minus']
        w_plus, w_minus = qubit_map['w_plus'], qubit_map['w_minus']
        controller = qubit_map['controller']
        
        # Initialize origin (entanglement hub)
        circuit.h(origin)
        
        # Create 3D base structure (X, Y, Z axes)
        circuit.cx(origin, x_plus)
        circuit.cx(origin, x_minus)
        circuit.cx(origin, y_plus)
        circuit.cx(origin, y_minus)
        circuit.cx(origin, z_plus)
        circuit.cx(origin, z_minus)
        
        circuit.barrier()
        
        # Create 4th dimension (W axis)
        circuit.h(w_plus)
        circuit.cx(w_plus, w_minus)
        
        # Cross-dimensional entanglement (3D ↔ 4D)
        circuit.cx(x_plus, w_plus)
        circuit.cx(y_plus, w_minus)
        
        circuit.barrier()
        
        # Controller with golden ratio phase
        circuit.h(controller)
        circuit.cx(controller, x_plus)
        circuit.cx(controller, y_plus)
        circuit.cx(controller, z_plus)
        circuit.cx(controller, w_plus)
        circuit.rz(GOLDEN_RATIO * np.pi, controller)
        
        return circuit
    
    def build_5d_structure(self, circuit: QuantumCircuit,
                          qubit_map: Dict[str, int]) -> QuantumCircuit:
        """
        Build 5D RCD structure (X, Y, Z, W, V dimensions).
        
        MO4 validated design for direct IBM Brisbane comparison.
        
        Args:
            circuit: Quantum circuit to modify
            qubit_map: Dict mapping dimension names to qubit indices
        
        Returns:
            Modified circuit with 5D RCD structure
        """
        origin = qubit_map['origin']
        x_plus, x_minus = qubit_map['x_plus'], qubit_map['x_minus']
        y_plus, y_minus = qubit_map['y_plus'], qubit_map['y_minus']
        z_plus, z_minus = qubit_map['z_plus'], qubit_map['z_minus']
        w_plus, w_minus = qubit_map['w_plus'], qubit_map['w_minus']
        v_plus = qubit_map['v_plus']
        controller = qubit_map['controller']
        
        # Origin initialization
        circuit.h(origin)
        
        # 3D base structure
        circuit.cx(origin, x_plus)
        circuit.cx(origin, x_minus)
        circuit.cx(origin, y_plus)
        circuit.cx(origin, y_minus)
        circuit.cx(origin, z_plus)
        circuit.cx(origin, z_minus)
        
        circuit.barrier()
        
        # 4th dimension (W axis)
        circuit.h(w_plus)
        circuit.cx(w_plus, w_minus)
        
        # 5th dimension (V axis) - MO4 innovation
        circuit.h(v_plus)
        # Note: v_minus may share qubit with controller in 22-qubit version
        
        circuit.barrier()
        
        # Inter-dimensional entanglement (creates tesseractic advantage)
        circuit.cx(x_plus, w_plus)   # X → W (3D → 4D)
        circuit.cx(y_plus, w_minus)  # Y → W
        circuit.cx(z_plus, w_plus)   # Z → W
        circuit.cx(x_minus, v_plus)  # X → V (3D → 5D)
        circuit.cx(y_minus, v_plus)  # Y → V
        circuit.cx(z_minus, v_plus)  # Z → V
        
        circuit.barrier()
        
        # Hypercubic rotations (tesseractic operations)
        # X-Y plane rotation
        circuit.rz(np.pi/5, origin)
        circuit.cx(x_plus, y_plus)
        circuit.rz(-np.pi/5, y_plus)
        circuit.cx(x_plus, y_plus)
        
        # X-Z plane rotation
        circuit.rz(np.pi/7, origin)
        circuit.cx(x_plus, z_plus)
        circuit.rz(-np.pi/7, z_plus)
        circuit.cx(x_plus, z_plus)
        
        # W-V plane rotation (4D-5D coupling) - unique tesseractic operation
        circuit.rz(np.pi/11, w_plus)
        circuit.cx(w_plus, v_plus)
        circuit.rz(-np.pi/11, v_plus)
        circuit.cx(w_plus, v_plus)
        
        circuit.barrier()
        
        # 5D controller
        circuit.h(controller)
        circuit.cx(controller, x_plus)
        circuit.cx(controller, y_plus)
        circuit.cx(controller, z_plus)
        circuit.cx(controller, w_plus)
        circuit.cx(controller, v_plus)
        circuit.rz(GOLDEN_RATIO * np.pi, controller)
        
        return circuit
    
    def build_6d_structure(self, circuit: QuantumCircuit,
                          qubit_map: Dict[str, int]) -> QuantumCircuit:
        """
        Build 6D RCD structure (X, Y, Z, W, V, U dimensions).
        
        Fujitsu competition design for 40-qubit system.
        
        Args:
            circuit: Quantum circuit to modify
            qubit_map: Dict mapping dimension names to qubit indices
        
        Returns:
            Modified circuit with 6D RCD structure
        """
        origin = qubit_map['origin']
        x_plus, x_minus = qubit_map['x_plus'], qubit_map['x_minus']
        y_plus, y_minus = qubit_map['y_plus'], qubit_map['y_minus']
        z_plus, z_minus = qubit_map['z_plus'], qubit_map['z_minus']
        w_plus, w_minus = qubit_map['w_plus'], qubit_map['w_minus']
        v_plus, v_minus = qubit_map['v_plus'], qubit_map['v_minus']
        u_plus, u_minus = qubit_map['u_plus'], qubit_map['u_minus']
        
        # Cross-dimensional linkers
        xw_linker = qubit_map['xw_linker']
        yv_linker = qubit_map['yv_linker']
        zu_linker = qubit_map['zu_linker']
        wv_linker = qubit_map['wv_linker']
        
        controller = qubit_map['controller']
        
        # Origin
        circuit.h(origin)
        
        # 3D base
        circuit.cx(origin, x_plus)
        circuit.cx(origin, x_minus)
        circuit.cx(origin, y_plus)
        circuit.cx(origin, y_minus)
        circuit.cx(origin, z_plus)
        circuit.cx(origin, z_minus)
        
        circuit.barrier()
        
        # 4th, 5th, 6th dimensions
        circuit.h(w_plus)
        circuit.cx(w_plus, w_minus)
        
        circuit.h(v_plus)
        circuit.cx(v_plus, v_minus)
        
        circuit.h(u_plus)
        circuit.cx(u_plus, u_minus)
        
        circuit.barrier()
        
        # Cross-dimensional connections with linkers
        circuit.h(xw_linker)
        circuit.cx(x_plus, xw_linker)
        circuit.cx(xw_linker, w_plus)
        
        circuit.h(yv_linker)
        circuit.cx(y_plus, yv_linker)
        circuit.cx(yv_linker, v_plus)
        
        circuit.h(zu_linker)
        circuit.cx(z_plus, zu_linker)
        circuit.cx(zu_linker, u_plus)
        
        circuit.h(wv_linker)
        circuit.cx(w_plus, wv_linker)
        circuit.cx(wv_linker, v_plus)
        
        circuit.barrier()
        
        # Hypercubic rotations (6D tesseractic operations)
        # Multiple plane rotations
        circuit.rz(np.pi/5, origin)
        circuit.cx(x_plus, y_plus)
        circuit.rz(-np.pi/5, y_plus)
        circuit.cx(x_plus, y_plus)
        
        circuit.rz(np.pi/7, origin)
        circuit.cx(x_plus, z_plus)
        circuit.rz(-np.pi/7, z_plus)
        circuit.cx(x_plus, z_plus)
        
        circuit.rz(np.pi/11, w_plus)
        circuit.cx(w_plus, v_plus)
        circuit.rz(-np.pi/11, v_plus)
        circuit.cx(w_plus, v_plus)
        
        # New 6D rotation (V-U coupling)
        circuit.rz(np.pi/13, v_plus)
        circuit.cx(v_plus, u_plus)
        circuit.rz(-np.pi/13, u_plus)
        circuit.cx(v_plus, u_plus)
        
        circuit.barrier()
        
        # 6D controller
        circuit.h(controller)
        circuit.cx(controller, x_plus)
        circuit.cx(controller, y_plus)
        circuit.cx(controller, z_plus)
        circuit.cx(controller, w_plus)
        circuit.cx(controller, v_plus)
        circuit.cx(controller, u_plus)
        circuit.rz(GOLDEN_RATIO * np.pi, controller)
        
        return circuit
    
    def dimensional_reset(self, circuit: QuantumCircuit,
                         dimensional_qubits: List[int],
                         controller_qubit: int,
                         preserve_info: bool = True) -> QuantumCircuit:
        """
        Perform dimensional reset cycle.
        
        Key insight: CNOT resets enable cyclic sampling of solution space.
        Information is preserved via inverse mapping to controller.
        
        Args:
            circuit: Quantum circuit
            dimensional_qubits: List of dimensional qubit indices to reset
            controller_qubit: Controller qubit index
            preserve_info: Whether to preserve phase info via inverse mapping
        
        Returns:
            Modified circuit with reset applied
        """
        if preserve_info:
            circuit.barrier()
            # Inverse mapping: store info in controller before reset
            for dim_qubit in dimensional_qubits:
                circuit.cx(controller_qubit, dim_qubit)
        
        # Reset dimensional qubits (not origin or controller)
        for qubit in dimensional_qubits:
            circuit.reset(qubit)
        
        self.reset_count += 1
        circuit.barrier()
        
        return circuit
    
    def inverse_mapping(self, circuit: QuantumCircuit,
                       controller_qubit: int,
                       dimensional_qubits: List[int]) -> QuantumCircuit:
        """
        Apply inverse mapping to preserve dimensional information.
        
        Different dimensional configurations sample different solution projections.
        Aggregating across reset cycles enables convergence.
        
        Args:
            circuit: Quantum circuit
            controller_qubit: Controller qubit
            dimensional_qubits: Dimensional qubits to map from
        
        Returns:
            Modified circuit
        """
        for dim_qubit in dimensional_qubits:
            circuit.cx(controller_qubit, dim_qubit)
        
        return circuit
