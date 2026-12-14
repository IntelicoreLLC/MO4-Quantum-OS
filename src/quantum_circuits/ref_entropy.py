
import numpy as np
from qiskit.quantum_info import DensityMatrix, entropy
from qiskit import QuantumCircuit

class REF_Entropy:
    """
    REF (Reconciliation Entropy Flow) Implementation.
    
    Goal: Monitor health by tracking Von Neumann entropy.
    Logic: delta_S = S(rho_t) - S(rho_0)
    Trigger: If delta_S > Threshold, trigger PERCSS reset.
    """

    def __init__(self, threshold: float = 0.5):
        self.threshold = threshold
        self.initial_entropy = 0.0
        self.current_entropy = 0.0

    def calculate_entropy(self, state_vector_or_density_matrix):
        """
        Calculates Von Neumann entropy S = -Tr(rho ln rho).
        """
        # If we have a statevector (pure state), entropy is 0. 
        # REF is most useful when we have access to the density matrix (simulation)
        # or when we are looking at subsystem entropy (entanglement entropy).
        
        # For a full density matrix:
        try:
            val = entropy(state_vector_or_density_matrix)
            return val
        except Exception as e:
            # Fallback if calculation fails or pure state is passed unexpectedly
            return 0.0

    def update_flow(self, current_state):
        """
        Updates the entropy flow tracking.
        Returns True if PERCSS reset is recommended.
        """
        s_t = self.calculate_entropy(current_state)
        self.current_entropy = s_t
        
        delta_S = s_t - self.initial_entropy
        
        if delta_S > self.threshold:
            return True, delta_S  # Trigger Reset, value
        return False, delta_S
    
    def set_reference_state(self, initial_state):
        """
        Sets the S(rho_0) baseline.
        """
        self.initial_entropy = self.calculate_entropy(initial_state)

