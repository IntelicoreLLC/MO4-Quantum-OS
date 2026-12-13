"""
VQE Energy Evaluator - Measurement Counts to Energy Expectation
Creator: Michael Andrew Bettag / InteliCore LLC

Critical component for VQE: Converts quantum measurement outcomes
to energy expectation values for molecular Hamiltonians.
"""

import numpy as np
from typing import Dict, List, Tuple, Optional
from collections import defaultdict


# =============================================================================
# VQE OPTIMIZER CONFIGURATION
# =============================================================================

OPTIMIZER_CONFIG = {
    'primary': 'COBYLA',      # Gradient-free, stable for VQE
    'fallback': 'SPSA',       # Simultaneous Perturbation Stochastic Approximation
    'max_iterations': 200,
    'tolerance': 1e-6,
    'learning_rate': 0.01,     # For SPSA
    'perturbation': 0.1        # For SPSA
}

# VQE Parameter Initialization Strategy
INIT_STRATEGY = 'hartree_fock'  # Options: 'zeros', 'random', 'hartree_fock'

# Shot Budget for Different Test Phases
SHOT_CONFIG = {
    'unit_test': 1024,
    'integration_test': 4096,
    'vqe_iteration': 8192,      # For statistical significance
    'final_validation': 10240,  # Match IBM Brisbane baseline
    'production': 20480         # For competition runs
}


# =============================================================================
# PAULI STRING UTILITIES
# =============================================================================

def pauli_to_matrix(pauli_string: str) -> np.ndarray:
    """
    Convert Pauli string to matrix representation.
    
    Args:
        pauli_string: String like 'IXYZ' (I=identity, X/Y/Z=Pauli matrices)
    
    Returns:
        2^n x 2^n complex matrix
    """
    # Pauli matrices
    I = np.array([[1, 0], [0, 1]], dtype=complex)
    X = np.array([[0, 1], [1, 0]], dtype=complex)
    Y = np.array([[0, -1j], [1j, 0]], dtype=complex)
    Z = np.array([[1, 0], [0, -1]], dtype=complex)
    
    pauli_map = {'I': I, 'X': X, 'Y': Y, 'Z': Z}
    
    # Start with first Pauli
    if len(pauli_string) == 0:
        return np.array([[1]])
    
    result = pauli_map[pauli_string[0]]
    
    # Kronecker product for remaining Paulis
    for p in pauli_string[1:]:
        result = np.kron(result, pauli_map[p])
    
    return result


def bitstring_to_state_vector(bitstring: str) -> np.ndarray:
    """
    Convert measurement bitstring to state vector.
    
    Args:
        bitstring: Binary string like '0101'
    
    Returns:
        State vector with 1 at index corresponding to bitstring
    """
    n = len(bitstring)
    state = np.zeros(2**n, dtype=complex)
    index = int(bitstring, 2)  # Convert binary to int
    state[index] = 1.0
    return state


# =============================================================================
# ENERGY COMPUTATION
# =============================================================================

def compute_pauli_expectation(counts: Dict[str, int], pauli_string: str,
                             qubit_indices: Optional[List[int]] = None) -> float:
    """
    Compute expectation value of a Pauli string from measurement counts.
    
    Args:
        counts: Dict of {bitstring: count} from quantum measurements
        pauli_string: Pauli operator string (e.g., 'XZYI')
        qubit_indices: Optional list of qubit positions for the Pauli string
    
    Returns:
        Expectation value <ψ|P|ψ>
    """
    total_shots = sum(counts.values())
    
    if total_shots == 0:
        return 0.0
    
    expectation = 0.0
    
    for bitstring, count in counts.items():
        # Compute eigenvalue for this measurement outcome
        eigenvalue = 1.0
        
        for i, pauli in enumerate(pauli_string):
            if pauli == 'I':
                continue  # Identity has eigenvalue +1 always
            
            # Determine which qubit to look at
            qubit_idx = qubit_indices[i] if qubit_indices else i
            
            if qubit_idx >= len(bitstring):
                continue
            
            bit = int(bitstring[qubit_idx])
            
            if pauli == 'Z':
                # Z: eigenvalue is (-1)^bit
                eigenvalue *= (-1)**bit
            elif pauli == 'X' or pauli == 'Y':
                # X and Y require basis transformation
                # For now, simplified: this requires X/Y basis measurements
                # Full implementation needs basis rotation circuits
                pass
        
        # Weight by probability
        prob = count / total_shots
        expectation += prob * eigenvalue
    
    return expectation


def compute_energy_from_counts(counts: Dict[str, int], 
                               hamiltonian: List[Tuple[float, str]]) -> float:
    """
    Compute energy expectation value from measurement counts.
    
    Hamiltonian is represented as list of (coefficient, pauli_string) pairs.
    E.g., H = 0.5*ZZ + 0.3*XI - 0.1*YY
    
    Args:
        counts: Measurement outcomes {bitstring: count}
        hamiltonian: List of (coeff, pauli_string) tuples
    
    Returns:
        Total energy <ψ|H|ψ>
    """
    energy = 0.0
    
    for coeff, pauli_string in hamiltonian:
        pauli_exp = compute_pauli_expectation(counts, pauli_string)
        energy += coeff * pauli_exp
    
    return energy


def compute_energy_with_uncertainty(counts: Dict[str, int],
                                   hamiltonian: List[Tuple[float, str]],
                                   num_shots: int) -> Tuple[float, float]:
    """
    Compute energy with statistical uncertainty estimate.
    
    Args:
        counts: Measurement outcomes
        hamiltonian: Hamiltonian terms
        num_shots: Total number of shots
    
    Returns:
        (energy, standard_error)
    """
    energy = compute_energy_from_counts(counts, hamiltonian)
    
    # Estimate variance from shot noise
    # σ² ≈ Σᵢ cᵢ² / num_shots (simplified)
    variance = 0.0
    for coeff, pauli_string in hamiltonian:
        variance += coeff**2
    
    variance /= num_shots
    standard_error = np.sqrt(variance)
    
    return energy, standard_error


# =============================================================================
# PARAMETER INITIALIZATION
# =============================================================================

def initialize_vqe_parameters(num_params: int, strategy: str = INIT_STRATEGY,
                             molecule_info: Optional[Dict] = None) -> np.ndarray:
    """
    Initialize VQE variational parameters.
    
    Args:
        num_params: Number of parameters in ansatz
        strategy: Initialization strategy
        molecule_info: Optional molecular information for Hartree-Fock init
    
    Returns:
        Array of initial parameters
    """
    if strategy == 'zeros':
        return np.zeros(num_params)
    
    elif strategy == 'random':
        # Random initialization in [0, 2π]
        return np.random.uniform(0, 2*np.pi, num_params)
    
    elif strategy == 'hartree_fock':
        # Start from Hartree-Fock approximation
        # Simplified: small perturbations around zero
        if molecule_info and 'hf_parameters' in molecule_info:
            return molecule_info['hf_parameters']
        else:
            # Fallback to small random perturbations
            return np.random.uniform(-0.1, 0.1, num_params)
    
    else:
        raise ValueError(f"Unknown initialization strategy: {strategy}")


# =============================================================================
# GRADIENT ESTIMATION (for optimizers)
# =============================================================================

def compute_gradient_estimate(params: np.ndarray, 
                             energy_function: callable,
                             epsilon: float = 0.01) -> np.ndarray:
    """
    Estimate gradient using finite differences (for gradient-free optimizers).
    
    Args:
        params: Current parameters
        energy_function: Function params -> energy
        epsilon: Perturbation size
    
    Returns:
        Estimated gradient vector
    """
    gradient = np.zeros_like(params)
    
    for i in range(len(params)):
        params_plus = params.copy()
        params_minus = params.copy()
        
        params_plus[i] += epsilon
        params_minus[i] -= epsilon
        
        energy_plus = energy_function(params_plus)
        energy_minus = energy_function(params_minus)
        
        gradient[i] = (energy_plus - energy_minus) / (2 * epsilon)
    
    return gradient


def compute_parameter_shift_gradient(params: np.ndarray,
                                    circuit_builder: callable,
                                    hamiltonian: List[Tuple[float, str]],
                                    backend: any,
                                    shots: int = 8192) -> np.ndarray:
    """
    Compute gradient using parameter shift rule (exact for quantum circuits).
    
    For gate R(θᵢ), gradient is:
    ∂<H>/∂θᵢ = [<H>θᵢ₊π/2 - <H>θᵢ₋π/2] / 2
    
    Args:
        params: Current parameters
        circuit_builder: Function params -> QuantumCircuit
        hamiltonian: Hamiltonian to evaluate
        backend: Quantum backend for execution
        shots: Number of measurement shots
    
    Returns:
        Exact gradient vector
    """
    gradient = np.zeros_like(params)
    shift = np.pi / 2
    
    for i in range(len(params)):
        # Shift parameter by +π/2
        params_plus = params.copy()
        params_plus[i] += shift
        circuit_plus = circuit_builder(params_plus)
        counts_plus = backend.run(circuit_plus, shots=shots).result().get_counts()
        energy_plus = compute_energy_from_counts(counts_plus, hamiltonian)
        
        # Shift parameter by -π/2
        params_minus = params.copy()
        params_minus[i] -= shift
        circuit_minus = circuit_builder(params_minus)
        counts_minus = backend.run(circuit_minus, shots=shots).result().get_counts()
        energy_minus = compute_energy_from_counts(counts_minus, hamiltonian)
        
        # Parameter shift rule
        gradient[i] = (energy_plus - energy_minus) / 2
    
    return gradient


# =============================================================================
# VQE ITERATION TRACKING
# =============================================================================

class VQETracker:
    """Track VQE optimization progress."""
    
    def __init__(self):
        """Initialize tracker."""
        self.iterations = []
        self.energies = []
        self.parameters = []
        self.sii_values = []
        self.fse_feedbacks = []
        self.ree_values = []
        self.ref_values = []
        self.percss_triggers = []
        self.rcd_cycles = []
    
    def record_iteration(self, iteration: int, energy: float, 
                        params: np.ndarray, sii: Optional[float] = None,
                        fse_eta: Optional[float] = None,
                        ree: Optional[float] = None,
                        ref: Optional[float] = None,
                        percss_trigger: bool = False,
                        rcd_cycle: int = 0):
        """
        Record VQE iteration data.
        
        Args:
            iteration: Iteration number
            energy: Computed energy
            params: Parameter values
            sii: Optional SII value
            fse_eta: Optional FSE feedback strength
            ree: Optional REE evolution value
            ref: Optional REF entropy value
            percss_trigger: Whether a PERCSS reset was triggered
            rcd_cycle: Current RCD cycle count
        """
        self.iterations.append(iteration)
        self.energies.append(energy)
        self.parameters.append(params.copy())
        self.sii_values.append(sii if sii is not None else 0.0)
        self.fse_feedbacks.append(fse_eta if fse_eta is not None else 0.0)
        self.ree_values.append(ree if ree is not None else 0.0)
        self.ref_values.append(ref if ref is not None else 0.0)
        self.percss_triggers.append(1 if percss_trigger else 0)
        self.rcd_cycles.append(rcd_cycle)
    
    def get_convergence_data(self) -> Dict:
        """
        Get convergence analysis data.
        
        Returns:
            Dict with convergence metrics
        """
        if len(self.energies) < 2:
            return {'converged': False}
        
        # Compute energy change rate
        recent_window = min(10, len(self.energies))
        recent_energies = self.energies[-recent_window:]
        energy_std = np.std(recent_energies)
        
        # Check convergence
        converged = energy_std < OPTIMIZER_CONFIG['tolerance']
        
        return {
            'converged': converged,
            'final_energy': self.energies[-1],
            'energy_std': energy_std,
            'num_iterations': len(self.iterations),
            'best_energy': min(self.energies),
            'best_iteration': self.energies.index(min(self.energies))
        }
