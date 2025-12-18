"""
Trade-off Explorer Visualization Suite
======================================

Creates interactive visualizations for exploring the design space
of ZKP accelerators.
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from mpl_toolkits.mplot3d import Axes3D
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from .explorer import MTUDesignSpaceExplorer, SecurityLevel, TraversalStrategy

plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'font.size': 10,
    'axes.labelsize': 11,
    'axes.titlesize': 13,
    'figure.dpi': 150,
})


def plot_performance_vs_security(explorer, ax=None):
    """Plot throughput vs security trade-off."""
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 7))
    
    security_colors = {
        SecurityLevel.NONE: '#e74c3c',
        SecurityLevel.BASIC: '#f39c12',
        SecurityLevel.MODERATE: '#f1c40f',
        SecurityLevel.HIGH: '#2ecc71',
        SecurityLevel.MAXIMUM: '#27ae60'
    }
    
    for design in explorer.design_points:
        color = security_colors[design.config.security_level]
        size = 50 if design.pareto_optimal else 20
        marker = '*' if design.pareto_optimal else 'o'
        alpha = 1.0 if design.pareto_optimal else 0.5
        
        ax.scatter(
            design.security.side_channel_resistance * 100,
            design.performance.throughput_ops_per_sec / 1e6,
            c=color, s=size, marker=marker, alpha=alpha,
            edgecolors='black' if design.pareto_optimal else 'none',
            linewidths=1
        )
    
    pareto_points = sorted(explorer.pareto_frontier,
                          key=lambda d: d.security.side_channel_resistance)
    if pareto_points:
        x = [d.security.side_channel_resistance * 100 for d in pareto_points]
        y = [d.performance.throughput_ops_per_sec / 1e6 for d in pareto_points]
        ax.plot(x, y, 'k--', linewidth=2, alpha=0.7, label='Pareto Frontier')
    
    ax.set_xlabel('Side-Channel Resistance (%)', fontsize=12)
    ax.set_ylabel('Throughput (M ops/sec)', fontsize=12)
    ax.set_title('Performance vs Security Trade-off', fontsize=14, fontweight='bold')
    
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor=c, label=l.value.replace('_', ' ').title())
        for l, c in security_colors.items()
    ]
    legend_elements.append(plt.Line2D([0], [0], marker='*', color='w', 
                                       markerfacecolor='gray', markersize=15,
                                       label='Pareto Optimal'))
    ax.legend(handles=legend_elements, loc='upper right')
    
    return ax


def plot_area_vs_performance(explorer, ax=None):
    """Plot area vs performance trade-off."""
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 7))
    
    traversal_markers = {
        TraversalStrategy.BFS: 'o',
        TraversalStrategy.DFS: 's',
        TraversalStrategy.HYBRID: '^'
    }
    
    for design in explorer.design_points:
        marker = traversal_markers[design.config.traversal]
        color = plt.cm.viridis(design.config.num_pes / 32)
        size = 100 if design.pareto_optimal else 30
        
        ax.scatter(
            design.cost.area_mm2,
            design.performance.throughput_ops_per_sec / 1e6,
            c=[color], s=size, marker=marker,
            alpha=0.7 if design.pareto_optimal else 0.4,
            edgecolors='red' if design.pareto_optimal else 'none',
            linewidths=2
        )
    
    ax.set_xlabel('Area (mm²)', fontsize=12)
    ax.set_ylabel('Throughput (M ops/sec)', fontsize=12)
    ax.set_title('Area vs Performance Trade-off', fontsize=14, fontweight='bold')
    
    from matplotlib.lines import Line2D
    legend_elements = [
        Line2D([0], [0], marker=m, color='w', markerfacecolor='gray',
               markersize=10, label=t.value.replace('_', ' ').title())
        for t, m in traversal_markers.items()
    ]
    ax.legend(handles=legend_elements, loc='upper left')
    
    return ax


def plot_power_efficiency(explorer, ax=None):
    """Plot energy efficiency across configurations."""
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 6))
    
    security_levels = list(SecurityLevel)
    pe_counts = [2, 4, 8, 16, 32]
    
    data = {sec: [] for sec in security_levels}
    
    for sec in security_levels:
        for pe in pe_counts:
            matching = [d for d in explorer.design_points
                       if d.config.security_level == sec and d.config.num_pes == pe
                       and d.config.traversal == TraversalStrategy.HYBRID]
            if matching:
                avg_energy = np.mean([d.cost.energy_per_op_nj for d in matching
                                     if d.cost.energy_per_op_nj < 1e10])
                data[sec].append(avg_energy if avg_energy < 1e10 else np.nan)
            else:
                data[sec].append(np.nan)
    
    x = np.arange(len(pe_counts))
    width = 0.15
    
    colors = ['#e74c3c', '#f39c12', '#f1c40f', '#2ecc71', '#27ae60']
    
    for i, (sec, color) in enumerate(zip(security_levels, colors)):
        values = [v if not np.isnan(v) else 0 for v in data[sec]]
        ax.bar(x + i * width - 2 * width, values, width,
               label=sec.value.replace('_', ' ').title(), color=color)
    
    ax.set_xlabel('Number of PEs', fontsize=12)
    ax.set_ylabel('Energy per Operation (nJ)', fontsize=12)
    ax.set_title('Energy Efficiency by Configuration', fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(pe_counts)
    ax.legend(loc='upper right')
    ax.set_yscale('log')
    
    return ax


def plot_3d_design_space(explorer, ax=None):
    """Create 3D visualization of design space."""
    if ax is None:
        fig = plt.figure(figsize=(12, 8))
        ax = fig.add_subplot(111, projection='3d')
    
    x = [d.performance.throughput_ops_per_sec / 1e6 for d in explorer.design_points]
    y = [d.security.side_channel_resistance * 100 for d in explorer.design_points]
    z = [d.cost.area_mm2 for d in explorer.design_points]
    
    colors = ['red' if d.pareto_optimal else 'blue' for d in explorer.design_points]
    sizes = [100 if d.pareto_optimal else 20 for d in explorer.design_points]
    
    ax.scatter(x, y, z, c=colors, s=sizes, alpha=0.6)
    
    ax.set_xlabel('Throughput (M ops/s)')
    ax.set_ylabel('Security (%)')
    ax.set_zlabel('Area (mm²)')
    ax.set_title('3D Design Space Visualization', fontsize=14, fontweight='bold')
    
    return ax


def plot_security_overhead_analysis(explorer, ax=None):
    """Analyze overhead of security features."""
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 6))
    
    baseline = [d for d in explorer.design_points
                if d.config.security_level == SecurityLevel.NONE
                and d.config.num_pes == 8
                and d.config.traversal == TraversalStrategy.HYBRID]
    
    if not baseline:
        ax.text(0.5, 0.5, 'No baseline data available',
                ha='center', va='center', transform=ax.transAxes)
        return ax
    
    baseline_perf = baseline[0].performance.throughput_ops_per_sec
    baseline_area = baseline[0].cost.area_mm2
    
    security_levels = ['None', 'Basic', 'Moderate', 'High', 'Maximum']
    perf_overhead = []
    area_overhead = []
    
    for sec in SecurityLevel:
        matching = [d for d in explorer.design_points
                   if d.config.security_level == sec
                   and d.config.num_pes == 8
                   and d.config.traversal == TraversalStrategy.HYBRID]
        if matching:
            perf_overhead.append((1 - matching[0].performance.throughput_ops_per_sec / baseline_perf) * 100)
            area_overhead.append((matching[0].cost.area_mm2 / baseline_area - 1) * 100)
        else:
            perf_overhead.append(0)
            area_overhead.append(0)
    
    x = np.arange(len(security_levels))
    width = 0.35
    
    ax.bar(x - width/2, perf_overhead, width, label='Performance Overhead', color='#e74c3c')
    ax.bar(x + width/2, area_overhead, width, label='Area Overhead', color='#3498db')
    
    ax.set_xlabel('Security Level', fontsize=12)
    ax.set_ylabel('Overhead (%)', fontsize=12)
    ax.set_title('Security Feature Overhead Analysis', fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(security_levels)
    ax.legend()
    
    return ax


def create_comprehensive_figure(explorer, save_path=None):
    """Create comprehensive figure with all visualizations."""
    fig = plt.figure(figsize=(16, 12))
    gs = gridspec.GridSpec(2, 2, hspace=0.3, wspace=0.3)
    
    ax1 = fig.add_subplot(gs[0, 0])
    plot_performance_vs_security(explorer, ax=ax1)
    ax1.text(-0.1, 1.05, 'A', transform=ax1.transAxes, fontsize=16, fontweight='bold')
    
    ax2 = fig.add_subplot(gs[0, 1])
    plot_area_vs_performance(explorer, ax=ax2)
    ax2.text(-0.1, 1.05, 'B', transform=ax2.transAxes, fontsize=16, fontweight='bold')
    
    ax3 = fig.add_subplot(gs[1, 0])
    plot_power_efficiency(explorer, ax=ax3)
    ax3.text(-0.1, 1.05, 'C', transform=ax3.transAxes, fontsize=16, fontweight='bold')
    
    ax4 = fig.add_subplot(gs[1, 1])
    plot_security_overhead_analysis(explorer, ax=ax4)
    ax4.text(-0.1, 1.05, 'D', transform=ax4.transAxes, fontsize=16, fontweight='bold')
    
    fig.suptitle('MTU Design Space Exploration: Performance-Security-Cost Trade-offs',
                 fontsize=16, fontweight='bold', y=0.98)
    
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight', facecolor='white')
        print(f"Figure saved to: {save_path}")
    
    plt.close(fig)
    return fig


def create_html_dashboard(explorer, output_dir='visualizations'):
    """Create interactive HTML dashboard."""
    os.makedirs(output_dir, exist_ok=True)
    
    fig1, ax1 = plt.subplots(figsize=(10, 7))
    plot_performance_vs_security(explorer, ax=ax1)
    fig1.savefig(f'{output_dir}/perf_vs_security.png', dpi=150, bbox_inches='tight')
    plt.close(fig1)
    
    fig2, ax2 = plt.subplots(figsize=(10, 7))
    plot_area_vs_performance(explorer, ax=ax2)
    fig2.savefig(f'{output_dir}/area_vs_perf.png', dpi=150, bbox_inches='tight')
    plt.close(fig2)
    
    fig3, ax3 = plt.subplots(figsize=(10, 6))
    plot_power_efficiency(explorer, ax=ax3)
    fig3.savefig(f'{output_dir}/power_efficiency.png', dpi=150, bbox_inches='tight')
    plt.close(fig3)
    
    fig4, ax4 = plt.subplots(figsize=(10, 6))
    plot_security_overhead_analysis(explorer, ax=ax4)
    fig4.savefig(f'{output_dir}/security_overhead.png', dpi=150, bbox_inches='tight')
    plt.close(fig4)
    
    create_comprehensive_figure(explorer, f'{output_dir}/comprehensive.png')
    
    # Get summary stats
    pareto_count = len(explorer.pareto_frontier)
    total_count = len(explorer.design_points)
    best_perf = max(explorer.design_points, key=lambda d: d.performance.throughput_ops_per_sec)
    best_sec = max(explorer.design_points, key=lambda d: d.security.side_channel_resistance)
    
    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>MTU Design Space Explorer</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ 
            font-family: 'Segoe UI', sans-serif;
            background: linear-gradient(135deg, #0c0c0c 0%, #1a1a2e 100%);
            color: #fff;
            min-height: 100vh;
        }}
        .header {{
            background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
            padding: 30px;
            text-align: center;
        }}
        .header h1 {{ font-size: 2.5em; }}
        .container {{ max-width: 1400px; margin: 0 auto; padding: 30px; }}
        .metrics {{
            display: flex;
            justify-content: space-around;
            flex-wrap: wrap;
            margin: 20px 0;
        }}
        .metric {{
            text-align: center;
            padding: 20px;
            background: rgba(102,126,234,0.2);
            border-radius: 10px;
            min-width: 150px;
            margin: 10px;
        }}
        .metric .value {{ font-size: 2.5em; font-weight: bold; color: #667eea; }}
        .metric .label {{ font-size: 0.9em; color: #aaa; }}
        .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(600px, 1fr)); gap: 25px; }}
        .card {{
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            padding: 25px;
            backdrop-filter: blur(10px);
        }}
        .card h2 {{ color: #667eea; margin-bottom: 15px; }}
        .card img {{ width: 100%; border-radius: 10px; }}
        .full-width {{ grid-column: 1 / -1; }}
        .footer {{
            text-align: center;
            padding: 30px;
            color: #666;
            margin-top: 50px;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>📊 MTU Design Space Explorer</h1>
        <p>Interactive Analysis of Performance-Security-Cost Trade-offs</p>
    </div>
    <div class="container">
        <div class="metrics">
            <div class="metric">
                <div class="value">{total_count}</div>
                <div class="label">Designs Explored</div>
            </div>
            <div class="metric">
                <div class="value">{pareto_count}</div>
                <div class="label">Pareto Optimal</div>
            </div>
            <div class="metric">
                <div class="value">{best_perf.performance.throughput_ops_per_sec/1e6:.1f}M</div>
                <div class="label">Max Throughput</div>
            </div>
            <div class="metric">
                <div class="value">{best_sec.security.side_channel_resistance*100:.0f}%</div>
                <div class="label">Max Security</div>
            </div>
        </div>
        <div class="grid">
            <div class="card">
                <h2>🎯 Performance vs Security</h2>
                <img src="perf_vs_security.png" alt="Performance vs Security">
                <p>Trade-off between throughput and side-channel resistance. Pareto-optimal designs marked with stars.</p>
            </div>
            <div class="card">
                <h2>📐 Area vs Performance</h2>
                <img src="area_vs_perf.png" alt="Area vs Performance">
                <p>Silicon area cost vs computational throughput across traversal strategies.</p>
            </div>
            <div class="card">
                <h2>⚡ Energy Efficiency</h2>
                <img src="power_efficiency.png" alt="Power Efficiency">
                <p>Energy consumption per operation across security levels and PE counts.</p>
            </div>
            <div class="card">
                <h2>🛡️ Security Overhead</h2>
                <img src="security_overhead.png" alt="Security Overhead">
                <p>Performance and area overhead of different security protection levels.</p>
            </div>
            <div class="card full-width">
                <h2>🔬 Comprehensive Analysis</h2>
                <img src="comprehensive.png" alt="Comprehensive">
            </div>
        </div>
        <div class="footer">
            <p>MTU Design Space Explorer | PhD Research Project</p>
            <p>Target Advisors: Prof. Siddharth Garg & Prof. Ramesh Karri | NYU Tandon</p>
        </div>
    </div>
</body>
</html>'''
    
    with open(f'{output_dir}/dashboard.html', 'w') as f:
        f.write(html)
    
    print(f"Dashboard created: {output_dir}/dashboard.html")


if __name__ == "__main__":
    explorer = MTUDesignSpaceExplorer()
    explorer.explore_design_space()
    
    output_dir = os.path.join(os.path.dirname(__file__), '..', 'visualizations')
    create_html_dashboard(explorer, output_dir)
