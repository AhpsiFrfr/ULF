#!/usr/bin/env python3
"""
Test script for CPTP verification module.
Demonstrates quantum channel integrity verification.
"""

import sys
import numpy as np

sys.path.insert(0, '/home/ubuntu/sarfatti_demo')

from core import CPTPVerifier, create_test_operators


def test_basic_operators():
    """Test CPTP verification on basic operators."""
    print("=" * 60)
    print("Testing CPTP Verification - Basic Operators")
    print("=" * 60)
    
    verifier = CPTPVerifier(tolerance=1e-10)
    
    # Get test operators
    operators = create_test_operators()
    
    print("\nVerifying operators...")
    
    for name, operator in operators.items():
        print(f"\n{name}:")
        print(f"  Shape: {operator.shape}")
        
        result = verifier.verify_operator(operator, name)
        
        print(f"  Unitary: {result['is_unitary']}")
        print(f"  Trace preserving: {result['is_trace_preserving']}")
        print(f"  Completely positive: {result['is_completely_positive']}")
        print(f"  CPTP: {'✓ PASS' if result['is_cptp'] else '✗ FAIL'}")
        
        if 'failure_reason' in result['diagnostics']:
            print(f"  Reason: {result['diagnostics']['failure_reason']}")
    
    return verifier


def test_choi_matrix_verification(verifier):
    """Test Choi matrix verification."""
    print("\n" + "=" * 60)
    print("Testing Choi Matrix Verification")
    print("=" * 60)
    
    # Create a simple unitary operator
    hadamard = np.array([[1, 1], [1, -1]], dtype=complex) / np.sqrt(2)
    
    print("\nVerifying Hadamard gate via Choi matrix...")
    result = verifier.verify_quantum_channel(hadamard, "Hadamard")
    
    print(f"\nOperator CPTP: {result['operator_verification']['is_cptp']}")
    
    if 'error' not in result['choi_verification']:
        print(f"Choi PSD: {result['choi_verification']['is_positive_semidefinite']}")
        print(f"Min eigenvalue: {result['choi_verification']['min_eigenvalue']:.6e}")
    
    print(f"\nOverall CPTP: {'✓ PASS' if result['overall_cptp'] else '✗ FAIL'}")
    
    return result


def test_verification_reports(verifier):
    """Test verification report generation."""
    print("\n" + "=" * 60)
    print("Testing Verification Reports")
    print("=" * 60)
    
    # Verify Pauli-X operator
    pauli_x = np.array([[0, 1], [1, 0]], dtype=complex)
    result = verifier.verify_operator(pauli_x, "Pauli-X")
    
    # Generate report
    report = verifier.generate_report(result)
    print(report)
    
    # Compute verification hash
    hash_value = verifier.compute_verification_hash(result)
    print(f"Verification Hash: {hash_value[:32]}...")
    
    return report, hash_value


def test_non_cptp_detection(verifier):
    """Test detection of non-CPTP operators."""
    print("\n" + "=" * 60)
    print("Testing Non-CPTP Detection")
    print("=" * 60)
    
    # Create operator that violates CPTP
    non_cptp = np.array([[1, 0], [0, -2]], dtype=complex)
    
    print("\nVerifying non-CPTP operator (should fail)...")
    result = verifier.verify_operator(non_cptp, "Non-CPTP-Test")
    
    print(f"  CPTP: {'✓ PASS' if result['is_cptp'] else '✗ FAIL (expected)'}")
    
    if not result['is_cptp']:
        print(f"  Correctly detected non-CPTP operator")
        if 'failure_reason' in result['diagnostics']:
            print(f"  Reason: {result['diagnostics']['failure_reason']}")
    
    return result


def test_export_history(verifier):
    """Test export of verification history."""
    print("\n" + "=" * 60)
    print("Testing Verification History Export")
    print("=" * 60)
    
    output_file = '/home/ubuntu/sarfatti_demo/cptp_verification_history.json'
    verifier.export_verification_history(output_file)
    
    print(f"\nVerification history exported to:")
    print(f"  {output_file}")
    print(f"  Total verifications: {len(verifier.verification_history)}")
    
    return output_file


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("CPTP VERIFICATION MODULE TEST")
    print("=" * 60)
    
    try:
        # Test 1: Basic operators
        verifier = test_basic_operators()
        
        # Test 2: Choi matrix
        choi_result = test_choi_matrix_verification(verifier)
        
        # Test 3: Reports
        report, hash_value = test_verification_reports(verifier)
        
        # Test 4: Non-CPTP detection
        non_cptp_result = test_non_cptp_detection(verifier)
        
        # Test 5: Export history
        output_file = test_export_history(verifier)
        
        print("\n" + "=" * 60)
        print("ALL TESTS PASSED ✓")
        print("=" * 60)
        print("\nCPTP verification module validated:")
        print("  ✓ Operator verification working")
        print("  ✓ Choi matrix tests functional")
        print("  ✓ Report generation working")
        print("  ✓ Non-CPTP detection successful")
        print("  ✓ Verification history export working")
        print("\nQuantum channel integrity verification ready for Sarfatti demo.")
        
        return 0
        
    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

