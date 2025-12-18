"""
Side-Channel Attack Implementations
====================================

Implements various power analysis attacks targeting ZKP accelerators.
"""

import numpy as np
from typing import List, Tuple, Dict, Callable
from dataclasses import dataclass
from enum import Enum


class AttackType(Enum):
    """Types of side-channel attacks."""
    SPA = "simple_power_analysis"
    DPA = "differential_power_analysis"
    CPA = "correlation_power_analysis"
    TEMPLATE = "template_attack"


@dataclass
class AttackResult:
    """Results from a side-channel attack."""
    recovered_key: int
    true_key: int
    success: bool
    confidence: float
    num_traces: int
    correlation_scores: np.ndarray
    best_time_point: int
    attack_type: AttackType


def hamming_weight(x: int) -> int:
    """Compute Hamming weight of integer."""
    return bin(x).count('1')


def hamming_weight_vectorized(arr: np.ndarray) -> np.ndarray:
    """Vectorized Hamming weight computation."""
    result = np.zeros(len(arr), dtype=np.float64)
    for bit in range(32):
        result += (arr >> bit) & 1
    return result


class SimplePowerAnalysis:
    """Simple Power Analysis (SPA) Attack."""
    
    def __init__(self):
        self.traces = None
    
    def analyze(self, traces: np.ndarray) -> Dict:
        """Analyze traces for visible patterns."""
        self.traces = traces
        mean_trace = np.mean(traces, axis=0)
        std_trace = np.std(traces, axis=0)
        high_var_points = np.where(std_trace > np.mean(std_trace) + 2 * np.std(std_trace))[0]
        
        return {
            "mean_trace": mean_trace,
            "std_trace": std_trace,
            "high_variance_points": high_var_points,
            "max_variance_point": np.argmax(std_trace),
            "snr": np.max(mean_trace) / (np.mean(std_trace) + 1e-10)
        }


class DifferentialPowerAnalysis:
    """Differential Power Analysis (DPA) Attack."""
    
    def __init__(self, target_bit: int = 0):
        self.target_bit = target_bit
    
    def selection_function(self, input_val: int, key_hypothesis: int) -> int:
        """Selection function that predicts intermediate value."""
        intermediate = input_val ^ key_hypothesis
        return (intermediate >> self.target_bit) & 1
    
    def attack(self, traces: np.ndarray, inputs: np.ndarray, key_bits: int = 8) -> AttackResult:
        """Perform DPA attack."""
        num_keys = 2 ** key_bits
        trace_length = traces.shape[1]
        differential_traces = np.zeros((num_keys, trace_length))
        
        for key_hyp in range(num_keys):
            selections = np.array([self.selection_function(inp, key_hyp) for inp in inputs])
            group_0 = traces[selections == 0]
            group_1 = traces[selections == 1]
            
            if len(group_0) > 0 and len(group_1) > 0:
                diff = np.mean(group_1, axis=0) - np.mean(group_0, axis=0)
                differential_traces[key_hyp] = diff
        
        max_diffs = np.max(np.abs(differential_traces), axis=1)
        recovered_key = np.argmax(max_diffs)
        best_point = np.argmax(np.abs(differential_traces[recovered_key]))
        
        return AttackResult(
            recovered_key=recovered_key,
            true_key=-1,
            success=True,
            confidence=max_diffs[recovered_key] / (np.mean(max_diffs) + 1e-10),
            num_traces=len(traces),
            correlation_scores=max_diffs,
            best_time_point=best_point,
            attack_type=AttackType.DPA
        )


class CorrelationPowerAnalysis:
    """Correlation Power Analysis (CPA) Attack."""
    
    def __init__(self, key_bits: int = 8, leakage_model: str = "hamming_weight"):
        self.key_bits = key_bits
        self.num_keys = 2 ** key_bits
        self.leakage_model = leakage_model
    
    def predict_power(self, inputs: np.ndarray, key_hypothesis: int) -> np.ndarray:
        """Predict power consumption for a key hypothesis."""
        intermediate = inputs ^ key_hypothesis
        if self.leakage_model == "hamming_weight":
            return hamming_weight_vectorized(intermediate)
        elif self.leakage_model == "identity":
            return intermediate.astype(np.float64)
        else:
            return hamming_weight_vectorized(intermediate)
    
    def pearson_correlation(self, x: np.ndarray, y: np.ndarray) -> float:
        """Compute Pearson correlation coefficient."""
        n = len(x)
        if n == 0:
            return 0.0
        
        mean_x, mean_y = np.mean(x), np.mean(y)
        std_x, std_y = np.std(x), np.std(y)
        
        if std_x == 0 or std_y == 0:
            return 0.0
        
        cov = np.mean((x - mean_x) * (y - mean_y))
        return cov / (std_x * std_y)
    
    def attack(self, traces: np.ndarray, inputs: np.ndarray, true_key: int = -1) -> AttackResult:
        """Perform CPA attack."""
        num_traces, trace_length = traces.shape
        correlations = np.zeros((self.num_keys, trace_length))
        
        for key_hyp in range(self.num_keys):
            predictions = self.predict_power(inputs, key_hyp)
            for t in range(trace_length):
                correlations[key_hyp, t] = self.pearson_correlation(predictions, traces[:, t])
        
        max_corr_per_key = np.max(np.abs(correlations), axis=1)
        recovered_key = np.argmax(max_corr_per_key)
        best_point = np.argmax(np.abs(correlations[recovered_key]))
        
        success = (recovered_key == (true_key & ((1 << self.key_bits) - 1))) if true_key >= 0 else True
        
        return AttackResult(
            recovered_key=recovered_key,
            true_key=true_key,
            success=success,
            confidence=max_corr_per_key[recovered_key],
            num_traces=num_traces,
            correlation_scores=max_corr_per_key,
            best_time_point=best_point,
            attack_type=AttackType.CPA
        )
    
    def progressive_attack(self, traces: np.ndarray, inputs: np.ndarray,
                          true_key: int, step_size: int = 50) -> List[Tuple[int, float, bool]]:
        """Run attack with increasing number of traces."""
        results = []
        for n in range(step_size, len(traces) + 1, step_size):
            result = self.attack(traces[:n], inputs[:n], true_key)
            results.append((n, result.confidence, result.success))
        return results
    
    def get_correlation_matrix(self, traces: np.ndarray, inputs: np.ndarray) -> np.ndarray:
        """Return full correlation matrix for visualization."""
        num_traces, trace_length = traces.shape
        correlations = np.zeros((self.num_keys, trace_length))
        
        for key_hyp in range(self.num_keys):
            predictions = self.predict_power(inputs, key_hyp)
            for t in range(trace_length):
                correlations[key_hyp, t] = self.pearson_correlation(predictions, traces[:, t])
        
        return correlations


class TemplateAttack:
    """Template Attack - most powerful with profiling access."""
    
    def __init__(self, key_bits: int = 8):
        self.key_bits = key_bits
        self.num_keys = 2 ** key_bits
        self.templates = {}
    
    def build_templates(self, profiling_traces: Dict[int, np.ndarray], poi: List[int] = None):
        """Build templates from profiling traces."""
        for key_val, traces in profiling_traces.items():
            if poi is not None:
                traces = traces[:, poi]
            
            mean = np.mean(traces, axis=0)
            cov = np.cov(traces.T) + np.eye(traces.shape[1]) * 1e-6
            
            self.templates[key_val] = {
                "mean": mean,
                "cov": cov,
                "cov_inv": np.linalg.inv(cov)
            }
    
    def attack(self, trace: np.ndarray, poi: List[int] = None) -> AttackResult:
        """Attack a single trace using templates."""
        if poi is not None:
            trace = trace[poi]
        
        log_likelihoods = {}
        
        for key_val, template in self.templates.items():
            diff = trace - template["mean"]
            ll = -0.5 * diff @ template["cov_inv"] @ diff
            log_likelihoods[key_val] = ll
        
        recovered_key = max(log_likelihoods, key=log_likelihoods.get)
        ll_values = np.array(list(log_likelihoods.values()))
        confidence = np.exp(log_likelihoods[recovered_key] - np.max(ll_values))
        
        return AttackResult(
            recovered_key=recovered_key,
            true_key=-1,
            success=True,
            confidence=confidence,
            num_traces=1,
            correlation_scores=ll_values,
            best_time_point=-1,
            attack_type=AttackType.TEMPLATE
        )


class AttackEvaluator:
    """Evaluates attack effectiveness with various metrics."""
    
    @staticmethod
    def success_rate(results: List[AttackResult]) -> float:
        """Compute attack success rate."""
        successes = sum(1 for r in results if r.success)
        return successes / len(results) if results else 0.0
    
    @staticmethod
    def guessing_entropy(correlation_scores: np.ndarray, true_key: int) -> float:
        """Compute guessing entropy."""
        sorted_indices = np.argsort(correlation_scores)[::-1]
        rank = np.where(sorted_indices == true_key)[0]
        if len(rank) > 0:
            return np.log2(rank[0] + 1)
        return np.log2(len(correlation_scores))
    
    @staticmethod
    def perceived_information(traces: np.ndarray, inputs: np.ndarray,
                             true_key: int, key_bits: int = 8) -> float:
        """Estimate mutual information between traces and key."""
        cpa = CorrelationPowerAnalysis(key_bits=key_bits)
        result = cpa.attack(traces, inputs, true_key)
        return np.max(np.abs(result.correlation_scores)) ** 2


def run_attack_comparison(traces: np.ndarray, inputs: np.ndarray, true_key: int) -> Dict[str, AttackResult]:
    """Run and compare multiple attack types."""
    results = {}
    
    cpa = CorrelationPowerAnalysis(key_bits=8)
    results["CPA"] = cpa.attack(traces, inputs, true_key)
    
    for bit in [0, 3, 7]:
        dpa = DifferentialPowerAnalysis(target_bit=bit)
        result = dpa.attack(traces, inputs)
        result.true_key = true_key
        result.success = (result.recovered_key == (true_key & 0xFF))
        results[f"DPA_bit{bit}"] = result
    
    spa = SimplePowerAnalysis()
    results["SPA_analysis"] = spa.analyze(traces)
    
    return results


if __name__ == "__main__":
    print("Side-Channel Attack Demo")
    print("=" * 50)
    
    np.random.seed(42)
    
    num_traces = 500
    trace_length = 100
    true_key = 0x5A
    
    inputs = np.random.randint(0, 256, size=num_traces).astype(np.int32)
    traces = np.random.normal(0, 2, (num_traces, trace_length))
    
    for i in range(num_traces):
        intermediate = inputs[i] ^ true_key
        hw = hamming_weight(intermediate)
        traces[i, 50] += hw * 3
    
    cpa = CorrelationPowerAnalysis()
    result = cpa.attack(traces, inputs, true_key)
    
    print(f"\nTrue key:      0x{true_key:02X}")
    print(f"Recovered key: 0x{result.recovered_key:02X}")
    print(f"Success:       {result.success}")
    print(f"Correlation:   {result.confidence:.4f}")
