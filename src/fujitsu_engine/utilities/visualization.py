"""
Visualization Tools for Fujitsu Technical Report
Creator: Michael Andrew Bettag / InteliCore LLC

Generates publication-quality figures for competition technical report:
- VQE convergence curves
- SII detection trajectories  
- Dimensional state mapping
- Baseline comparison charts
"""

import matplotlib.pyplot as plt
import numpy as np
from typing import Dict, List, Optional, Tuple
import seaborn as sns
from pathlib import Path

# Set publication style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (10, 6)
plt.rcParams['font.size'] = 12
plt.rcParams['axes.labelsize'] = 14
plt.rcParams['legend.fontsize'] = 11


def plot_convergence_curve(iterations: List[int], 
                           energies: List[float],
                           reference_energy: Optional[float] = None,
                           title: str = "VQE Convergence",
                           save_path: Optional[str] = None) -> plt.Figure:
    """
    Plot VQE energy convergence trajectory.
    
    Args:
        iterations: Iteration numbers
        energies: Energy values
        reference_energy: Optional exact ground state energy
        title: Plot title
        save_path: Optional path to save figure
    
    Returns:
        Matplotlib figure object
    """
    fig, ax = plt.subplots(figsize=(12, 7))
    
    # Plot energy curve
    ax.plot(iterations, energies, 'b-',label='VQE Energy', linewidth=2)
    ax.scatter(iterations, energies, c='blue', s=30, alpha=0.6, zorder=5)
    
    # Plot reference energy if provided
    if reference_energy is not None:
        ax.axhline(y=reference_energy, color='r', linestyle='--', 
                   label=f'Reference: {reference_energy:.4f} Ha', linewidth=2)
        
        # Shade convergence region (±1% of reference)
        tolerance = abs(reference_energy * 0.01)
        ax.axhspan(reference_energy - tolerance, reference_energy + tolerance,
                   alpha=0.2, color='green', label='±1% Convergence Region')
    
    # Mark best energy
    best_idx = np.argmin(energies)
    ax.scatter([iterations[best_idx]], [energies[best_idx]], 
               c='red', s=200, marker='*', zorder=10,
               label=f'Best: {energies[best_idx]:.4f} Ha @ iter {iterations[best_idx]}')
    
    ax.set_xlabel('Iteration')
    ax.set_ylabel('Energy (Hartree)')
    ax.set_title(title, fontsize=16, fontweight='bold')
    ax.legend(loc='best')
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Saved convergence plot to {save_path}")
    
    return fig


def plot_sii_trajectory(iterations: List[int],
                       sii_values: List[float],
                       threshold: float = 0.5,
                       title: str = "SII Detection Trajectory",
                       save_path: Optional[str] = None) -> plt.Figure:
    """
    Plot SII decoherence detection over time.
    
    Args:
        iterations: Iteration numbers
        sii_values: SII measurements
        threshold: Warning threshold for SII
        title: Plot title
        save_path: Optional save path
    
    Returns:
        Matplotlib figure
    """
    fig, ax = plt.subplots(figsize=(12, 7))
    
    # Plot SII trajectory
    abs_sii = [abs(s) for s in sii_values]
    ax.plot(iterations, abs_sii, 'g-', label='|SII|', linewidth=2)
    ax.scatter(iterations, abs_sii, c='green', s=30, alpha=0.6, zorder=5)
    
    # Threshold line
    ax.axhline(y=threshold, color='r', linestyle='--',
               label=f'Warning Threshold: {threshold}', linewidth=2)
    
    # Shade regions
    max_sii = max(abs_sii) if abs_sii else 1.0
    ax.axhspan(0, 0.1, alpha=0.2, color='green', label='Nominal')
    ax.axhspan(0.1, threshold, alpha=0.2, color='yellow', label='Drift Detected')
    ax.axhspan(threshold, max_sii * 1.1, alpha=0.2, color='red', label='High Decoherence')
    
    ax.set_xlabel('Iteration')
    ax.set_ylabel('|SII| Value')
    ax.set_title(title, fontsize=16, fontweight='bold')
    ax.legend(loc='best')
    ax.grid(True, alpha=0.3)
    ax.set_ylim(0, max_sii * 1.1)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Saved SII trajectory to {save_path}")
    
    return fig


def plot_dimensional_state_map(reset_cycles: List[int],
                               energies: List[float],
                               sii_values: List[float],
                               title: str = "Dimensional Reset Cycle Analysis",
                               save_path: Optional[str] = None) -> plt.Figure:
    """
    Plot energy and SII across dimensional reset cycles.
    
    Visualizes the inverse mapping hypothesis: different dimensions
    sample different solution regions.
    
    Args:
        reset_cycles: Reset cycle numbers
        energies: Energy per cycle
        sii_values: SII per cycle
        title: Plot title
        save_path: Optional save path
    
    Returns:
        Matplotlib figure
    """
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10), sharex=True)
    
    # Energy plot
    ax1.plot(reset_cycles, energies, 'b-o', linewidth=2, markersize=8)
    ax1.set_ylabel('Energy (Hartree)', fontsize=14)
    ax1.set_title(title, fontsize=16, fontweight='bold')
    ax1.grid(True, alpha=0.3)
    
    # Mark best energy across all cycles
    best_idx = np.argmin(energies)
    ax1.scatter([reset_cycles[best_idx]], [energies[best_idx]],
                c='red', s=300, marker='*', zorder=10,
                label=f'Best: Cycle {reset_cycles[best_idx]}')
    ax1.legend()
    
    # SII plot
    abs_sii = [abs(s) for s in sii_values]
    ax2.plot(reset_cycles, abs_sii, 'g-o', linewidth=2, markersize=8)
    ax2.set_xlabel('Reset Cycle Number', fontsize=14)
    ax2.set_ylabel('|SII| Value', fontsize=14)
    ax2.grid(True, alpha=0.3)
    ax2.axhline(y=0.5, color='r', linestyle='--', alpha=0.5, label='Threshold')
    ax2.legend()
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Saved dimensional map to {save_path}")
    
    return fig


def plot_baseline_comparison(baseline_data: Dict,
                             qce_enhanced_data: Dict,
                             save_path: Optional[str] = None) -> plt.Figure:
    """
    Compare QCE-enhanced results to MO4 baseline.
    
    Args:
        baseline_data: Dict with 'iterations', 'energies', 'sii_values'
        qce_enhanced_data: Dict with same structure
        save_path: Optional save path
    
    Returns:
        Matplotlib figure
    """
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
    
    # Convergence comparison
    ax1.plot(baseline_data['iterations'], baseline_data['energies'],
             'b-', label='Baseline (MO4)', linewidth=2, alpha=0.7)
    ax1.plot(qce_enhanced_data['iterations'], qce_enhanced_data['energies'],
             'r-', label='QCE-Enhanced', linewidth=2, alpha=0.7)
    
    ax1.set_xlabel('Iteration')
    ax1.set_ylabel('Energy (Hartree)')
    ax1.set_title('VQE Convergence Comparison', fontsize=14, fontweight='bold')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # Final statistics comparison
    baseline_final = baseline_data['energies'][-1]
    qce_final = qce_enhanced_data['energies'][-1]
    baseline_iters = len(baseline_data['iterations'])
    qce_iters = len(qce_enhanced_data['iterations'])
    
    categories = ['Final Energy\n(Hartree)', 'Iterations to\nConvergence']
    baseline_vals = [baseline_final, baseline_iters]
    qce_vals = [qce_final, qce_iters]
    
    x = np.arange(len(categories))
    width = 0.35
    
    # Normalize for display
    display_baseline = [baseline_final * 10, baseline_iters]  # Scale energy for visibility
    display_qce = [qce_final * 10, qce_iters]
    
    ax2.bar(x - width/2, display_baseline, width, label='Baseline', alpha=0.7)
    ax2.bar(x + width/2, display_qce, width, label='QCE-Enhanced', alpha=0.7)
    
    ax2.set_ylabel('Value (normalized)')
    ax2.set_title('Performance Metrics', fontsize=14, fontweight='bold')
    ax2.set_xticks(x)
    ax2.set_xticklabels(categories)
    ax2.legend()
    ax2.grid(True, alpha=0.3, axis='y')
    
    # Add improvement text
    energy_improvement = ((baseline_final - qce_final) / abs(baseline_final)) * 100
    iter_improvement = ((baseline_iters - qce_iters) / baseline_iters) * 100
    
    textstr = f'Energy Improvement: {energy_improvement:+.2f}%\n'
    textstr += f'Iteration Reduction: {iter_improvement:+.2f}%'
    props = dict(boxstyle='round', facecolor='wheat', alpha=0.5)
    ax2.text(0.05, 0.95, textstr, transform=ax2.transAxes, fontsize=11,
             verticalalignment='top', bbox=props)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Saved comparison plot to {save_path}")
    
    return fig


def generate_report_package(output_dir: str,
                            vqe_data: Dict,
                            baseline_comparison: Optional[Dict] = None) -> List[str]:
    """
    Generate complete figure package for Fujitsu technical report.
    
    Args:
        output_dir: Directory to save figures
        vqe_data: Dict with VQE run data
        baseline_comparison: Optional baseline comparison data
    
    Returns:
        List of generated file paths
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    generated_files = []
    
    # Convergence plot
    conv_path = output_path / "vqe_convergence.png"
    plot_convergence_curve(
        vqe_data['iterations'],
        vqe_data['energies'],
        vqe_data.get('reference_energy'),
        save_path=str(conv_path)
    )
    generated_files.append(str(conv_path))
    plt.close()
    
    # SII trajectory
    if 'sii_values' in vqe_data:
        sii_path = output_path / "sii_trajectory.png"
        plot_sii_trajectory(
            vqe_data['iterations'],
            vqe_data['sii_values'],
            save_path=str(sii_path)
        )
        generated_files.append(str(sii_path))
        plt.close()
    
    # Dimensional reset analysis
    if 'reset_cycles' in vqe_data:
        dim_path = output_path / "dimensional_analysis.png"
        plot_dimensional_state_map(
            vqe_data['reset_cycles'],
            vqe_data['cycle_energies'],
            vqe_data['cycle_sii'],
            save_path=str(dim_path)
        )
        generated_files.append(str(dim_path))
        plt.close()
    
    # Baseline comparison
    if baseline_comparison:
        comp_path = output_path / "baseline_comparison.png"
        plot_baseline_comparison(
            baseline_comparison['baseline'],
            baseline_comparison['qce_enhanced'],
            save_path=str(comp_path)
        )
        generated_files.append(str(comp_path))
        plt.close()
    
    print(f"\nGenerated {len(generated_files)} figures in {output_dir}")
    for f in generated_files:
        print(f"  - {Path(f).name}")
    
    return generated_files
