"""
IBM Brisbane Data Parser - MO4 Baseline Analysis
Creator: Michael Andrew Bettag / InteliCore LLC

Parses IBM Brisbane hardware measurement data for MO4 baseline comparison.
Handles hex-encoded bitstring format from IBM Quantum Platform.
"""

import json
import numpy as np
from typing import Dict, List, Tuple, Optional
from collections import Counter
from pathlib import Path


def decode_ibm_hex(hex_string: str, num_bits: int = 32) -> str:
    """
    Convert IBM hex sample to binary bitstring.
    
    Args:
        hex_string: Hex string like "0xf100a523"
        num_bits: Number of bits to extract
    
    Returns:
        Binary string like "01101010..."
    """
    # Remove '0x' prefix if present
    if hex_string.startswith('0x'):
        hex_string = hex_string[2:]
    
    # Convert to integer
    value = int(hex_string, 16)
    
    # Convert to binary string (pad to num_bits)
    binary = bin(value)[2:].zfill(num_bits)
    
    # Reverse for qubit ordering (LSB first convention)
    return binary[::-1]


def load_brisbane_data(info_json_path: str, 
                      result_json_path: str) -> Dict:
    """
    Load IBM Brisbane MO4 validation data from JSON files.
    
    Args:
        info_json_path: Path to job info JSON
        result_json_path: Path to result JSON with measurements
    
    Returns:
        Dict with job info and parsed measurement data
    """
    # Load job info
    with open(info_json_path, 'r') as f:
        job_info = json.load(f)
    
    # Load results
    with open(result_json_path, 'r') as f:
        job_results = json.load(f)
    
    # Extract measurement samples
    samples_hex = job_results['results'][0]['data']['c']['samples']
    num_bits = 32  # From MO4 QASM
    
    # Decode all hex samples to binary
    samples_binary = [decode_ibm_hex(hex_str, num_bits) for hex_str in samples_hex]
    
    # Count occurrences
    counts = Counter(samples_binary)
    
    return {
        'job_id': job_info['id'],
        'backend': job_info['backend'],
        'shots': len(samples_hex),
        'runtime': job_info.get('runtime', 'N/A'),
        'created': job_info['created'],
        'counts': dict(counts),
        'samples_hex': samples_hex[:100],  # Store first 100 for reference
        'num_bits': num_bits
    }


def extract_measurement_distribution(counts: Dict[str, int]) -> Dict:
    """
    Analyze measurement outcome distribution.
    
    Args:
        counts: Dict of {bitstring: count}
    
    Returns:
        Dict with distribution statistics
    """
    total_shots = sum(counts.values())
    num_unique_states = len(counts)
    
    # Convert to probabilities
    probabilities = {state: count/total_shots for state, count in counts.items()}
    
    # Entropy (Shannon)
    entropy = -sum(p * np.log2(p) for p in probabilities.values() if p > 0)
    
    # Max probability state
    max_state = max(counts.items(), key=lambda x: x[1])
    
    # Top 10 states
    top_states = sorted(counts.items(), key=lambda x: x[1], reverse=True)[:10]
    
    return {
        'total_shots': total_shots,
        'unique_states': num_unique_states,
        'entropy': entropy,
        'max_probability_state': max_state[0],
        'max_probability': max_state[1] / total_shots,
        'top_10_states': [(state, count/total_shots) for state, count in top_states]
    }


def compute_baseline_statistics(measurements: Dict) -> Dict:
    """
    Compute comprehensive statistics for baseline comparison.
    
    Args:
        measurements: Dict from load_brisbane_data
    
    Returns:
        Dict with statistical metrics
    """
    counts = measurements['counts']
    distribution = extract_measurement_distribution(counts)
    
    # Bitstring analysis
    bitstrings = list(counts.keys())
    num_bits = measurements['num_bits']
    
    # Hamming weight distribution
    hamming_weights = []
    for bitstring in bitstrings:
        weight = bitstring.count('1')
        hamming_weights.extend([weight] * counts[bitstring])
    
    avg_hamming = np.mean(hamming_weights)
    std_hamming = np.std(hamming_weights)
    
    # Qubit-wise marginal probabilities
    qubit_marginals = []
    total_shots = sum(counts.values())
    for qubit_idx in range(num_bits):
        ones_count = sum(counts[bs] for bs in bitstrings if bs[qubit_idx] == '1')
        qubit_marginals.append(ones_count / total_shots)
    
    return {
        'distribution': distribution,
        'hamming_weight_mean': avg_hamming,
        'hamming_weight_std': std_hamming,
        'qubit_marginals': qubit_marginals,
        'backend': measurements['backend'],
        'shots': measurements['shots'],
        'job_id': measurements['job_id']
    }


def compare_to_baseline(new_results: Dict[str, int],
                       baseline_stats: Dict,
                       metric: str = 'kl_divergence') -> float:
    """
    Compare new measurement results to IBM Brisbane baseline.
    
    Args:
        new_results: Dict of {bitstring: count} from new run
        baseline_stats: Baseline statistics from compute_baseline_statistics
        metric: Comparison metric ('kl_divergence', 'hellinger', 'total_variation')
    
    Returns:
        Distance metric (lower = more similar)
    """
    # Get baseline distribution
    baseline_dist = baseline_stats['distribution']
    baseline_probs = {state: prob for state, prob in baseline_dist['top_10_states']}
    
    # Normalize new results
    total_new = sum(new_results.values())
    new_probs = {state: count/total_new for state, count in new_results.items()}
    
    # Get all states
    all_states = set(baseline_probs.keys()) | set(new_probs.keys())
    
    if metric == 'kl_divergence':
        # Kullback-Leibler divergence: KL(P||Q) = Σ P(x) log(P(x)/Q(x))
        kl = 0.0
        epsilon = 1e-10  # Avoid log(0)
        for state in all_states:
            p = new_probs.get(state, epsilon)
            q = baseline_probs.get(state, epsilon)
            kl += p * np.log(p / q)
        return kl
    
    elif metric == 'hellinger':
        # Hellinger distance: H(P,Q) = sqrt(1/2 * Σ(sqrt(P) - sqrt(Q))^2)
        h_sq = 0.0
        for state in all_states:
            p = new_probs.get(state, 0)
            q = baseline_probs.get(state, 0)
            h_sq += (np.sqrt(p) - np.sqrt(q))**2
        return np.sqrt(h_sq / 2)
    
    elif metric == 'total_variation':
        # Total variation distance: TV(P,Q) = 1/2 * Σ|P(x) - Q(x)|
        tv = 0.0
        for state in all_states:
            p = new_probs.get(state, 0)
            q = baseline_probs.get(state, 0)
            tv += abs(p - q)
        return tv / 2
    
    else:
        raise ValueError(f"Unknown metric: {metric}")


def load_all_shot_counts(mo4_data_dir: str) -> Dict[str, Dict]:
    """
    Load all available shot count datasets by scanning directories.
    Handles case sensitivity (Shot/shot) and folder variations.
    
    Args:
        mo4_data_dir: Base directory containing MO4 data folders
    
    Returns:
        Dict mapping dataset_name -> parsed_data
    """
    all_data = {}
    base_path = Path(mo4_data_dir)
    
    # Common locations to check
    search_paths = [
        base_path,
        base_path / "data" / "raw",
        base_path / "MO4-Quantum-OS" / "data" / "raw",
        # Repo-relative fallback: <repo>/data/raw (portable, no local paths)
        Path(__file__).resolve().parents[3] / "data" / "raw",
    ]
    
    print(f"Searching for data in: {[str(p) for p in search_paths]}")
    
    found_files = []
    
    # 1. Find all potential info files
    for search_path in search_paths:
        if search_path.exists():
            # Recursive search for *info.json
            found_files.extend(list(search_path.rglob("*-info.json")))
            
    # Deduplicate files
    found_files = list(set(found_files))
    
    for info_file in found_files:
        try:
            # Look for corresponding result file
            # Naming convention: X-info.json -> X-result.json
            result_file = info_file.parent / info_file.name.replace("-info.json", "-result.json")
            
            if result_file.exists():
                # Parse the data
                data = load_brisbane_data(str(info_file), str(result_file))
                
                # Create a readable name
                folder_name = info_file.parent.name
                shots = data['shots']
                name = f"{shots} Shots ({folder_name})"
                
                all_data[name] = data
                print(f"✅ Loaded: {name}")
        except Exception as e:
            print(f"❌ Error loading {info_file}: {e}")
            
    if not all_data:
        print("⚠️ No datasets found! Checked common paths.")
        
    return all_data


def generate_comparison_report(baseline_stats: Dict, 
                              new_stats: Dict,
                              comparison_metrics: Dict) -> str:
    """
    Generate human-readable comparison report.
    
    Args:
        baseline_stats: Baseline statistics
        new_stats: New run statistics
        comparison_metrics: Dict of metric_name -> value
    
    Returns:
        Formatted report string
    """
    report = []
    report.append("=" * 60)
    report.append("IBM BRISBANE BASELINE COMPARISON REPORT")
    report.append("=" * 60)
    report.append("")
    
    report.append("BASELINE (IBM Brisbane MO4):")
    report.append(f"  Backend: {baseline_stats['backend']}")
    report.append(f"  Shots: {baseline_stats['shots']}")
    report.append(f"  Unique States: {baseline_stats['distribution']['unique_states']}")
    report.append(f"  Entropy: {baseline_stats['distribution']['entropy']:.3f} bits")
    report.append(f"  Avg Hamming Weight: {baseline_stats['hamming_weight_mean']:.2f}")
    report.append("")
    
    report.append("NEW RESULTS:")
    report.append(f"  Shots: {new_stats['shots']}")
    report.append(f"  Unique States: {new_stats['distribution']['unique_states']}")
    report.append(f"  Entropy: {new_stats['distribution']['entropy']:.3f} bits")
    report.append(f"  Avg Hamming Weight: {new_stats['hamming_weight_mean']:.2f}")
    report.append("")
    
    report.append("SIMILARITY METRICS:")
    for metric_name, value in comparison_metrics.items():
        report.append(f"  {metric_name}: {value:.4f}")
    report.append("")
    
    # Interpretation
    if 'kl_divergence' in comparison_metrics:
        kl = comparison_metrics['kl_divergence']
        if kl < 0.1:
            status = "EXCELLENT - Distributions very similar"
        elif kl < 0.5:
            status = "GOOD - Distributions reasonably similar"
        elif kl < 1.0:
            status = "MODERATE - Some divergence detected"
        else:
            status = "POOR - Significant distribution mismatch"
        report.append(f"Assessment: {status}")
    
    report.append("=" * 60)
    
    return "\n".join(report)
