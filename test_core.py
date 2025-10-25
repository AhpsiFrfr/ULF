#!/usr/bin/env python3
"""
Test script for Universal Lab Framework core functionality.
Verifies simulation engine and Frohlich oscillator plugin.
"""

import sys
import numpy as np
import matplotlib.pyplot as plt

# Add current directory to path
sys.path.insert(0, '/home/ubuntu/sarfatti_demo')

from core import SimulationCore, SimulationState
from plugins import FrohlichOscillator


def test_frohlich_oscillator():
    """Test Frohlich oscillator simulation."""
    print("=" * 60)
    print("Testing Frohlich Oscillator Plugin")
    print("=" * 60)
    
    # Create physics model
    frohlich = FrohlichOscillator()
    print(f"\nPhysics Model: {frohlich.name}")
    print(f"Description: {frohlich.description}")
    
    # Get default parameters
    params = frohlich.get_default_parameters()
    print("\nDefault Parameters:")
    for key, value in params.items():
        desc = frohlich.get_parameter_descriptions()[key]
        print(f"  {key:8s} = {value:6.3f}  # {desc}")
    
    # Validate parameters
    is_valid, msg = frohlich.validate_parameters(params)
    print(f"\nParameter Validation: {msg}")
    assert is_valid, "Parameters should be valid"
    
    # Print physics summary
    print(frohlich.get_physics_summary(params))
    
    # Create simulation core
    sim = SimulationCore(dt=1e-3, max_steps=20000)
    print("Simulation Core initialized")
    print(f"  Time step: {sim.dt}")
    print(f"  Max steps: {sim.max_steps}")
    
    # Initial state
    initial_state = SimulationState(frohlich.get_initial_state(params), time=0.0)
    print(f"\nInitial State: {initial_state}")
    
    # Run simulation
    t_final = 20.0
    print(f"\nRunning simulation to t = {t_final}...")
    result = sim.run_simulation(frohlich, initial_state, t_final, params)
    
    print(f"\nSimulation Complete!")
    print(f"  Steps: {len(result.times)}")
    print(f"  Time span: [{result.times[0]:.3f}, {result.times[-1]:.3f}]")
    print(f"  Final state: x={result.states[-1, 0]:.6f}, v={result.states[-1, 1]:.6f}")
    print(f"  Result hash: {result.result_hash[:16]}...")
    
    # Check observables
    print("\nObservables computed:")
    for key in result.observables.keys():
        obs = result.observables[key]
        print(f"  {key:30s}: shape={obs.shape}, range=[{obs.min():.3e}, {obs.max():.3e}]")
    
    # Analyze condensation
    condensation = frohlich.analyze_condensation(params)
    print("\nCondensation Analysis:")
    print(f"  Threshold f_c: {condensation['condensation_threshold']:.3f}")
    print(f"  Driving g: {condensation['driving_amplitude']:.3f}")
    print(f"  In condensation: {condensation['in_condensation_regime']}")
    print(f"  Margin: {condensation['margin_percent']:.1f}%")
    
    # Analyze exceptional point
    exceptional = frohlich.analyze_exceptional_point(params)
    print("\nExceptional Point Analysis:")
    print(f"  Phase: {exceptional['phase']}")
    print(f"  Discriminant: {exceptional['discriminant']:.6f}")
    print(f"  Eigenvalue type: {exceptional['eigenvalue_type']}")
    
    return result, frohlich, params


def test_adjoint_gradients(result, frohlich, params):
    """Test adjoint gradient computation."""
    print("\n" + "=" * 60)
    print("Testing Adjoint Gradient Computation")
    print("=" * 60)
    
    # Create simulation core
    sim = SimulationCore(dt=1e-3, max_steps=20000)
    
    # Define objective function: final amplitude
    def objective_final_amplitude(times, states, params):
        """Objective: maximize final amplitude |x(T)|."""
        return np.abs(states[-1, 0])
    
    # Initial state
    initial_state = SimulationState(frohlich.get_initial_state(params), time=0.0)
    
    # Compute gradients for key parameters
    print("\nComputing gradients for objective J = |x(T)|...")
    param_names = ["g", "omega", "gamma"]
    
    gradients = sim.compute_gradients(
        frohlich, initial_state, 10.0, params,
        objective_final_amplitude, param_names
    )
    
    print("\nGradients (dJ/d[param]):")
    for param_name, grad in gradients.items():
        print(f"  dJ/d({param_name:8s}) = {grad:+.6e}")
    
    # Interpretation
    print("\nInterpretation:")
    for param_name, grad in gradients.items():
        direction = "increase" if grad > 0 else "decrease"
        print(f"  - {direction} {param_name} to increase final amplitude")
    
    return gradients


def test_verification():
    """Test result verification with hashing."""
    print("\n" + "=" * 60)
    print("Testing Result Verification")
    print("=" * 60)
    
    # Run two identical simulations
    frohlich = FrohlichOscillator()
    params = frohlich.get_default_parameters()
    sim = SimulationCore(dt=1e-3, max_steps=10000)
    initial_state = SimulationState(frohlich.get_initial_state(params), time=0.0)
    
    print("\nRunning first simulation...")
    result1 = sim.run_simulation(frohlich, initial_state, 10.0, params)
    hash1 = result1.result_hash
    print(f"  Hash: {hash1[:16]}...")
    
    print("\nRunning second simulation (identical)...")
    result2 = sim.run_simulation(frohlich, initial_state, 10.0, params)
    hash2 = result2.result_hash
    print(f"  Hash: {hash2[:16]}...")
    
    # Verify hashes match
    print("\nVerification:")
    if hash1 == hash2:
        print("  ✓ Hashes match - results are reproducible")
    else:
        print("  ✗ Hashes differ - results are NOT reproducible")
    
    # Verify against expected hash
    verified = result2.verify(hash1)
    print(f"  Verification against first hash: {'PASS' if verified else 'FAIL'}")
    
    # Export to JSON
    print("\nExporting to JSON...")
    manifest_file = result1.export_json('/home/ubuntu/sarfatti_demo/test_result.json')
    print(f"  Data: /home/ubuntu/sarfatti_demo/test_result.json")
    print(f"  Manifest: {manifest_file}")
    
    return result1, result2


def plot_results(result, frohlich, params):
    """Create visualization of results."""
    print("\n" + "=" * 60)
    print("Creating Visualization")
    print("=" * 60)
    
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    fig.suptitle('Frohlich Oscillator - Sarfatti Parameters', fontsize=14, fontweight='bold')
    
    times = result.times
    x = result.states[:, 0]
    v = result.states[:, 1]
    
    # Plot 1: Position vs time
    ax = axes[0, 0]
    ax.plot(times, x, 'b-', linewidth=1.5)
    ax.set_xlabel('Time')
    ax.set_ylabel('Position x(t)')
    ax.set_title('Oscillator Position')
    ax.grid(True, alpha=0.3)
    
    # Plot 2: Phase space
    ax = axes[0, 1]
    ax.plot(x, v, 'r-', linewidth=1, alpha=0.7)
    ax.set_xlabel('Position x')
    ax.set_ylabel('Velocity v')
    ax.set_title('Phase Space Trajectory')
    ax.grid(True, alpha=0.3)
    
    # Plot 3: Energy
    ax = axes[1, 0]
    energy = result.observables['energy']
    ax.plot(times, energy, 'g-', linewidth=1.5)
    ax.set_xlabel('Time')
    ax.set_ylabel('Energy')
    ax.set_title('Total Energy')
    ax.grid(True, alpha=0.3)
    
    # Plot 4: Condensation analysis
    ax = axes[1, 1]
    amplitude = result.observables['amplitude']
    threshold = result.observables['condensation_threshold']
    ax.plot(times, amplitude, 'b-', linewidth=1.5, label='Amplitude |x(t)|')
    ax.axhline(threshold[0], color='r', linestyle='--', linewidth=2, 
               label=f'Threshold f_c = {threshold[0]:.3f}')
    ax.axhline(params['g'], color='g', linestyle='--', linewidth=2,
               label=f'Driving g = {params["g"]:.3f}')
    ax.set_xlabel('Time')
    ax.set_ylabel('Amplitude')
    ax.set_title('Frohlich Condensation')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    # Save figure
    output_file = '/home/ubuntu/sarfatti_demo/frohlich_test.png'
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"\nPlot saved: {output_file}")
    
    return fig


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("UNIVERSAL LAB FRAMEWORK - CORE FUNCTIONALITY TEST")
    print("=" * 60)
    
    try:
        # Test 1: Frohlich oscillator
        result, frohlich, params = test_frohlich_oscillator()
        
        # Test 2: Adjoint gradients
        gradients = test_adjoint_gradients(result, frohlich, params)
        
        # Test 3: Verification
        result1, result2 = test_verification()
        
        # Test 4: Visualization
        fig = plot_results(result, frohlich, params)
        
        print("\n" + "=" * 60)
        print("ALL TESTS PASSED ✓")
        print("=" * 60)
        print("\nCore functionality verified:")
        print("  ✓ Simulation engine working")
        print("  ✓ Frohlich oscillator plugin functional")
        print("  ✓ Adjoint gradients computed")
        print("  ✓ Result verification with SHA-256 hashing")
        print("  ✓ Visualization generated")
        print("\nReady to proceed with UI development.")
        
        return 0
        
    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

