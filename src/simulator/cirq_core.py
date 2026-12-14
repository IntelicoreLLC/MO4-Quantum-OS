import csv
import json
import numpy as np
import cirq
from src.simulator.cirq_mapper import MO4_CirqMapper
from src.simulator.metrics_engine import MO4_MetricsEngine

class MO4_Cirq_Core:
    """
    Central orchestrator for the 25-qubit MO4 Simulator using Google Cirq.
    Identical time-evolution feedback loop to the Qiskit version.
    """
    def __init__(self, config=None):
        self.default_config = {
            "qubits": 25,
            "shots": 10240,
            "noise_model": "None"
        }
        self.config = config if config else self.default_config
        self.simulator = cirq.Simulator()
        self.mapper = MO4_CirqMapper()
        self.metrics = MO4_MetricsEngine(num_qubits=25)

    def _apply_noise(self, circuit):
        """Simple mock noise for Cirq to match Qiskit behavior."""
        if self.config["noise_model"] == "None":
            return circuit
            
        noisy_circuit = cirq.Circuit()
        for moment in circuit:
            noisy_circuit.append(moment)
            # Add simple depolarizing noise after each moment to mock Sherbrooke
            noisy_circuit.append(cirq.depolarize(0.005).on_each(*moment.qubits))
        return noisy_circuit

    def run_time_evolution(self, dt=0.05, steps=50, output_prefix="mo4_cirq_simulation"):
        print(f"Starting Cirq Time Evolution: dt={dt}, steps={steps}, Noise: {self.config['noise_model']}")
        
        time_series_data = []
        base_circuit, qubits = self.mapper.build_25_qubit_circuit()
        
        current_feedback_phase = 0.0
        ref_threshold_trigger = False

        for step in range(steps):
            current_time = step * dt
            step_circuit = base_circuit.copy()
            
            # Apply dynamic time-evolution phase to 5D core (qubits 15-24)
            for q_idx in range(15, 25):
                effective_angle = (current_time * np.pi) - current_feedback_phase
                step_circuit.append(cirq.rz(effective_angle)(qubits[q_idx]))

            # Emergency dampening
            if ref_threshold_trigger:
                for q_idx in range(11, 15):
                    step_circuit.append(cirq.rx(np.pi/8)(qubits[q_idx]))

            # Create noisy version if configured
            run_circuit = self._apply_noise(step_circuit)
            
            # Add measurements
            run_circuit.append(cirq.measure(*qubits, key='m'))
            
            # Run simulation
            result = self.simulator.run(run_circuit, repetitions=self.config['shots'])
            measurements = result.measurements['m']
            
            # Convert Cirq measurements to Qiskit-style counts for the metrics engine
            counts = {}
            for row in measurements:
                # Convert to binary string
                b_str = "".join(str(int(bit)) for bit in row)
                counts[b_str] = counts.get(b_str, 0) + 1
                
            step_metrics = self.metrics.process_all_metrics(counts, self.config['shots'])
            
            sii = step_metrics['SII']
            edi = step_metrics['EDI']
            current_feedback_phase = (sii * 0.5 * np.pi) + (edi * 0.2 * np.pi)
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

        # Write CSV
        csv_file = f"{output_prefix}.csv"
        with open(csv_file, mode='w', newline='') as file:
            writer = csv.DictWriter(file, fieldnames=["Step", "Time", "SII_Value", "EDI_Value", "REF_Entropy", "Feedback_Applied"])
            writer.writeheader()
            for row in time_series_data:
                writer.writerow(row)
                
        # --- Final State Exploration ---
        final_circuit = base_circuit.copy()
        for q_idx in range(15, 25):
            final_circuit.append(cirq.rz((steps * dt * np.pi) - current_feedback_phase)(qubits[q_idx]))
            
        sv_result = self.simulator.simulate(final_circuit)
        statevector = np.array(sv_result.final_state_vector)
        
        try:
            from src.simulator.state_explorer import StateSpaceExplorer
            explorer = StateSpaceExplorer(25)
            
            dom_states = explorer.get_dominant_states(statevector, top_n=10)
            clean_dom_states = [{"state": s["state"], "probability": float(s["probability"])} for s in dom_states]
            
            tess_coh = explorer.map_tesseractic_coherence(statevector)
            clean_tess = [{"tesseractic_substate": t[0], "marginal_probability": float(t[1])} for t in tess_coh]
            
            exploration_data = {
                "top_dominant_states": clean_dom_states,
                "tesseractic_coherence": clean_tess
            }
            
            json_file = f"{output_prefix}_state_exploration.json"
            with open(json_file, 'w') as jf:
                json.dump(exploration_data, jf, indent=4)
                
            print(f"Cirq Time evolution complete. Metrics saved to {csv_file}")
            print(f"Cirq State Exploration saved to {json_file}")
        except Exception as e:
            print(f"Cirq Time evolution complete. (State exploration skipped: {e})")
            
        return time_series_data
