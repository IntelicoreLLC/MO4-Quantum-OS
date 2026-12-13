import json
import csv
import time
import numpy as np
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, depolarizing_error
from qiskit import transpile
from src.simulator.qasm_mapper import MO4_QasmMapper
from src.simulator.metrics_engine import MO4_MetricsEngine

class MO4_Simulator_Core:
    """
    Central orchestrator for the 25-qubit MO4 Simulator.
    Now supports Time-Evolution (Trotterized) simulation and unified lightweight CSV logging.
    """
    def __init__(self, config=None):
        self.default_config = {
            "qubits": 25,
            "shots": 10240,
            "noise_model": "None",
            "backend": "aer_simulator"
        }
        self.config = config if config else self.default_config
        self.backend = AerSimulator(method='statevector' if self.config['backend'] == 'aer_simulator_statevector' else 'automatic')
        self.mapper = MO4_QasmMapper()
        self.metrics = MO4_MetricsEngine(num_qubits=25)

    def _build_noise_model(self):
        """Constructs a Qiskit NoiseModel based on configuration."""
        if self.config["noise_model"] == "None":
            return None
            
        noise_model = NoiseModel()
        if self.config["noise_model"] == "IBM_Sherbrooke_Mock":
            # Heuristic mock of heavy Sherbrooke noise (Depolarizing)
            error_1q = depolarizing_error(0.001, 1)
            error_2q = depolarizing_error(0.01, 2)
            noise_model.add_all_qubit_quantum_error(error_1q, ['u1', 'u2', 'u3', 'h', 'rx', 'ry', 'rz'])
            noise_model.add_all_qubit_quantum_error(error_2q, ['cx'])
        elif self.config["noise_model"] == "High_Coherence_Mock":
            # Very low noise
            error_1q = depolarizing_error(0.0001, 1)
            error_2q = depolarizing_error(0.001, 2)
            noise_model.add_all_qubit_quantum_error(error_1q, ['u1', 'u2', 'u3', 'h', 'rx', 'ry', 'rz'])
            noise_model.add_all_qubit_quantum_error(error_2q, ['cx'])
            
        return noise_model

    def run_time_evolution(self, dt=0.05, steps=50, output_prefix="mo4_simulation"):
        """
        Executes a continuous time-stepped simulation.
        Outputs a highly compressed standard CSV file (usually <50 KB).
        """
        print(f"Starting Time Evolution: dt={dt}, steps={steps}, Noise: {self.config['noise_model']}")
        
        noise = self._build_noise_model()
        
        # We will store the timeline data here
        time_series_data = []

        # Base circuit mapped from QASM
        base_qc = self.mapper.build_25_qubit_circuit()
        base_qc.remove_final_measurements() # We will step through it

        # Dynamic Feedback State
        current_feedback_phase = 0.0
        ref_threshold_trigger = False

        # Simulation loop over time
        for step in range(steps):
            current_time = step * dt
            
            # Create a step-specific circuit
            step_qc = base_qc.copy()
            
            # Apply dynamic time-evolution phase to the 5D core (qubits 15-24)
            # Incorporating REE/PERCSS feedback to dynamically correct rotation
            for q_idx in range(15, 25):
                # The effective angle includes the forward time propagation MINUS the feedback correction
                effective_angle = (current_time * np.pi) - current_feedback_phase
                step_qc.rz(effective_angle, q_idx)

            # If REF triggered a massive entropy reset, we apply an emergency dampening
            if ref_threshold_trigger:
                for q_idx in range(11, 15): # PERCSS Bus reset
                    step_qc.rx(np.pi/8, q_idx)

            step_qc.measure_all()
            
            t_qc = transpile(step_qc, self.backend)
            # Run the 10,240 shots for this specific time step
            job = self.backend.run(t_qc, shots=self.config['shots'], noise_model=noise)
            result = job.result()
            counts = result.get_counts(t_qc)
            
            # Extract MO4 Algorithm Outputs for this specific dt timestep
            # By processing in memory, we save massive amounts of disk space
            step_metrics = self.metrics.process_all_metrics(counts, self.config['shots'])
            
            # --- Dynamic Feedback Loop Calculation (PERCSS / SMO / REE) ---
            # If SII (Decoherence) or EDI (Energy) is high, we generate a corrective phase 
            # to be applied to the next simulation step.
            sii = step_metrics['SII']
            edi = step_metrics['EDI']
            
            # SMO (Stability Marriage Optimization) heuristic adjustment
            current_feedback_phase = (sii * 0.5 * np.pi) + (edi * 0.2 * np.pi)
            
            # REF Entropy threshold check for emergency dampening next step
            ref_threshold_trigger = step_metrics['REF_Base_Entropy'] > 0.8
            
            time_series_data.append({
                "Step": step,
                "Time": round(current_time, 4),
                "SII_Value": round(sii, 6),
                "EDI_Value": round(edi, 6),
                "REF_Entropy": round(step_metrics['REF_Base_Entropy'], 6),
                "Feedback_Applied": round(current_feedback_phase, 6)
            })
            
            if step % 10 == 0:
                print(f"  Step {step}/{steps} (t={current_time:.2f}) -> SII: {sii:.4f}, EDI: {edi:.4f}, Feedback: {current_feedback_phase:.4f}")

        # Write to standard CSV
        csv_file = f"{output_prefix}.csv"
        with open(csv_file, mode='w', newline='') as file:
            writer = csv.DictWriter(file, fieldnames=["Step", "Time", "SII_Value", "EDI_Value", "REF_Entropy", "Feedback_Applied"])
            writer.writeheader()
            for row in time_series_data:
                writer.writerow(row)
                
        # --- Final State Exploration ---
        # We run the final circuit one last time WITHOUT measurements to get the pure, uncollapsed statevector
        final_qc = base_qc.copy()
        for q_idx in range(15, 25):
            final_qc.rz((steps * dt * np.pi) - current_feedback_phase, q_idx)
        
        final_qc.save_statevector()
        t_final = transpile(final_qc, self.backend)
        job_sv = self.backend.run(t_final)
        sv_result = job_sv.result()
        
        try:
            statevector = sv_result.get_statevector(t_final)
            from src.simulator.state_explorer import StateSpaceExplorer
            explorer = StateSpaceExplorer(25)
            
            # Convert complex numbers to float (probabilities) for JSON serialization
            dom_states = explorer.get_dominant_states(statevector.data, top_n=10)
            clean_dom_states = [{"state": s["state"], "probability": float(s["probability"])} for s in dom_states]
            
            tess_coh = explorer.map_tesseractic_coherence(statevector.data)
            clean_tess = [{"tesseractic_substate": t[0], "marginal_probability": float(t[1])} for t in tess_coh]
            
            exploration_data = {
                "top_dominant_states": clean_dom_states,
                "tesseractic_coherence": clean_tess
            }
            
            json_file = f"{output_prefix}_state_exploration.json"
            with open(json_file, 'w') as jf:
                import json
                json.dump(exploration_data, jf, indent=4)
                
            print(f"Time evolution complete. Metrics saved to {csv_file}")
            print(f"State Exploration saved to {json_file}")
        except Exception as e:
            print(f"Time evolution complete. Metrics saved to {csv_file}. (State exploration skipped: {e})")
            
        return time_series_data
