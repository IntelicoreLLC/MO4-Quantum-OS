import numpy as np

class StateSpaceExplorer:
    """
    Analyzes the 25-qubit statevector to understand amplitude distributions
    and map the dominant 5D tesseractic states.
    """
    def __init__(self, num_qubits=25):
        self.num_qubits = num_qubits
        self.dim = 2**num_qubits
        
    def get_dominant_states(self, statevector, top_n=10):
        """
        Finds the basis states with the highest probability mass.
        statevector: a 1D numpy array of length 2^25
        """
        if len(statevector) != self.dim:
            raise ValueError(f"Statevector size {len(statevector)} does not match {self.num_qubits} qubits.")
            
        probabilities = np.abs(statevector)**2
        # Get indices of top_n probabilities
        top_indices = np.argsort(probabilities)[-top_n:][::-1]
        
        dominant_states = []
        for idx in top_indices:
            binary_repr = format(idx, f'0{self.num_qubits}b')
            dominant_states.append({
                "state": binary_repr,
                "probability": probabilities[idx],
                "amplitude": statevector[idx]
            })
            
        return dominant_states

    def map_tesseractic_coherence(self, statevector):
        """
        Calculates the marginal probability of the 5D core structure (qubits 15-24).
        Helps evaluate if the Tesseractic structure maintains coherence.
        """
        probabilities = np.abs(statevector)**2
        
        # We want to trace out qubits 0-14 and look at the distribution of 15-24
        # For simplicity in this heuristic, we sum probabilities grouped by the 5D bits.
        tesseractic_dist = {}
        for idx in range(len(probabilities)):
            if probabilities[idx] > 1e-6: # Optimization to skip near-zero states
                binary_repr = format(idx, f'0{self.num_qubits}b')
                tess_region = binary_repr[::-1][15:25] # Qubits 15-24
                tesseractic_dist[tess_region] = tesseractic_dist.get(tess_region, 0) + probabilities[idx]
                
        # Sort by mass
        sorted_tess = sorted(tesseractic_dist.items(), key=lambda item: item[1], reverse=True)
        return sorted_tess[:5] # Return top 5 tesseractic substates

if __name__ == "__main__":
    explorer = StateSpaceExplorer(5) # Testing with 5 qubits locally
    dummy_sv = np.zeros(2**5)
    dummy_sv[0] = np.sqrt(0.7)
    dummy_sv[3] = np.sqrt(0.3)
    print(explorer.get_dominant_states(dummy_sv, 2))
