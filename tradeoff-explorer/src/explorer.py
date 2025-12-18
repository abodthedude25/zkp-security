"""
MTU Performance/Security Trade-off Explorer
============================================

An interactive tool for exploring the design space of ZKP accelerators,
analyzing trade-offs between performance, security, and cost.

Author: PhD Candidate
Target Advisors: Prof. Siddharth Garg, Prof. Ramesh Karri
"""

import numpy as np
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from enum import Enum
import json


class TraversalStrategy(Enum):
    """Binary tree traversal strategies."""
    BFS = "breadth_first"
    DFS = "depth_first"
    HYBRID = "hybrid"


class SecurityLevel(Enum):
    """Security protection levels."""
    NONE = "unprotected"
    BASIC = "basic"
    MODERATE = "moderate"
    HIGH = "high"
    MAXIMUM = "maximum"


@dataclass
class MTUConfiguration:
    """MTU hardware configuration parameters."""
    num_pes: int = 8
    bit_width: int = 255
    clock_freq_mhz: float = 1000.0
    memory_bandwidth_gbps: float = 64.0
    traversal: TraversalStrategy = TraversalStrategy.HYBRID
    security_level: SecurityLevel = SecurityLevel.NONE
    redundancy_factor: int = 1
    pipeline_depth: int = field(default=10, init=False)
    sram_size_kb: int = field(default=256, init=False)
    
    def __post_init__(self):
        self.pipeline_depth = max(1, self.bit_width // 25)
        if self.traversal == TraversalStrategy.BFS:
            self.sram_size_kb = 1024
        elif self.traversal == TraversalStrategy.DFS:
            self.sram_size_kb = 64
        else:
            self.sram_size_kb = 256


@dataclass
class PerformanceMetrics:
    """Performance metrics for a configuration."""
    throughput_ops_per_sec: float
    latency_us: float
    bandwidth_utilization: float
    pe_utilization: float


@dataclass
class SecurityMetrics:
    """Security metrics for a configuration."""
    side_channel_resistance: float
    trojan_detection_prob: float
    attack_complexity: float


@dataclass
class CostMetrics:
    """Cost/resource metrics for a configuration."""
    area_mm2: float
    power_watts: float
    energy_per_op_nj: float


@dataclass
class DesignPoint:
    """Complete design point with all metrics."""
    config: MTUConfiguration
    performance: PerformanceMetrics
    security: SecurityMetrics
    cost: CostMetrics
    pareto_optimal: bool = False


class MTUDesignSpaceExplorer:
    """Explores the design space of MTU configurations."""
    
    BASE_MODMUL_AREA_MM2 = 0.14
    BASE_SHA3_AREA_MM2 = 0.006
    BASE_SRAM_AREA_MM2_PER_KB = 0.001
    BASE_MODMUL_POWER_MW = 215
    BASE_SHA3_POWER_MW = 10
    MODMUL_LATENCY_CYCLES = 10
    
    def __init__(self):
        self.design_points: List[DesignPoint] = []
        self.pareto_frontier: List[DesignPoint] = []
    
    def estimate_performance(self, config: MTUConfiguration,
                            problem_size: int = 2**20) -> PerformanceMetrics:
        """Estimate performance metrics for a configuration."""
        num_ops = problem_size
        ops_per_cycle = config.num_pes / self.MODMUL_LATENCY_CYCLES
        
        bytes_per_op = config.bit_width / 8 * 3
        bandwidth_limited_ops = (config.memory_bandwidth_gbps * 1e9 / 8) / bytes_per_op
        
        if config.traversal == TraversalStrategy.BFS:
            effective_ops = min(ops_per_cycle * config.clock_freq_mhz * 1e6,
                               bandwidth_limited_ops * 0.3)
        elif config.traversal == TraversalStrategy.DFS:
            effective_ops = ops_per_cycle * config.clock_freq_mhz * 1e6 * 0.7
        else:
            effective_ops = ops_per_cycle * config.clock_freq_mhz * 1e6 * 0.95
        
        security_overhead = {
            SecurityLevel.NONE: 1.0,
            SecurityLevel.BASIC: 1.1,
            SecurityLevel.MODERATE: 2.0,
            SecurityLevel.HIGH: 4.0,
            SecurityLevel.MAXIMUM: 8.0
        }
        
        effective_ops /= security_overhead[config.security_level]
        effective_ops /= config.redundancy_factor
        
        throughput = effective_ops
        latency_us = (num_ops / effective_ops) * 1e6
        
        bandwidth_util = min(1.0, (throughput * bytes_per_op) /
                            (config.memory_bandwidth_gbps * 1e9 / 8))
        pe_util = min(1.0, throughput / (config.num_pes * config.clock_freq_mhz * 1e6 /
                                         self.MODMUL_LATENCY_CYCLES))
        
        return PerformanceMetrics(
            throughput_ops_per_sec=throughput,
            latency_us=latency_us,
            bandwidth_utilization=bandwidth_util,
            pe_utilization=pe_util
        )
    
    def estimate_security(self, config: MTUConfiguration) -> SecurityMetrics:
        """Estimate security metrics for a configuration."""
        sc_resistance = {
            SecurityLevel.NONE: 0.0,
            SecurityLevel.BASIC: 0.3,
            SecurityLevel.MODERATE: 0.7,
            SecurityLevel.HIGH: 0.9,
            SecurityLevel.MAXIMUM: 0.99
        }
        
        if config.redundancy_factor == 1:
            trojan_det = 0.0
        elif config.redundancy_factor == 2:
            trojan_det = 0.5
        else:
            trojan_det = 1.0 - (1.0 / config.redundancy_factor)
        
        base_traces = 100
        complexity_multiplier = {
            SecurityLevel.NONE: 1,
            SecurityLevel.BASIC: 10,
            SecurityLevel.MODERATE: 1000,
            SecurityLevel.HIGH: 1000000,
            SecurityLevel.MAXIMUM: float('inf')
        }
        
        attack_traces = base_traces * complexity_multiplier[config.security_level]
        
        return SecurityMetrics(
            side_channel_resistance=sc_resistance[config.security_level],
            trojan_detection_prob=trojan_det,
            attack_complexity=attack_traces
        )
    
    def estimate_cost(self, config: MTUConfiguration) -> CostMetrics:
        """Estimate cost/resource metrics for a configuration."""
        pe_area = config.num_pes * self.BASE_MODMUL_AREA_MM2
        sha3_area = (config.num_pes // 2) * self.BASE_SHA3_AREA_MM2
        sram_area = config.sram_size_kb * self.BASE_SRAM_AREA_MM2_PER_KB
        
        security_area_mult = {
            SecurityLevel.NONE: 1.0,
            SecurityLevel.BASIC: 1.05,
            SecurityLevel.MODERATE: 1.5,
            SecurityLevel.HIGH: 2.5,
            SecurityLevel.MAXIMUM: 4.0
        }
        
        total_area = (pe_area + sha3_area + sram_area) * security_area_mult[config.security_level]
        total_area *= config.redundancy_factor
        
        pe_power = config.num_pes * self.BASE_MODMUL_POWER_MW
        sha3_power = (config.num_pes // 2) * self.BASE_SHA3_POWER_MW
        
        total_power_mw = (pe_power + sha3_power) * security_area_mult[config.security_level]
        total_power_mw *= config.redundancy_factor
        total_power_w = total_power_mw / 1000
        
        perf = self.estimate_performance(config)
        if perf.throughput_ops_per_sec > 0:
            energy_per_op_nj = (total_power_w * 1e9) / perf.throughput_ops_per_sec
        else:
            energy_per_op_nj = float('inf')
        
        return CostMetrics(
            area_mm2=total_area,
            power_watts=total_power_w,
            energy_per_op_nj=energy_per_op_nj
        )
    
    def evaluate_design(self, config: MTUConfiguration) -> DesignPoint:
        """Evaluate a single design configuration."""
        return DesignPoint(
            config=config,
            performance=self.estimate_performance(config),
            security=self.estimate_security(config),
            cost=self.estimate_cost(config)
        )
    
    def explore_design_space(self,
                            pe_range: List[int] = None,
                            bandwidth_range: List[float] = None,
                            security_levels: List[SecurityLevel] = None,
                            traversals: List[TraversalStrategy] = None) -> List[DesignPoint]:
        """Explore design space across multiple dimensions."""
        if pe_range is None:
            pe_range = [2, 4, 8, 16, 32]
        if bandwidth_range is None:
            bandwidth_range = [64, 128, 256, 512, 1024]
        if security_levels is None:
            security_levels = list(SecurityLevel)
        if traversals is None:
            traversals = list(TraversalStrategy)
        
        self.design_points = []
        
        for num_pes in pe_range:
            for bandwidth in bandwidth_range:
                for security in security_levels:
                    for traversal in traversals:
                        config = MTUConfiguration(
                            num_pes=num_pes,
                            memory_bandwidth_gbps=bandwidth,
                            security_level=security,
                            traversal=traversal
                        )
                        
                        design = self.evaluate_design(config)
                        self.design_points.append(design)
        
        self._compute_pareto_frontier()
        
        return self.design_points
    
    def _compute_pareto_frontier(self):
        """Compute Pareto-optimal designs."""
        for i, design in enumerate(self.design_points):
            dominated = False
            
            for j, other in enumerate(self.design_points):
                if i == j:
                    continue
                
                if (other.performance.throughput_ops_per_sec >= design.performance.throughput_ops_per_sec and
                    other.security.side_channel_resistance >= design.security.side_channel_resistance and
                    other.cost.area_mm2 <= design.cost.area_mm2 and
                    (other.performance.throughput_ops_per_sec > design.performance.throughput_ops_per_sec or
                     other.security.side_channel_resistance > design.security.side_channel_resistance or
                     other.cost.area_mm2 < design.cost.area_mm2)):
                    dominated = True
                    break
            
            design.pareto_optimal = not dominated
        
        self.pareto_frontier = [d for d in self.design_points if d.pareto_optimal]
    
    def get_best_for_constraint(self,
                               max_area_mm2: float = None,
                               min_security: float = None,
                               min_throughput: float = None) -> Optional[DesignPoint]:
        """Find best design given constraints."""
        valid_designs = self.design_points.copy()
        
        if max_area_mm2:
            valid_designs = [d for d in valid_designs if d.cost.area_mm2 <= max_area_mm2]
        
        if min_security:
            valid_designs = [d for d in valid_designs
                           if d.security.side_channel_resistance >= min_security]
        
        if min_throughput:
            valid_designs = [d for d in valid_designs
                           if d.performance.throughput_ops_per_sec >= min_throughput]
        
        if not valid_designs:
            return None
        
        return max(valid_designs, key=lambda d: d.performance.throughput_ops_per_sec)
    
    def generate_report(self) -> str:
        """Generate text report of design space exploration."""
        report = []
        report.append("=" * 70)
        report.append("MTU DESIGN SPACE EXPLORATION REPORT")
        report.append("=" * 70)
        
        report.append(f"\nTotal designs explored: {len(self.design_points)}")
        report.append(f"Pareto-optimal designs: {len(self.pareto_frontier)}")
        
        if self.design_points:
            best_perf = max(self.design_points,
                          key=lambda d: d.performance.throughput_ops_per_sec)
            best_sec = max(self.design_points,
                          key=lambda d: d.security.side_channel_resistance)
            best_area = min(self.design_points,
                          key=lambda d: d.cost.area_mm2)
            
            report.append("\n" + "-" * 50)
            report.append("BEST DESIGNS BY CATEGORY")
            report.append("-" * 50)
            
            report.append(f"\nHighest Throughput:")
            report.append(f"  PEs: {best_perf.config.num_pes}, BW: {best_perf.config.memory_bandwidth_gbps} GB/s")
            report.append(f"  Throughput: {best_perf.performance.throughput_ops_per_sec/1e6:.2f} M ops/s")
            
            report.append(f"\nHighest Security:")
            report.append(f"  Security Level: {best_sec.config.security_level.value}")
            report.append(f"  SC Resistance: {best_sec.security.side_channel_resistance:.0%}")
            
            report.append(f"\nSmallest Area:")
            report.append(f"  Area: {best_area.cost.area_mm2:.2f} mm²")
        
        return "\n".join(report)
    
    def to_json(self) -> Dict:
        """Export design space to JSON-serializable dict."""
        data = {"designs": [], "pareto_frontier": []}
        
        for design in self.design_points:
            d = {
                "config": {
                    "num_pes": design.config.num_pes,
                    "bandwidth_gbps": design.config.memory_bandwidth_gbps,
                    "security_level": design.config.security_level.value,
                    "traversal": design.config.traversal.value
                },
                "performance": {
                    "throughput_mops": design.performance.throughput_ops_per_sec / 1e6,
                    "latency_ms": design.performance.latency_us / 1000,
                    "pe_utilization": design.performance.pe_utilization
                },
                "security": {
                    "sc_resistance": design.security.side_channel_resistance,
                    "trojan_detection": design.security.trojan_detection_prob,
                    "attack_traces": min(design.security.attack_complexity, 1e12)
                },
                "cost": {
                    "area_mm2": design.cost.area_mm2,
                    "power_w": design.cost.power_watts,
                    "energy_nj": min(design.cost.energy_per_op_nj, 1e12)
                },
                "pareto_optimal": design.pareto_optimal
            }
            data["designs"].append(d)
            
            if design.pareto_optimal:
                data["pareto_frontier"].append(d)
        
        return data


def create_design_space_json(explorer: MTUDesignSpaceExplorer, filename: str):
    """Export design space to JSON file."""
    data = explorer.to_json()
    with open(filename, 'w') as f:
        json.dump(data, f, indent=2)
    return filename


if __name__ == "__main__":
    print("MTU Design Space Explorer")
    print("=" * 50)
    
    explorer = MTUDesignSpaceExplorer()
    
    print("\nExploring design space...")
    designs = explorer.explore_design_space()
    
    print(explorer.generate_report())
    
    create_design_space_json(explorer, "design_space.json")
    print("\nDesign space exported to design_space.json")
