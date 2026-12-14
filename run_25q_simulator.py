import os
from src.simulator.core import MO4_Simulator_Core
from src.simulator.comparator import HardwareComparator

def run_simulations(shots=10240, dt_resolution=0.05, total_steps=50, run_qiskit=True, run_cirq=True):
    print("==================================================")
    print(" Magnum Opus 4.0 - 25-Qubit Simulator Engine")
    print("==================================================")
    
    # Run 1: Ideal / High Coherence Model
    config_ideal = {
        "qubits": 25,
        "shots": shots,
        "noise_model": "None", 
        "backend": "aer_simulator" 
    }
    
    # Run 2: Mock Sherbrooke Noise Model
    config_noisy = {
        "qubits": 25,
        "shots": shots,
        "noise_model": "IBM_Sherbrooke_Mock", 
        "backend": "aer_simulator" 
    }
    
    if run_qiskit:
        print("\n--- [Run 1] Qiskit Evolution (Ideal Model) ---")
        sim_ideal_q = MO4_Simulator_Core(config_ideal)
        sim_ideal_q.run_time_evolution(
            dt=dt_resolution, steps=total_steps, output_prefix="mo4_qiskit_ideal"
        )
        del sim_ideal_q
        
        print("\n--- [Run 2] Qiskit Evolution (Sherbrooke Noise Model) ---")
        sim_noisy_q = MO4_Simulator_Core(config_noisy)
        sim_noisy_q.run_time_evolution(
            dt=dt_resolution, steps=total_steps, output_prefix="mo4_qiskit_sherbrooke"
        )
        del sim_noisy_q
        
    if run_cirq:
        print("\n--- [Run 3] Google Cirq Evolution (Ideal Model) ---")
        try:
            from src.simulator.cirq_core import MO4_Cirq_Core
            sim_ideal_c = MO4_Cirq_Core(config_ideal)
            sim_ideal_c.run_time_evolution(
                dt=dt_resolution, steps=total_steps, output_prefix="mo4_cirq_ideal"
            )
            del sim_ideal_c
            
            print("\n--- [Run 4] Google Cirq Evolution (Sherbrooke Noise Model) ---")
            sim_noisy_c = MO4_Cirq_Core(config_noisy)
            sim_noisy_c.run_time_evolution(
                dt=dt_resolution, steps=total_steps, output_prefix="mo4_cirq_sherbrooke"
            )
            del sim_noisy_c
        except ImportError:
            print("[!] Cirq is not installed. To run the hypothesis cross-validation, run: pip install cirq")

    print("\n--- Hardware Comparison ---")
    csv_path = r"data\raw\Magnum Opus 4.0 -10240 shots sherbrooke\job_d0zqmjtn2txg008jan5g_results_c.csv"
    
    if os.path.exists(csv_path):
        print(f"Loading real Sherbrooke hardware data from: {csv_path}")
        comparator = HardwareComparator(hardware_csv_path=csv_path)
        
        print("\n[!] Time evolution CSV logs generated successfully.")
    else:
        print(f"\n[!] Hardware CSV not found at {csv_path}. Skipping comparison.")

    print("\n==================================================")
    print(" Simulation Completed Successfully.")
    print("==================================================")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="MO4 25-Qubit Simulator")
    parser.add_argument("--shots", type=int, default=10240)
    parser.add_argument("--dt", type=float, default=0.05)
    parser.add_argument("--steps", type=int, default=50)
    parser.add_argument("--no-qiskit", action="store_true")
    parser.add_argument("--no-cirq", action="store_true")
    
    args = parser.parse_args()
    run_simulations(
        shots=args.shots, 
        dt_resolution=args.dt, 
        total_steps=args.steps,
        run_qiskit=not args.no_qiskit,
        run_cirq=not args.no_cirq
    )
