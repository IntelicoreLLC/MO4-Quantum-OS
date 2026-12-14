"""
22-Qubit Proof of Concept Circuit
Creator: Michael Andrew Bettag / InteliCore LLC

Integrates:
- 5D RCD structure (MO4 baseline)
- QCE control layer (SII, FSE, EDI, PERCSS)
- VQE for LiH molecule

Implements both baseline (MO4 only) and QCE-enhanced modes.
"""

import numpy as np
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
from qiskit_aer import AerSimulator
from typing import Dict, List, Optional, Tuple

# Import our QCE framework
import sys
sys.path.append('../')
from qce_framework import (
    RCDBuilder, 
    FSEFeedback, 
    SIIDetector, 
    PERCSSAnchor,
    REEController,
    REFMonitor,
    SMOOptimizer,
    create_22qubit_mapping
)
from vqe_implementation.molecules import LiHMolecule
from vqe_implementation.energy_evaluator import (
    compute_energy_from_counts,
    initialize_vqe_parameters,
    VQETracker,
    OPTIMIZER_CONFIG,
    SHOT_CONFIG
)
from utilities.ibm_data_parser import load_brisbane_data, compute_baseline_statistics


class POC22Qubit:
    """
    22-Qubit Proof of Concept for Fujitsu Challenge.
    
    Qubit allocation:
    - q[0-9]: 5D RCD structure
    - q[10-15]: QCE control layer
    - q[16-21]: LiH VQE working space
    """
    
    def __init__(self, mode: str = 'qce_enhanced'):
        """
        Initialize 22-qubit POC.
        
        Args:
            mode: 'baseline' (MO4 only) or 'qce_enhanced' (MO4 + QCE)
        """
        self.mode = mode
        self.qubit_map = create_22qubit_mapping()
        
        # Initialize components
        self.rcd_builder = RCDBuilder()
        self.fse = FSEFeedback()
        self.sii = SIIDetector(self.fse)
        self.percss = PERCSSAnchor()
        self.molecule = LiHMolecule()
        self.vqe_tracker = VQETracker()
        
        # New QCE Controllers
        self.ree = REEController()
        self.ref = REFMonitor()
        self.smo = SMOOptimizer()
        self.rho_0 = None # Initial density matrix for REF
        
        # Get Hamiltonian
        self.hamiltonian = self.molecule.generate_hamiltonian()
        
        print(f"Initialized 22-qubit POC in {mode} mode")
        print(f"Molecule: LiH with {self.molecule.num_qubits} qubits")
        print(f"Target energy: {self.molecule.REFERENCE_ENERGY:.4f} Ha")
    
    def build_baseline_circuit(self, params: np.ndarray) -> QuantumCircuit:
        """
        Build baseline MO4 circuit (no QCE enhancement).
        
        Args:
            params: VQE variational parameters
        
        Returns:
            Quantum circuit
        """
        qc = QuantumCircuit(23, 16)  # Updated to 23 qubits
        
        # Build 5D RCD structure
        self.rcd_builder.build_5d_structure(qc, self.qubit_map['rcd_5d'])
        
        qc.barrier()
        
        # Build VQE ansatz for LiH
        self._build_lih_ansatz(qc, params)
        
        qc.barrier()
        
        # Measurements
        self._add_measurements(qc)
        
        return qc
    
    def build_qce_enhanced_circuit(self, params: np.ndarray, 
                                   iteration: int = 0) -> QuantumCircuit:
        """
        Build QCE-enhanced circuit with SII detection and FSE feedback.
        
        Args:
            params: VQE variational parameters
            iteration: Current VQE iteration (for reset logic)
        
        Returns:
            Quantum circuit
        """
        qc = QuantumCircuit(23, 16)  # Updated to 23 qubits
        
        # Build 5D RCD structure
        self.rcd_builder.build_5d_structure(qc, self.qubit_map['rcd_5d'])
        
        qc.barrier()
        
        # Add QCE control layer
        self._build_qce_control(qc)
        
        qc.barrier()
        
        # Build VQE ansatz
        self._build_lih_ansatz(qc, params)
        
        qc.barrier()
        
        # SII-VQE coupling (monitor ansatz evolution)
        self._add_sii_monitoring(qc)
        
        qc.barrier()
        
        # Check if dimensional reset needed
        if iteration > 0 and iteration % 20 == 0:  # Reset every 20 iterations
            dimensional_qubits = list(range(1, 9))  # All except origin and controller
            controller = self.qubit_map['rcd_5d']['controller']
            self.rcd_builder.dimensional_reset(qc, dimensional_qubits, controller)
        
        # Measurements
        self._add_measurements(qc)
        
        return qc
    
    def _build_qce_control(self, qc: QuantumCircuit):
        """Build QCE control layer."""
        qce = self.qubit_map['qce_control']
        
        # SII detection qubits
        qc.h(qce['sii_primary'])
        qc.h(qce['sii_secondary'])
        
        # EDI energy tracking
        qc.h(qce['edi'])
        qc.rz(0.618 * np.pi, qce['edi'])  # Golden ratio phase
        
        # PERCSS stability anchor
        qc.h(qce['percss'])
        # Couple to RCD controller
        rcd_controller = self.qubit_map['rcd_5d']['controller']
        qc.cx(qce['percss'], rcd_controller)
        qc.cx(rcd_controller, qce['percss'])  # Bidirectional
    
    def _build_lih_ansatz(self, qc: QuantumCircuit, params: np.ndarray):
        """
        Build hardware-efficient ansatz for LiH.
        
        Args:
            qc: Quantum circuit
            params: Variational parameters (should have length 12)
        """
        lih = self.qubit_map['vqe_lih']
        qubits = [
            lih['li_1s'], lih['li_2s'], lih['h_1s'],
            lih['bonding'], lih['antibonding'], lih['ansatz']
        ]
        
        # Initialize to Hartree-Fock state
        hf_state = self.molecule.get_hartree_fock_state()
        for i, bit in enumerate(hf_state):
            if bit == '1' and i < len(qubits):
                qc.x(qubits[i])
        
        # Layer 1: Single-qubit rotations
        param_idx = 0
        for qubit in qubits[:-1]:  # Exclude ansatz param qubit
            if param_idx < len(params):
                qc.ry(params[param_idx], qubit)
                param_idx += 1
        
        # Layer 2: Entanglement structure
        qc.cx(qubits[0], qubits[1])  # Li 1s - Li 2s
        qc.cx(qubits[1], qubits[2])  # Li 2s - H 1s
        qc.cx(qubits[2], qubits[3])  # H 1s - bonding
        qc.cx(qubits[3], qubits[4])  # bonding - antibonding
        
        # Layer 3: More rotations
        for qubit in qubits[:-1]:
            if param_idx < len(params):
                qc.rz(params[param_idx], qubit)
                param_idx += 1
    
    def _add_sii_monitoring(self, qc: QuantumCircuit):
        """Add SII monitoring of VQE ansatz."""
        qce = self.qubit_map['qce_control']
        lih = self.qubit_map['vqe_lih']
        
        # SII primary detector connected to VQE qubits
        vqe_qubits = [lih['li_1s'], lih['li_2s'], lih['h_1s']]
        
        for vqe_q in vqe_qubits:
            qc.cx(qce['sii_primary'], vqe_q)
        
        qc.h(qce['sii_primary'])
        
        # SII secondary with phase sensitivity
        qc.h(qce['sii_secondary'])
        for vqe_q in vqe_qubits:
            qc.cx(qce['sii_secondary'], vqe_q)
        qc.rz(np.pi/16, qce['sii_secondary'])
        for vqe_q in vqe_qubits:
            qc.cx(qce['sii_secondary'], vqe_q)
        qc.h(qce['sii_secondary'])
    
    def _add_measurements(self, qc: QuantumCircuit):
        """Add measurements to circuit."""
        qce = self.qubit_map['qce_control']
        rcd = self.qubit_map['rcd_5d']
        lih = self.qubit_map['vqe_lih']
        
        # QCE control measurements
        qc.measure(qce['sii_primary'], 0)
        qc.measure(qce['sii_secondary'], 1)
        qc.measure(qce['edi'], 2)
        qc.measure(qce['percss'], 3)
        
        # RCD status
        qc.measure(rcd['controller'], 4)
        qc.measure(rcd['origin'], 5)
        
        # VQE measurements
        qc.measure(lih['li_1s'], 8)
        qc.measure(lih['li_2s'], 9)
        qc.measure(lih['h_1s'], 10)
        qc.measure(lih['bonding'], 11)
        qc.measure(lih['antibonding'], 12)
        qc.measure(lih['ansatz'], 13)
    
    def run_vqe(self, max_iterations: int = 100, 
                shots: int = None,
                backend: Optional[any] = None) -> Dict:
        """
        Run VQE optimization.
        
        Args:
            max_iterations: Maximum VQE iterations
            shots: Shots per iteration (default from config)
            backend: Qiskit backend (default: Aer simulator)
        
        Returns:
            Dict with optimization results
        """
        if shots is None:
            shots = SHOT_CONFIG['vqe_iteration']
        
        if backend is None:
            backend = AerSimulator(method='statevector')
        
        # Initialize parameters
        num_params = 12  # For our LiH ansatz
        params = self.molecule.get_initial_parameters(num_params)
        
        print(f"\nStarting VQE optimization ({self.mode} mode)")
        print(f"Max iterations: {max_iterations}, Shots/iter: {shots}")
        print("-" * 60)
        
        best_energy = float('inf')
        best_params = params.copy()
        
        for iteration in range(max_iterations):
            # Build circuit
            if self.mode == 'baseline':
                qc = self.build_baseline_circuit(params)
            else:
                qc = self.build_qce_enhanced_circuit(params, iteration)
            
            # Execute
            job = backend.run(qc, shots=shots)
            result = job.result()
            counts = result.get_counts()
            
            # Compute energy
            energy = compute_energy_from_counts(counts, self.hamiltonian)
            
            # Extract SII value if in QCE mode
            sii_value = 0.0
            reset_triggered = False
            eta = 0.0
            delta_S = 0.0
            dt_eff = 1.0
            
            if self.mode == 'qce_enhanced':
                sii_value = self._extract_sii_from_counts(counts)
                
                # 3. REE Feedback (Effective time-step scaling)
                # η(R) is computed from FSE based on noise perturbation
                eta = self.fse.compute_eta(sii_value)
                dt_eff = self.ree.evolve_step(eta, dt=1.0)
                
                # 4. REF Entropy Monitoring
                # Instead of huge density matrices, compute entropy directly from probabilities
                probs = np.array(list(counts.values())) / shots
                S_t = -np.sum(probs * np.log(probs + 1e-15))
                
                if self.rho_0 is None:
                    self.rho_0 = S_t # Store initial entropy as baseline
                
                delta_S = S_t - self.rho_0
                threshold_exceeded = delta_S > 0.5
                
                # 5. Dynamic Reset Trigger using PERCSS
                # Calculate fidelity to anchor (simplified proxy for demo)
                fidelity = 1.0 - (delta_S * 0.1)
                should_reset, reason = self.percss.should_reset(sii_value, fidelity, iteration)
                
                if should_reset:
                    print(f"!!! PERCSS TRIGGER: {reason}")
                    reset_triggered = True
                    self.percss.record_reset(iteration, reason)
                    
                # 6. SMO Cost Calculation
                # Stability = 1 - SII
                cost = self.smo.calculate_cost(energy, stability=(1.0 - sii_value))
            else:
                cost = energy

            # Track iteration
            self.vqe_tracker.record_iteration(
                iteration, energy, params, 
                sii=sii_value, 
                fse_eta=(eta if self.mode == 'qce_enhanced' else 0.0),
                ree=(dt_eff if self.mode == 'qce_enhanced' else 1.0),
                ref=(delta_S if self.mode == 'qce_enhanced' else 0.0),
                percss_trigger=reset_triggered,
                rcd_cycle=self.rcd_builder.reset_count
            )
            
            # Update best
            if energy < best_energy:
                best_energy = energy
                best_params = params.copy()
            
            # Print progress
            if iteration % 10 == 0 or iteration < 5:
                print(f"Iter {iteration:3d}: E = {energy:10.6f} Ha  Cost: {cost:10.6f}  SII: {sii_value:.4f}")
            
            # 7. Feedback-Injected Parameter Update
            # Use eta from FSE as a step-size modifier
            feedback_step = 1.0 / (1.0 + eta) if self.mode == 'qce_enhanced' else 1.0
            
            # Simple parameter update (gradient-free)
            gradient = np.random.randn(num_params) * 0.1
            params = params - (0.01 * feedback_step * gradient)
            
            if reset_triggered:
                # Perturb parameters more significantly on reset to escape local minima
                params += np.random.normal(0, 0.2, num_params)
        
        print("-" * 60)
        
        # Final results
        mol_check = self.molecule.check_convergence(best_energy)
        
        results = {
            'final_energy': best_energy,
            'final_params': best_params,
            'iterations': iteration + 1,
            'convergence': mol_check,
            'tracker': self.vqe_tracker,
            'mode': self.mode
        }
        
        print(f"\nFinal Results:")
        print(f"  Energy: {best_energy:.6f} Ha")
        print(f"  Reference: {self.molecule.REFERENCE_ENERGY:.6f} Ha")
        print(f"  Status: {mol_check['status']}")
        print(f"  {mol_check['message']}")
        
        return results
    
    def _extract_sii_from_counts(self, counts: Dict[str, int]) -> float:
        """Extract SII value from measurement counts (simplified)."""
        # In full implementation, would decode from classical bits 0,1
        # and compute actual SII integral
        # For now, return simplified metric
        total = sum(counts.values())
        # Count how many times SII qubits are in |1⟩ state
        sii_ones = 0
        for bitstring, count in counts.items():
            if len(bitstring) > 1:
                if bitstring[0] == '1' or bitstring[1] == '1':
                    sii_ones += count
        
        return sii_ones / total if total > 0 else 0.0


# Standalone test function
def test_poc_circuit():
    """Quick test of POC circuit."""
    print("="  * 60)
    print("22-QUBIT POC CIRCUIT TEST")
    print("=" * 60)
    
    # Test baseline mode
    print("\n### BASELINE MODE (MO4 only) ###")
    poc_baseline = POC22Qubit(mode='baseline')
    results_baseline = poc_baseline.run_vqe(max_iterations=50, shots=1024)
    
    # Test QCE-enhanced mode
    print("\n### QCE-ENHANCED MODE ###")
    poc_qce = POC22Qubit(mode='qce_enhanced')
    results_qce = poc_qce.run_vqe(max_iterations=50, shots=1024)
    
    # Compare
    print("\n" + "=" * 60)
    print("COMPARISON")
    print("=" * 60)
    print(f"Baseline:     {results_baseline['final_energy']:.6f} Ha in {results_baseline['iterations']} iterations")
    print(f"QCE-Enhanced: {results_qce['final_energy']:.6f} Ha in {results_qce['iterations']} iterations")
    
    improvement = ((results_baseline['final_energy'] - results_qce['final_energy']) 
                   / abs(results_baseline['final_energy'])) * 100
    iter_reduction = ((results_baseline['iterations'] - results_qce['iterations'])
                     / results_baseline['iterations']) * 100
    
    print(f"\nEnergy improvement: {improvement:+.2f}%")
    print(f"Iteration reduction: {iter_reduction:+.2f}%")
    
    return results_baseline, results_qce


if __name__ == '__main__':
    test_poc_circuit()
