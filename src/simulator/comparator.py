import json
import csv
import numpy as np
from src.simulator.metrics_engine import MO4_MetricsEngine

class HardwareComparator:
    """
    Compares the 25-qubit local simulation against real 127-qubit IBM Sherbrooke data.
    Truncates the 127-qubit hardware bitstrings down to the active 25 logical qubits.
    """
    def __init__(self, hardware_json_path=None, hardware_csv_path=None):
        self.hardware_counts = {}
        self.metrics_engine = MO4_MetricsEngine(num_qubits=25)
        
        if hardware_json_path:
            self._load_json(hardware_json_path)
        elif hardware_csv_path:
            self._load_csv(hardware_csv_path)

    def _load_json(self, path):
        try:
            with open(path, 'r') as f:
                data = json.load(f)
                # Parse depending on the Qiskit result format
                # Often it's data['results'][0]['data']['counts']
                if 'results' in data and len(data['results']) > 0:
                    raw_counts = data['results'][0]['data']['counts']
                    self.hardware_counts = self._truncate_127_to_25(raw_counts)
        except Exception as e:
            print(f"Error loading JSON: {e}")

    def _load_csv(self, path):
        # Fallback to CSV if structured differently
        try:
            with open(path, 'r') as f:
                reader = csv.reader(f)
                next(reader) # skip header
                raw_counts = {}
                for row in reader:
                    # Assuming format: bitstring, count
                    if len(row) >= 2:
                        raw_counts[row[0].strip()] = int(float(row[1]))
                self.hardware_counts = self._truncate_127_to_25(raw_counts)
        except Exception as e:
            print(f"Error loading CSV: {e}")

    def _truncate_127_to_25(self, raw_counts):
        """
        Takes 127-bit strings and maps the relevant indices to our 25-bit subspace.
        Mapping logic (heuristically mapping lowest 25 indices or specific regions).
        For now, we map the first 25 hardware qubits to the simulator's 25.
        """
        truncated = {}
        for bitstring, count in raw_counts.items():
            # Qiskit bitstrings are often hex (0x...) or binary.
            if bitstring.startswith('0x'):
                b_str = bin(int(bitstring, 16))[2:].zfill(127)
            else:
                b_str = bitstring.zfill(127)
                
            # Extract the relevant 25 bits (assuming right-most are 0-24)
            b_25 = b_str[-25:]
            truncated[b_25] = truncated.get(b_25, 0) + count
        return truncated

    def compare(self, sim_counts, total_shots=10240):
        """
        Returns a comparison report between simulation and hardware.
        """
        if not self.hardware_counts:
            return {"error": "Hardware counts not loaded."}
            
        sim_metrics = self.metrics_engine.process_all_metrics(sim_counts, total_shots)
        hw_metrics = self.metrics_engine.process_all_metrics(self.hardware_counts, total_shots)
        
        # Calculate statistical overlap (fidelity approximation via Bhattacharyya distance)
        bc = 0
        for bitstring, s_count in sim_counts.items():
            h_count = self.hardware_counts.get(bitstring, 0)
            p_s = s_count / total_shots
            p_h = h_count / total_shots
            bc += np.sqrt(p_s * p_h)
        
        report = {
            "Fidelity_Overlap": bc,
            "Simulation_Metrics": sim_metrics,
            "Hardware_Metrics": hw_metrics,
            "SII_Gap": abs(sim_metrics['SII'] - hw_metrics['SII']),
            "EDI_Gap": abs(sim_metrics['EDI'] - hw_metrics['EDI'])
        }
        return report

if __name__ == "__main__":
    comp = HardwareComparator()
    print("Comparator ready.")
