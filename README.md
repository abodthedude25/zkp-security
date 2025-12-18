# ZKP Accelerator Security Research Projects

PhD Research Projects for NYU Tandon Application
Target Advisors: Prof. Siddharth Garg & Prof. Ramesh Karri & Prof. Brandon Reagen

## Overview

This repository contains three interconnected research projects exploring the security
of Zero-Knowledge Proof (ZKP) hardware accelerators, specifically targeting the
Multifunction Tree Unit (MTU) architecture from recent publications.

## Projects

### 1. Side-Channel Security Analysis (`side-channel-security/`)

Demonstrates power analysis attacks on ZKP accelerators and evaluates countermeasures.

**Key Features:**
- Power trace simulation for Montgomery multiplication
- Correlation Power Analysis (CPA) attack implementation
- Defense mechanism evaluation (masking, shuffling)
- Interactive visualization dashboard

**Run:**
```bash
cd side-channel-security
python main.py
```

### 2. Hardware Trojan Analysis (`hardware-trojans/`)

Analyzes supply chain threats to ZKP accelerators through hardware Trojans.

**Key Features:**
- Trojan taxonomy for ZKP-specific attacks
- Witness exfiltration simulation
- Detection method comparison
- Trojan-resilient design patterns

**Run:**
```bash
cd hardware-trojans
python main.py
```

### 3. Trade-off Explorer (`tradeoff-explorer/`)

Interactive tool for exploring performance-security-cost trade-offs in MTU design.

**Key Features:**
- Design space exploration across 375+ configurations
- Pareto frontier analysis
- Security overhead quantification
- Visual trade-off analysis

**Run:**
```bash
cd tradeoff-explorer
python main.py
```

## Installation

```bash
pip install -r requirements.txt
```

## Visualizations

Each project generates an HTML dashboard with interactive visualizations.
After running `main.py`, open `visualizations/dashboard.html` in a browser.

## Research Questions

1. **Side-Channel Security:** How vulnerable are ZKP accelerators to power analysis,
   and what countermeasures provide the best security/performance trade-off?

2. **Hardware Trojans:** What Trojan attack vectors threaten ZKP accelerator integrity,
   and how can we design detection mechanisms?

3. **Design Trade-offs:** How do we optimally balance performance, security, and cost
   in ZKP accelerator design?

## References

- MTU: A Multi-function Tree Unit for ZKP Acceleration (ISCA 2024)
- zkSpeed: Accelerating Zero-Knowledge Proof Generation
- Hardware Trojan Detection Techniques (Karri et al.)

## Author

PhD Candidate - NYU Tandon School of Engineering Application
