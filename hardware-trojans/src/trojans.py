"""
Hardware Trojan Analysis for ZKP Accelerators
==============================================

This module simulates and analyzes hardware Trojans that could be
inserted into ZKP accelerators like the MTU during manufacturing.

Author: PhD Candidate
Target Advisors: Prof. Ramesh Karri (Hardware Security Expert), Prof. Siddharth Garg
"""

import numpy as np
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Callable
from enum import Enum
import random
from collections import Counter


class TrojanType(Enum):
    """Types of hardware Trojans targeting ZKP accelerators."""
    WITNESS_EXFILTRATION = "witness_leak"
    PROOF_CORRUPTION = "proof_corrupt"
    DENIAL_OF_SERVICE = "dos"
    BIAS_INJECTION = "bias"
    TRIGGER_BASED = "triggered"


class TriggerType(Enum):
    """Trojan trigger mechanisms."""
    ALWAYS_ON = "always"
    COUNTER_BASED = "counter"
    PATTERN_BASED = "pattern"
    TIME_BASED = "time"
    RARE_EVENT = "rare"


@dataclass
class TrojanConfig:
    """Configuration for a hardware Trojan."""
    trojan_type: TrojanType
    trigger_type: TriggerType
    trigger_threshold: int = 1000
    trigger_pattern: int = 0xDEADBEEF
    activation_probability: float = 1.0
    payload_intensity: float = 1.0
    stealth_level: float = 0.9


@dataclass
class TrojanActivity:
    """Record of Trojan activity."""
    timestamp: int
    trojan_type: TrojanType
    triggered: bool
    payload_executed: bool
    leaked_data: Optional[bytes] = None
    corrupted_bits: int = 0


class MTUTrojanSimulator:
    """
    Simulates an MTU with inserted hardware Trojans.
    """
    
    def __init__(self, config: TrojanConfig = None):
        self.config = config or TrojanConfig(
            trojan_type=TrojanType.WITNESS_EXFILTRATION,
            trigger_type=TriggerType.COUNTER_BASED
        )
        
        self.operation_count = 0
        self.trigger_armed = False
        self.activity_log: List[TrojanActivity] = []
        self.leaked_bits: List[int] = []
        self.power_anomalies: List[float] = []
    
    def check_trigger(self, input_data: int = 0) -> bool:
        """Check if Trojan trigger condition is met."""
        self.operation_count += 1
        
        if self.config.trigger_type == TriggerType.ALWAYS_ON:
            return True
        elif self.config.trigger_type == TriggerType.COUNTER_BASED:
            return self.operation_count >= self.config.trigger_threshold
        elif self.config.trigger_type == TriggerType.PATTERN_BASED:
            return input_data == self.config.trigger_pattern
        elif self.config.trigger_type == TriggerType.RARE_EVENT:
            return input_data == 0 or input_data == ((1 << 32) - 1)
        return False
    
    def execute_payload(self, witness: int, intermediate: int) -> Tuple[int, float]:
        """Execute Trojan payload."""
        power_anomaly = 0.0
        modified_output = intermediate
        
        if self.config.trojan_type == TrojanType.WITNESS_EXFILTRATION:
            leaked_bit = (witness >> (self.operation_count % 32)) & 1
            self.leaked_bits.append(leaked_bit)
            power_anomaly = leaked_bit * 0.1 * self.config.payload_intensity
            
        elif self.config.trojan_type == TrojanType.PROOF_CORRUPTION:
            if random.random() < 0.001 * self.config.payload_intensity:
                bit_to_flip = random.randint(0, 31)
                modified_output ^= (1 << bit_to_flip)
                
        elif self.config.trojan_type == TrojanType.DENIAL_OF_SERVICE:
            if random.random() < 0.0001 * self.config.payload_intensity:
                modified_output = 0
                
        elif self.config.trojan_type == TrojanType.BIAS_INJECTION:
            bias = int(self.config.payload_intensity)
            modified_output = (modified_output + bias) & 0xFFFFFFFF
        
        self.power_anomalies.append(power_anomaly)
        return modified_output, power_anomaly
    
    def montgomery_multiply(self, a: int, b: int, witness: int = 0) -> Tuple[int, Dict]:
        """Montgomery multiplication with potential Trojan activation."""
        result = (a * b) & 0xFFFFFFFF
        
        triggered = self.check_trigger(a ^ b)
        payload_executed = False
        power_anomaly = 0.0
        
        if triggered:
            self.trigger_armed = True
        
        if self.trigger_armed:
            result, power_anomaly = self.execute_payload(witness, result)
            payload_executed = True
        
        activity = TrojanActivity(
            timestamp=self.operation_count,
            trojan_type=self.config.trojan_type,
            triggered=triggered,
            payload_executed=payload_executed,
            corrupted_bits=bin(result ^ ((a * b) & 0xFFFFFFFF)).count('1')
        )
        self.activity_log.append(activity)
        
        return result, {
            "triggered": triggered,
            "payload_executed": payload_executed,
            "power_anomaly": power_anomaly
        }
    
    def get_exfiltrated_data(self) -> bytes:
        """Reconstruct exfiltrated witness from leaked bits."""
        if len(self.leaked_bits) < 32:
            return b''
        
        recovered = 0
        for i, bit in enumerate(self.leaked_bits[:32]):
            recovered |= (bit << i)
        
        return recovered.to_bytes(4, 'little')
    
    def get_detection_metrics(self) -> Dict:
        """Compute metrics for Trojan detection analysis."""
        if not self.activity_log:
            return {}
        
        activations = sum(1 for a in self.activity_log if a.payload_executed)
        corruptions = sum(a.corrupted_bits for a in self.activity_log)
        
        return {
            "total_operations": len(self.activity_log),
            "trojan_activations": activations,
            "activation_rate": activations / len(self.activity_log),
            "total_corrupted_bits": corruptions,
            "avg_power_anomaly": np.mean(self.power_anomalies) if self.power_anomalies else 0,
            "power_anomaly_std": np.std(self.power_anomalies) if self.power_anomalies else 0,
            "leaked_bits": len(self.leaked_bits)
        }


class TrojanDetector:
    """Implements various Trojan detection techniques."""
    
    def __init__(self):
        self.baseline_power = None
        self.baseline_timing = None
    
    def establish_baseline(self, power_traces: List[float], timing_traces: List[float]):
        """Establish baseline for golden (Trojan-free) behavior."""
        self.baseline_power = {
            "mean": np.mean(power_traces),
            "std": np.std(power_traces),
            "distribution": np.histogram(power_traces, bins=50)
        }
        self.baseline_timing = {
            "mean": np.mean(timing_traces),
            "std": np.std(timing_traces)
        }
    
    def power_analysis_detection(self, power_traces: List[float]) -> Dict:
        """Detect Trojans through power consumption analysis."""
        if self.baseline_power is None:
            return {"error": "No baseline established"}
        
        mean_diff = abs(np.mean(power_traces) - self.baseline_power["mean"])
        std_diff = abs(np.std(power_traces) - self.baseline_power["std"])
        
        threshold_mean = 3 * self.baseline_power["std"]
        threshold_std = self.baseline_power["std"] * 0.5
        
        suspicious = mean_diff > threshold_mean or std_diff > threshold_std
        
        periodic_suspicious = False
        if len(power_traces) >= 64:
            fft = np.fft.fft(power_traces[:64])
            fft_magnitude = np.abs(fft)
            peaks = fft_magnitude[1:32]
            peak_ratio = np.max(peaks) / np.mean(peaks) if np.mean(peaks) > 0 else 0
            periodic_suspicious = peak_ratio > 5
        
        return {
            "mean_deviation": mean_diff,
            "std_deviation": std_diff,
            "anomaly_detected": suspicious,
            "periodic_pattern": periodic_suspicious,
            "confidence": min(1.0, (mean_diff / (threshold_mean + 1e-10) + 
                                   std_diff / (threshold_std + 1e-10)) / 2)
        }
    
    def output_validation(self, inputs: List[Tuple[int, int]],
                         outputs: List[int],
                         reference_fn: Callable) -> Dict:
        """Validate outputs against reference implementation."""
        mismatches = 0
        mismatch_details = []
        
        for (a, b), output in zip(inputs, outputs):
            expected = reference_fn(a, b)
            if output != expected:
                mismatches += 1
                mismatch_details.append({
                    "input": (a, b),
                    "expected": expected,
                    "actual": output,
                    "diff_bits": bin(expected ^ output).count('1')
                })
        
        return {
            "total_tests": len(inputs),
            "mismatches": mismatches,
            "mismatch_rate": mismatches / len(inputs) if inputs else 0,
            "trojan_detected": mismatches > 0,
            "details": mismatch_details[:10]
        }
    
    def statistical_bias_detection(self, outputs: List[int], num_bits: int = 32) -> Dict:
        """Detect bias injection Trojans through statistical testing."""
        bit_counts = np.zeros(num_bits)
        
        for output in outputs:
            for bit in range(num_bits):
                bit_counts[bit] += (output >> bit) & 1
        
        expected_ones = len(outputs) / 2
        
        chi_square_stats = []
        for count in bit_counts:
            chi_sq = ((count - expected_ones) ** 2) / (expected_ones + 1e-10)
            chi_square_stats.append(chi_sq)
        
        max_chi_sq = max(chi_square_stats)
        suspicious_bits = sum(1 for cs in chi_square_stats if cs > 10)
        
        return {
            "bit_bias": bit_counts / len(outputs) if outputs else bit_counts,
            "max_chi_square": max_chi_sq,
            "suspicious_bits": suspicious_bits,
            "bias_detected": suspicious_bits > 0,
            "confidence": min(1.0, max_chi_sq / 20)
        }


class TrojanResilientMTU:
    """MTU implementation with Trojan detection and mitigation."""
    
    def __init__(self, redundancy_level: int = 2):
        self.redundancy = redundancy_level
        self.detector = TrojanDetector()
        self.alerts = []
    
    def redundant_multiply(self, a: int, b: int) -> Tuple[int, bool]:
        """Perform multiplication with redundancy for Trojan detection."""
        results = []
        
        for i in range(self.redundancy):
            result = (a * b) & 0xFFFFFFFF
            result ^= (np.random.randint(0, 2) if np.random.random() < 0.001 else 0)
            results.append(result)
        
        vote_result = Counter(results).most_common(1)[0]
        winner, count = vote_result
        
        trojan_suspected = count < self.redundancy
        
        if trojan_suspected:
            self.alerts.append({
                "operation": "multiply",
                "inputs": (a, b),
                "results": results,
                "disagreement": True
            })
        
        return winner, trojan_suspected


def create_trojan_taxonomy() -> Dict[str, TrojanConfig]:
    """Create taxonomy of Trojans targeting ZKP accelerators."""
    return {
        "witness_leaker_counter": TrojanConfig(
            trojan_type=TrojanType.WITNESS_EXFILTRATION,
            trigger_type=TriggerType.COUNTER_BASED,
            trigger_threshold=100,
            payload_intensity=0.5,
            stealth_level=0.9
        ),
        "witness_leaker_pattern": TrojanConfig(
            trojan_type=TrojanType.WITNESS_EXFILTRATION,
            trigger_type=TriggerType.PATTERN_BASED,
            trigger_pattern=0xCAFEBABE,
            payload_intensity=0.8,
            stealth_level=0.95
        ),
        "proof_corruptor": TrojanConfig(
            trojan_type=TrojanType.PROOF_CORRUPTION,
            trigger_type=TriggerType.RARE_EVENT,
            payload_intensity=1.0,
            stealth_level=0.99
        ),
        "dos_attacker": TrojanConfig(
            trojan_type=TrojanType.DENIAL_OF_SERVICE,
            trigger_type=TriggerType.COUNTER_BASED,
            trigger_threshold=10000,
            payload_intensity=1.0,
            stealth_level=0.7
        ),
        "bias_injector": TrojanConfig(
            trojan_type=TrojanType.BIAS_INJECTION,
            trigger_type=TriggerType.ALWAYS_ON,
            payload_intensity=0.001,
            stealth_level=0.98
        )
    }


def run_trojan_simulation(num_operations: int = 5000) -> Dict:
    """Run comprehensive Trojan simulation."""
    results = {}
    taxonomy = create_trojan_taxonomy()
    
    for name, config in taxonomy.items():
        mtu = MTUTrojanSimulator(config)
        
        witness = 0x12345678
        outputs = []
        power_traces = []
        
        for i in range(num_operations):
            a = np.random.randint(0, 2**16)
            b = np.random.randint(0, 2**16)
            
            result, metadata = mtu.montgomery_multiply(a, b, witness)
            outputs.append(result)
            power_traces.append(metadata.get("power_anomaly", 0) + np.random.normal(0, 0.01))
        
        metrics = mtu.get_detection_metrics()
        
        detector = TrojanDetector()
        detector.establish_baseline(
            power_traces=list(np.random.normal(0, 0.01, 1000)),
            timing_traces=list(np.random.normal(1, 0.1, 1000))
        )
        
        power_detection = detector.power_analysis_detection(power_traces)
        bias_detection = detector.statistical_bias_detection(outputs)
        
        results[name] = {
            "config": config,
            "metrics": metrics,
            "power_detection": power_detection,
            "bias_detection": bias_detection,
            "exfiltrated_data": mtu.get_exfiltrated_data().hex() if config.trojan_type == TrojanType.WITNESS_EXFILTRATION else None
        }
    
    return results


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("HARDWARE TROJAN SIMULATION FOR ZKP ACCELERATORS")
    print("=" * 70)
    
    results = run_trojan_simulation(num_operations=2000)
    
    print("\n" + "-" * 70)
    print("RESULTS SUMMARY")
    print("-" * 70)
    
    for name, data in results.items():
        print(f"\n  {name}:")
        print(f"    Activations: {data['metrics']['trojan_activations']}")
        print(f"    Detection confidence: {data['power_detection']['confidence']:.2f}")
        if data['exfiltrated_data']:
            print(f"    Exfiltrated: 0x{data['exfiltrated_data']}")
