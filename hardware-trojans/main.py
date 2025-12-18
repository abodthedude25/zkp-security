#!/usr/bin/env python3
"""
Hardware Trojan Analysis - Main Runner
======================================

Demonstrates hardware Trojan attacks and detection mechanisms
for ZKP accelerators.
"""

import argparse
import sys
import os
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))

from src.trojans import (
    MTUTrojanSimulator, TrojanConfig, TrojanType, TriggerType,
    TrojanDetector, TrojanResilientMTU, create_trojan_taxonomy, run_trojan_simulation
)
from src.visualizations import create_html_dashboard, create_comprehensive_trojan_figure


def demo_witness_exfiltration():
    """Demonstrate witness exfiltration Trojan."""
    print("\n" + "=" * 70)
    print("WITNESS EXFILTRATION TROJAN DEMO")
    print("=" * 70)
    
    config = TrojanConfig(
        trojan_type=TrojanType.WITNESS_EXFILTRATION,
        trigger_type=TriggerType.COUNTER_BASED,
        trigger_threshold=50,
        payload_intensity=1.0
    )
    
    mtu = MTUTrojanSimulator(config)
    
    witness = 0xDEADBEEF
    print(f"\n[+] Target witness: 0x{witness:08X}")
    print(f"[+] Trigger: After {config.trigger_threshold} operations")
    
    num_ops = 200
    print(f"[+] Running {num_ops} operations...")
    
    for i in range(num_ops):
        a = np.random.randint(0, 2**16)
        b = np.random.randint(0, 2**16)
        result, metadata = mtu.montgomery_multiply(a, b, witness)
    
    metrics = mtu.get_detection_metrics()
    exfiltrated = mtu.get_exfiltrated_data()
    
    print("\n" + "-" * 50)
    print("RESULTS")
    print("-" * 50)
    print(f"  Total operations:     {metrics['total_operations']}")
    print(f"  Trojan activations:   {metrics['trojan_activations']}")
    print(f"  Bits leaked:          {metrics['leaked_bits']}")
    print(f"  Avg power anomaly:    {metrics['avg_power_anomaly']:.6f}")
    
    if exfiltrated:
        recovered = int.from_bytes(exfiltrated, 'little')
        print(f"\n  Original witness:     0x{witness:08X}")
        print(f"  Exfiltrated data:     0x{recovered:08X}")
        print(f"  Match:                {'✓ YES' if recovered == (witness & 0xFFFFFFFF) else '✗ Partial'}")


def demo_proof_corruption():
    """Demonstrate proof corruption Trojan."""
    print("\n" + "=" * 70)
    print("PROOF CORRUPTION TROJAN DEMO")
    print("=" * 70)
    
    config = TrojanConfig(
        trojan_type=TrojanType.PROOF_CORRUPTION,
        trigger_type=TriggerType.ALWAYS_ON,
        payload_intensity=10.0
    )
    
    mtu = MTUTrojanSimulator(config)
    
    corrupted_count = 0
    total_ops = 1000
    
    print(f"\n[+] Running {total_ops} operations with corruption Trojan...")
    
    for i in range(total_ops):
        a = np.random.randint(0, 2**16)
        b = np.random.randint(0, 2**16)
        
        expected = (a * b) & 0xFFFFFFFF
        result, _ = mtu.montgomery_multiply(a, b)
        
        if result != expected:
            corrupted_count += 1
    
    metrics = mtu.get_detection_metrics()
    
    print("\n" + "-" * 50)
    print("RESULTS")
    print("-" * 50)
    print(f"  Total operations:     {total_ops}")
    print(f"  Corrupted outputs:    {corrupted_count}")
    print(f"  Corruption rate:      {corrupted_count/total_ops*100:.2f}%")
    print(f"  Total bits flipped:   {metrics['total_corrupted_bits']}")


def demo_detection_methods():
    """Demonstrate Trojan detection techniques."""
    print("\n" + "=" * 70)
    print("TROJAN DETECTION METHODS DEMO")
    print("=" * 70)
    
    config = TrojanConfig(
        trojan_type=TrojanType.WITNESS_EXFILTRATION,
        trigger_type=TriggerType.COUNTER_BASED,
        trigger_threshold=100,
        payload_intensity=0.5
    )
    
    infected_mtu = MTUTrojanSimulator(config)
    
    witness = 0x12345678
    num_ops = 500
    
    power_traces = []
    outputs = []
    inputs = []
    
    print(f"\n[+] Collecting {num_ops} traces from potentially infected device...")
    
    for _ in range(num_ops):
        a = np.random.randint(0, 2**16)
        b = np.random.randint(0, 2**16)
        
        result, metadata = infected_mtu.montgomery_multiply(a, b, witness)
        
        power_traces.append(metadata['power_anomaly'] + np.random.normal(0, 0.01))
        outputs.append(result)
        inputs.append((a, b))
    
    detector = TrojanDetector()
    
    baseline_power = list(np.random.normal(0, 0.01, 1000))
    baseline_timing = list(np.random.normal(1, 0.1, 1000))
    detector.establish_baseline(baseline_power, baseline_timing)
    
    print("[+] Running detection analysis...")
    
    power_result = detector.power_analysis_detection(power_traces)
    
    def reference_multiply(a, b):
        return (a * b) & 0xFFFFFFFF
    
    output_result = detector.output_validation(inputs, outputs, reference_multiply)
    bias_result = detector.statistical_bias_detection(outputs)
    
    print("\n" + "-" * 50)
    print("DETECTION RESULTS")
    print("-" * 50)
    
    print("\n  Power Analysis:")
    print(f"    Mean deviation:      {power_result['mean_deviation']:.6f}")
    print(f"    Anomaly detected:    {'✓ YES' if power_result['anomaly_detected'] else '✗ NO'}")
    print(f"    Confidence:          {power_result['confidence']*100:.1f}%")
    
    print("\n  Output Validation:")
    print(f"    Mismatches:          {output_result['mismatches']}/{output_result['total_tests']}")
    print(f"    Trojan detected:     {'✓ YES' if output_result['trojan_detected'] else '✗ NO'}")
    
    print("\n  Statistical Bias:")
    print(f"    Suspicious bits:     {bias_result['suspicious_bits']}")
    print(f"    Bias detected:       {'✓ YES' if bias_result['bias_detected'] else '✗ NO'}")


def demo_resilient_design():
    """Demonstrate Trojan-resilient MTU design."""
    print("\n" + "=" * 70)
    print("TROJAN-RESILIENT MTU DESIGN DEMO")
    print("=" * 70)
    
    resilient_mtu = TrojanResilientMTU(redundancy_level=3)
    
    num_ops = 1000
    disagreements = 0
    
    print(f"\n[+] Testing resilient design with {resilient_mtu.redundancy}x redundancy...")
    print(f"[+] Running {num_ops} operations...")
    
    for _ in range(num_ops):
        a = np.random.randint(0, 2**16)
        b = np.random.randint(0, 2**16)
        
        result, trojan_suspected = resilient_mtu.redundant_multiply(a, b)
        
        if trojan_suspected:
            disagreements += 1
    
    print("\n" + "-" * 50)
    print("RESULTS")
    print("-" * 50)
    print(f"  Total operations:     {num_ops}")
    print(f"  Disagreements:        {disagreements}")
    print(f"  False positive rate:  {disagreements/num_ops*100:.2f}%")
    print(f"  Alerts generated:     {len(resilient_mtu.alerts)}")


def main():
    parser = argparse.ArgumentParser(description='Hardware Trojan Analysis')
    parser.add_argument('--quick', action='store_true', help='Quick demo')
    parser.add_argument('--viz', action='store_true', help='Visualizations only')
    args = parser.parse_args()
    
    print("\n" + "=" * 70)
    print("   HARDWARE TROJAN ANALYSIS FOR ZKP ACCELERATORS")
    print("   Focus: MTU (Multifunction Tree Unit)")
    print("=" * 70)
    
    if args.viz:
        viz_dir = os.path.join(os.path.dirname(__file__), 'visualizations')
        create_html_dashboard(viz_dir)
        print(f"\nOpen {viz_dir}/dashboard.html in a browser")
        return
    
    demo_witness_exfiltration()
    
    if not args.quick:
        demo_proof_corruption()
        demo_detection_methods()
        demo_resilient_design()
    
    print("\n" + "=" * 70)
    print("GENERATING VISUALIZATIONS")
    print("=" * 70)
    
    viz_dir = os.path.join(os.path.dirname(__file__), 'visualizations')
    os.makedirs(viz_dir, exist_ok=True)
    
    try:
        create_html_dashboard(viz_dir)
        print(f"\n[+] Visualizations saved to: {viz_dir}/")
    except Exception as e:
        print(f"[!] Visualization error: {e}")
    
    print("\n" + "=" * 70)
    print("KEY FINDINGS")
    print("=" * 70)
    print("""
    TROJAN THREATS TO ZKP ACCELERATORS:
    
    1. Witness Exfiltration - Leaks secret witnesses through power side-channel
    2. Proof Corruption - Flips bits in proof outputs
    3. Denial of Service - Counter-based triggers cause system hang
    
    DETECTION RECOMMENDATIONS:
    - Power analysis during deployment testing
    - Redundant computation paths with voting
    - Statistical testing of outputs
    - Runtime monitoring for anomalies
    """)


if __name__ == "__main__":
    main()
