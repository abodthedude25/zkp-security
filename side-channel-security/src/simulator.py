"""
Side-Channel Security Analysis for ZKP Accelerators
====================================================

This module provides power consumption simulation for the MTU (Multifunction Tree Unit)
used in Zero-Knowledge Proof accelerators like zkSpeed.

Author: PhD Candidate
Target Advisors: Prof. Siddharth Garg, Prof. Ramesh Karri (NYU Tandon)
"""

import numpy as np
from dataclasses import dataclass, field
from typing import List, Tuple, Dict
from enum import Enum
import hashlib


class LeakageModel(Enum):
    """Types of power leakage models."""
    HAMMING_WEIGHT = "hw"
    HAMMING_DISTANCE = "hd"
    IDENTITY = "id"
    COMBINED = "combined"


@dataclass
class PowerModelConfig:
    """Configuration for power consumption simulation."""
    bit_width: int = 255
    alpha: float = 1.0
    beta: float = 0.5
    gamma: float = 0.1
    noise_std: float = 0.5
    clock_freq_mhz: float = 1000.0
    prime: int = field(default_factory=lambda: (1 << 255) - 19)
    leakage_model: LeakageModel = LeakageModel.COMBINED


@dataclass
class PowerTrace:
    """Container for a power trace with metadata."""
    samples: np.ndarray
    sample_rate: float
    operation: str
    inputs: Dict
    intermediate_values: List[int] = field(default_factory=list)


class MontgomeryMultiplier:
    """
    Montgomery Multiplier with Power Trace Generation.
    
    Simulates the Montgomery multiplication algorithm used in MTU
    for modular arithmetic in ZKP computations.
    """
    
    def __init__(self, config: PowerModelConfig = None):
        self.config = config or PowerModelConfig()
        self.R = 1 << self.config.bit_width
        self.traces = []
        self._precompute_constants()
    
    def _precompute_constants(self):
        """Precompute values needed for Montgomery reduction."""
        N = self.config.prime
        self.R_inv = pow(self.R, -1, N)
        self.N_prime = (self.R * self.R_inv - 1) // N
    
    @staticmethod
    def hamming_weight(x: int) -> int:
        """Count number of 1-bits in integer."""
        count = 0
        while x:
            count += x & 1
            x >>= 1
        return count
    
    @staticmethod
    def hamming_distance(x: int, y: int) -> int:
        """Count bit differences between two integers."""
        return MontgomeryMultiplier.hamming_weight(x ^ y)
    
    def compute_leakage(self, value: int, prev_value: int = 0) -> float:
        """Compute power leakage for an intermediate value."""
        cfg = self.config
        hw = self.hamming_weight(value)
        hd = self.hamming_distance(value, prev_value)
        
        if cfg.leakage_model == LeakageModel.HAMMING_WEIGHT:
            leakage = cfg.alpha * hw
        elif cfg.leakage_model == LeakageModel.HAMMING_DISTANCE:
            leakage = cfg.beta * hd
        elif cfg.leakage_model == LeakageModel.IDENTITY:
            leakage = float(value & 0xFF) / 255.0 * cfg.alpha
        else:
            leakage = cfg.alpha * hw + cfg.beta * hd
        
        leakage += cfg.gamma
        leakage += np.random.normal(0, cfg.noise_std)
        return leakage
    
    def montgomery_reduce(self, t: int) -> Tuple[int, List[float]]:
        """Montgomery reduction with trace generation."""
        N = self.config.prime
        k = self.config.bit_width
        
        trace_samples = []
        prev_value = 0
        
        for i in range(min(k, 64)):  # Simulate first 64 iterations
            bit_i = (t >> i) & 1
            if bit_i:
                t = t + (N << i)
            
            window = (t >> max(0, i - 16)) & 0xFFFFFFFF
            leakage = self.compute_leakage(window, prev_value)
            trace_samples.append(leakage)
            prev_value = window
        
        result = t >> k
        if result >= N:
            result -= N
            trace_samples.append(self.compute_leakage(result, prev_value))
        
        return result, trace_samples
    
    def multiply(self, a: int, b: int, record_trace: bool = True) -> Tuple[int, PowerTrace]:
        """Perform Montgomery multiplication with power trace recording."""
        t = a * b
        result, samples = self.montgomery_reduce(t)
        
        trace = PowerTrace(
            samples=np.array(samples),
            sample_rate=self.config.clock_freq_mhz * 1e6,
            operation="montgomery_mul",
            inputs={"a": a, "b": b}
        )
        
        if record_trace:
            self.traces.append(trace)
        
        return result, trace
    
    def to_montgomery(self, x: int) -> int:
        """Convert x to Montgomery form."""
        return (x * self.R) % self.config.prime
    
    def from_montgomery(self, x: int) -> int:
        """Convert from Montgomery form."""
        result, _ = self.montgomery_reduce(x)
        return result


class MTUSimulator:
    """
    Simulates the Multifunction Tree Unit (MTU) with power trace generation.
    
    Supports four main workloads:
    1. Build MLE (forward tree)
    2. MLE Evaluation (inverted tree)
    3. Multiplication Tree
    4. Merkle Tree (hash-based)
    """
    
    def __init__(self, config: PowerModelConfig = None):
        self.config = config or PowerModelConfig()
        self.mont = MontgomeryMultiplier(self.config)
        self.all_traces = []
    
    def build_mle(self, challenges: List[int]) -> Tuple[List[int], List[PowerTrace]]:
        """Build MLE table (forward tree computation)."""
        mu = len(challenges)
        traces = []
        
        r = challenges[0]
        one_minus_r = (self.config.prime - r) % self.config.prime
        current_level = [one_minus_r, r]
        
        for i in range(1, mu):
            r = challenges[i]
            one_minus_r = (self.config.prime - r) % self.config.prime
            
            next_level = []
            for val in current_level:
                prod1, trace1 = self.mont.multiply(val, one_minus_r)
                prod2, trace2 = self.mont.multiply(val, r)
                next_level.extend([prod1, prod2])
                traces.extend([trace1, trace2])
            
            current_level = next_level
        
        self.all_traces.extend(traces)
        return current_level, traces
    
    def mle_eval(self, table: List[int], challenges: List[int]) -> Tuple[int, List[PowerTrace]]:
        """MLE Evaluation (inverted tree / reduction)."""
        current = list(table)
        traces = []
        
        for r in challenges:
            next_level = []
            for i in range(0, len(current), 2):
                f0, f1 = current[i], current[i + 1]
                diff = (f1 - f0) % self.config.prime
                prod, trace = self.mont.multiply(r, diff)
                result = (f0 + prod) % self.config.prime
                next_level.append(result)
                traces.append(trace)
            current = next_level
        
        self.all_traces.extend(traces)
        return current[0], traces
    
    def multiplication_tree(self, values: List[int]) -> Tuple[int, List[PowerTrace]]:
        """Compute product of all values using binary tree reduction."""
        current = list(values)
        traces = []
        
        while len(current) > 1:
            next_level = []
            for i in range(0, len(current), 2):
                if i + 1 < len(current):
                    prod, trace = self.mont.multiply(current[i], current[i + 1])
                    next_level.append(prod)
                    traces.append(trace)
                else:
                    next_level.append(current[i])
            current = next_level
        
        self.all_traces.extend(traces)
        return current[0], traces
    
    def merkle_tree(self, leaves: List[bytes]) -> Tuple[bytes, List[PowerTrace]]:
        """Compute Merkle tree root (hash-based commitment)."""
        def hash_pair(left: bytes, right: bytes) -> Tuple[bytes, PowerTrace]:
            combined = left + right
            h = hashlib.sha3_256(combined).digest()
            
            samples = []
            for byte in combined[:32]:
                samples.append(self.mont.compute_leakage(byte, 0))
            
            trace = PowerTrace(
                samples=np.array(samples),
                sample_rate=self.config.clock_freq_mhz * 1e6,
                operation="sha3_hash",
                inputs={"left": left.hex()[:16], "right": right.hex()[:16]}
            )
            return h, trace
        
        current = []
        traces = []
        
        for leaf in leaves:
            if isinstance(leaf, int):
                leaf = leaf.to_bytes(32, 'big')
            h = hashlib.sha3_256(leaf).digest()
            current.append(h)
        
        while len(current) > 1:
            next_level = []
            for i in range(0, len(current), 2):
                if i + 1 < len(current):
                    h, trace = hash_pair(current[i], current[i + 1])
                    next_level.append(h)
                    traces.append(trace)
                else:
                    next_level.append(current[i])
            current = next_level
        
        self.all_traces.extend(traces)
        return current[0], traces


class ProtectedMontgomeryMultiplier(MontgomeryMultiplier):
    """Montgomery Multiplier with Side-Channel Countermeasures."""
    
    def __init__(self, config: PowerModelConfig = None, protection_level: int = 1):
        super().__init__(config)
        self.protection_level = protection_level
        self.mask = None
    
    def generate_mask(self) -> int:
        """Generate random mask for Boolean masking."""
        self.mask = np.random.randint(0, 2**32)
        return self.mask
    
    def masked_multiply(self, a: int, b: int) -> Tuple[int, PowerTrace]:
        """Perform masked Montgomery multiplication."""
        mask = self.generate_mask()
        a_masked = a ^ mask
        t = a_masked * b
        result, trace = self.montgomery_reduce(t)
        trace.operation = "protected_montgomery_mul"
        return result, trace
    
    def shuffled_reduce(self, t: int) -> Tuple[int, List[float]]:
        """Montgomery reduction with shuffled execution order."""
        N = self.config.prime
        k = self.config.bit_width
        
        trace_samples = []
        prev_value = 0
        
        indices = list(range(min(k, 64)))
        np.random.shuffle(indices)
        
        values_to_add = []
        for i in indices:
            bit_i = (t >> i) & 1
            if bit_i:
                values_to_add.append((i, N << i))
        
        np.random.shuffle(values_to_add)
        
        for i, val in values_to_add:
            t = t + val
            window = (t >> max(0, i - 16)) & 0xFFFFFFFF
            leakage = self.compute_leakage(window, prev_value)
            trace_samples.append(leakage)
            prev_value = window
        
        result = t >> k
        if result >= N:
            result -= N
        
        return result, trace_samples


def generate_attack_traces(num_traces: int = 1000,
                          secret: int = 0x5A,
                          config: PowerModelConfig = None) -> Tuple[np.ndarray, np.ndarray, int]:
    """Generate power traces for attack evaluation."""
    if config is None:
        config = PowerModelConfig(bit_width=32, noise_std=0.5)
    
    mont = MontgomeryMultiplier(config)
    
    all_traces = []
    inputs = []
    
    for _ in range(num_traces):
        a = np.random.randint(0, 2**16)
        b = a ^ secret
        _, trace = mont.multiply(a, b)
        all_traces.append(trace.samples[:100] if len(trace.samples) >= 100 else 
                         np.pad(trace.samples, (0, 100 - len(trace.samples))))
        inputs.append(a)
    
    max_len = max(len(t) for t in all_traces)
    traces = np.zeros((num_traces, max_len))
    for i, t in enumerate(all_traces):
        traces[i, :len(t)] = t
    
    return traces, np.array(inputs), secret


if __name__ == "__main__":
    print("MTU Side-Channel Simulator")
    print("=" * 50)
    
    config = PowerModelConfig(bit_width=32, noise_std=0.3)
    mtu = MTUSimulator(config)
    
    table = [np.random.randint(0, 2**16) for _ in range(16)]
    challenges = [np.random.randint(0, 2**16) for _ in range(4)]
    
    result, traces = mtu.mle_eval(table, challenges)
    
    print(f"MLE Evaluation result: {result}")
    print(f"Number of traces collected: {len(traces)}")
