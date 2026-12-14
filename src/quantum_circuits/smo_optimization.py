
import numpy as np

class SMO_Optimizer:
    """
    SMO (Stability Marriage Optimization) Implementation.
    
    Goal: Balance Energy minimization with Stability.
    Logic: Cost = E_val + alpha * (1 / Stability_Index)
    """
    
    def __init__(self, alpha: float = 0.1):
        self.alpha = alpha
    
    def calculate_cost(self, energy_expectation: float, stability_index: float) -> float:
        """
        Calculates the weighted cost function.
        
        Args:
            energy_expectation (float): The expectation value <H> from VQE.
            stability_index (float): A metric of state stability (e.g., 1 - SII).
                                     Must be > 0 to avoid division by zero.
        
        Returns:
            float: Content-aware cost value for the optimizer.
        """
        # Avoid division by zero
        safe_stability = max(stability_index, 1e-6)
        
        # If stability is high (e.g. 1.0), the penalty is alpha * 1.
        # If stability is low (e.g. 0.1), the penalty is alpha * 10 (high cost).
        stability_penalty = 1.0 / safe_stability
        
        total_cost = energy_expectation + (self.alpha * stability_penalty)
        return total_cost

