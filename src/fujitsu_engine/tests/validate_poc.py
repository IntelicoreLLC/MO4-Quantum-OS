"""
POC Validation Script
Fujitsu Quantum Simulator Challenge

Runs a comprehensive comparison between:
1. Baseline MO4 (5D RCD only)
2. QCE-Enhanced (5D RCD + SII/FSE/PERCSS)

Validates:
- Energy convergence for LiH
- Iteration count reduction
- SII decoherence detection
- Structural integrity
"""

import sys
import os
import json
import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt

# Add parent directory to path to import local modules
current_dir = Path(__file__).parent
project_root = current_dir.parent.parent
sys.path.append(str(project_root / "02_code"))

from vqe_implementation.poc_22qubit import POC22Qubit
from vqe_implementation.molecules import LiHMolecule

def run_validation():
    print("=" * 80)
    print("FUJITSU CHALLENGE - LOCAL POC VALIDATION")
    print("=" * 80)
    
    # Configuration
    MAX_ITERS = 50
    SHOTS = 1024  # Lower shots for faster validation
    TOLERANCE = 0.05 # 5% energy error tolerance
    
    results = {}
    
    # ---------------------------------------------------------
    # 1. Run Baseline (MO4 Only)
    # ---------------------------------------------------------
    print("\n[1/2] Running Baseline MO4 Circuit...")
    try:
        poc_baseline = POC22Qubit(mode='baseline')
        res_baseline = poc_baseline.run_vqe(max_iterations=MAX_ITERS, shots=SHOTS)
        results['baseline'] = res_baseline
        print("[OK] Baseline run complete")
    except Exception as e:
        print(f"[ERROR] Baseline run failed: {e}")
        import traceback
        traceback.print_exc()
        return

    # ---------------------------------------------------------
    # 2. Run QCE-Enhanced (MO4 + QCE)
    # ---------------------------------------------------------
    print("\n[2/2] Running QCE-Enhanced Circuit...")
    try:
        poc_qce = POC22Qubit(mode='qce_enhanced')
        res_qce = poc_qce.run_vqe(max_iterations=MAX_ITERS, shots=SHOTS)
        results['qce'] = res_qce
        print("[OK] QCE-Enhanced run complete")
    except Exception as e:
        print(f"[ERROR] QCE-Enhanced run failed: {e}")
        import traceback
        traceback.print_exc()
        return

    # ---------------------------------------------------------
    # 3. Comparative Analysis
    # ---------------------------------------------------------
    print("\n" + "=" * 80)
    print("COMPARATIVE ANALYSIS REPORT")
    print("=" * 80)
    
    # Energy Comparison
    e_base = results['baseline']['final_energy']
    e_qce = results['qce']['final_energy']
    e_ref = LiHMolecule.REFERENCE_ENERGY
    
    print(f"\n1. ENERGY CONVERGENCE (Target: {e_ref:.4f} Ha)")
    print(f"   Baseline:     {e_base:.4f} Ha (Error: {abs(e_base-e_ref)/abs(e_ref)*100:.2f}%)")
    print(f"   QCE-Enhanced: {e_qce:.4f} Ha (Error: {abs(e_qce-e_ref)/abs(e_ref)*100:.2f}%)")
    
    if abs(e_qce-e_ref) < abs(e_base-e_ref):
        print("   [+] QCE improved accuracy")
    else:
        print("   [-] QCE did not improve accuracy (expected for ideal simulator w/o noise)")

    # Efficiency Comparison
    i_base = results['baseline']['iterations']
    i_qce = results['qce']['iterations']
    
    print(f"\n2. EFFICIENCY")
    print(f"   Baseline:     {i_base} iterations")
    print(f"   QCE-Enhanced: {i_qce} iterations")
    
    if i_qce < i_base:
        imp = (i_base - i_qce) / i_base * 100
        print(f"   [+] QCE reduced iterations by {imp:.1f}%")
    else:
        print("   [=] Iteration count similar")

    print(f"   Avg SII Value: {avg_sii:.4f}")
    print(f"   Max SII Value: {max_sii:.4f}")
    
    print(f"   Avg REE Damping: {np.mean(ree_values):.4f}")
    print(f"   Max REF Entropy: {np.max(ref_values):.4f}")
    
    # PERCSS / RCD Analysis
    percss_total = sum(results['qce']['tracker'].percss_triggers)
    rcd_cycles = results['qce']['tracker'].rcd_cycles[-1]
    print(f"   PERCSS Reset Events: {percss_total}")
    print(f"   Total RCD Cycles: {rcd_cycles}")
    
    if max_sii < 0.1:
        print("   [OK] System Nominal (Low decoherence in simulator)")
    elif max_sii < 0.5:
        print("   [WARN] Drift Detected")
    else:
        print("   [ALERT] High Decoherence")

    # ---------------------------------------------------------
    # 4. Generate Report
    # ---------------------------------------------------------
    report_path = project_root / "04_results" / "validation_report.json"
    os.makedirs(report_path.parent, exist_ok=True)
    
    report_data = {
        "baseline": {
            "energy": e_base,
            "iterations": i_base,
            "params": results['baseline']['final_params'].tolist()
        },
        "qce": {
            "energy": e_qce,
            "iterations": i_qce,
            "sii_stats": {
                "avg": avg_sii,
                "max": max_sii
            },
            "ree_stats": {
                "avg": np.mean(ree_values),
                "min": np.min(ree_values)
            },
            "ref_stats": {
                "avg": np.mean(ref_values),
                "max": np.max(ref_values)
            },
            "percss_stats": {
                "total_resets": int(percss_total)
            },
            "rcd_stats": {
                "total_cycles": int(rcd_cycles)
            }
        },
        "metrics": {
            "energy_improvement": e_base - e_qce,
            "iteration_reduction": i_base - i_qce
        }
    }
    
    with open(report_path, 'w') as f:
        json.dump(report_data, f, indent=2)
    
    print(f"\n[FILE] Saved validation report to {report_path}")

if __name__ == "__main__":
    run_validation()
