"""
Hardware Trojan Visualization Suite
====================================

Creates visualizations for demonstrating hardware Trojan
attacks and detection methods for ZKP accelerators.
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Circle
import matplotlib.gridspec as gridspec
import os


plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'font.size': 10,
    'axes.labelsize': 11,
    'axes.titlesize': 13,
    'figure.dpi': 150,
})


def create_trojan_taxonomy_diagram(ax=None):
    """Create a visual taxonomy of Trojans targeting ZKP accelerators."""
    if ax is None:
        fig, ax = plt.subplots(figsize=(14, 10))
    
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 10)
    ax.axis('off')
    
    colors = {
        'root': '#2c3e50',
        'type': '#e74c3c',
        'trigger': '#3498db',
        'payload': '#2ecc71',
        'impact': '#f39c12'
    }
    
    ax.text(7, 9.5, 'Hardware Trojan Taxonomy for ZKP Accelerators',
            ha='center', fontsize=16, fontweight='bold')
    
    root = FancyBboxPatch((5.5, 8), 3, 0.8, boxstyle="round,pad=0.1",
                          facecolor=colors['root'], edgecolor='black', linewidth=2)
    ax.add_patch(root)
    ax.text(7, 8.4, 'ZKP HW Trojans', ha='center', va='center', color='white', fontweight='bold')
    
    trojan_types = [
        ('Witness\nExfiltration', 1.5, 6),
        ('Proof\nCorruption', 4.5, 6),
        ('Denial of\nService', 7.5, 6),
        ('Bias\nInjection', 10.5, 6)
    ]
    
    for name, x, y in trojan_types:
        box = FancyBboxPatch((x - 0.8, y), 1.6, 1, boxstyle="round,pad=0.05",
                             facecolor=colors['type'], edgecolor='black')
        ax.add_patch(box)
        ax.text(x, y + 0.5, name, ha='center', va='center', color='white', fontsize=9)
        ax.plot([x, 7], [y + 1, 8], 'k-', linewidth=1.5)
    
    triggers = [
        ('Counter', 1, 4),
        ('Pattern', 3, 4),
        ('Rare Event', 5, 4),
        ('Time-based', 7, 4),
        ('Always-On', 9, 4),
        ('Temperature', 11, 4)
    ]
    
    ax.text(6, 5.3, 'Trigger Mechanisms', ha='center', fontsize=11, fontweight='bold')
    
    for name, x, y in triggers:
        box = FancyBboxPatch((x - 0.6, y), 1.2, 0.7, boxstyle="round,pad=0.03",
                             facecolor=colors['trigger'], edgecolor='black')
        ax.add_patch(box)
        ax.text(x, y + 0.35, name, ha='center', va='center', color='white', fontsize=8)
    
    impacts = [
        ('Power\nSide-Channel', 2, 2, 'Leaks witness\nthrough power'),
        ('Output\nCorruption', 5, 2, 'Invalid proofs\ngenerated'),
        ('System\nHang', 8, 2, 'DoS on\nprover'),
        ('Statistical\nBias', 11, 2, 'Subtle output\nmanipulation')
    ]
    
    ax.text(6, 3.3, 'Payloads & Impacts', ha='center', fontsize=11, fontweight='bold')
    
    for name, x, y, desc in impacts:
        box = FancyBboxPatch((x - 0.7, y), 1.4, 1, boxstyle="round,pad=0.03",
                             facecolor=colors['payload'], edgecolor='black')
        ax.add_patch(box)
        ax.text(x, y + 0.65, name, ha='center', va='center', color='white', fontsize=8, fontweight='bold')
        ax.text(x, y + 0.25, desc, ha='center', va='center', fontsize=6)
    
    ax.text(13, 2.5, 'Detection\nDifficulty', ha='center', fontsize=9, fontweight='bold')
    
    diff_colors = ['#27ae60', '#f1c40f', '#e67e22', '#e74c3c']
    diff_labels = ['Easy', 'Medium', 'Hard', 'V.Hard']
    for i, (c, l) in enumerate(zip(diff_colors, diff_labels)):
        circle = Circle((13, 1.8 - i * 0.4), 0.15, facecolor=c, edgecolor='black')
        ax.add_patch(circle)
        ax.text(13.3, 1.8 - i * 0.4, l, va='center', fontsize=8)
    
    return ax


def plot_trojan_timeline(num_operations=500, trigger_point=100, ax=None):
    """Visualize Trojan activation timeline."""
    if ax is None:
        fig, ax = plt.subplots(figsize=(12, 5))
    
    time = np.arange(num_operations)
    
    normal_power = np.random.normal(1, 0.1, num_operations)
    trojan_power = normal_power.copy()
    
    for i in range(trigger_point, num_operations):
        if (i - trigger_point) % 32 < 1:
            trojan_power[i] += 0.3
    
    ax.fill_between(time, 0, normal_power, alpha=0.3, color='green', label='Normal operation')
    ax.plot(time, trojan_power, 'b-', linewidth=0.5, alpha=0.7)
    
    ax.axvline(x=trigger_point, color='red', linestyle='--', linewidth=2, label='Trojan triggered')
    ax.fill_between(time[trigger_point:], 0, 0.1, alpha=0.2, color='red')
    
    exfil_points = [i for i in range(trigger_point, num_operations) if (i - trigger_point) % 32 < 1]
    ax.scatter(exfil_points, trojan_power[exfil_points], color='red', s=30,
               zorder=5, label='Data exfiltration')
    
    ax.set_xlabel('Operation Number', fontsize=11)
    ax.set_ylabel('Power Consumption (normalized)', fontsize=11)
    ax.set_title('Trojan Activation Timeline - Witness Exfiltration Attack', fontsize=13, fontweight='bold')
    ax.legend(loc='upper right')
    ax.set_xlim(0, num_operations)
    ax.set_ylim(0, 2)
    
    ax.annotate('Trojan armed\nafter 100 ops', xy=(trigger_point, 1.5),
                xytext=(trigger_point + 50, 1.7),
                arrowprops=dict(arrowstyle='->', color='red'),
                fontsize=9, color='red')
    
    return ax


def plot_detection_comparison(ax=None):
    """Compare detection rates for different Trojan types and methods."""
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 6))
    
    trojan_types = ['Witness\nLeak', 'Proof\nCorrupt', 'DoS', 'Bias\nInject']
    
    detection_matrix = np.array([
        [0.85, 0.60, 0.30, 0.70],
        [0.40, 0.20, 0.95, 0.15],
        [0.10, 0.90, 0.80, 0.40],
        [0.20, 0.30, 0.10, 0.95],
    ])
    
    x = np.arange(len(trojan_types))
    width = 0.2
    
    detection_methods = ['Power\nAnalysis', 'Timing\nAnalysis', 'Output\nValidation', 'Statistical\nTesting']
    colors = ['#e74c3c', '#3498db', '#2ecc71', '#f39c12']
    
    for i, (method, color) in enumerate(zip(detection_methods, colors)):
        ax.bar(x + i * width - 1.5 * width, detection_matrix[i], width,
               label=method, color=color, edgecolor='black', linewidth=0.5)
    
    ax.set_xlabel('Trojan Type', fontsize=11)
    ax.set_ylabel('Detection Rate', fontsize=11)
    ax.set_title('Detection Effectiveness by Trojan Type and Method', fontsize=13, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(trojan_types)
    ax.legend(loc='upper right', ncol=2)
    ax.set_ylim(0, 1.1)
    
    ax.axhline(y=0.9, color='green', linestyle=':', alpha=0.7)
    
    return ax


def plot_exfiltration_reconstruction(witness=0x12345678, leaked_bits=None, ax=None):
    """Visualize witness reconstruction from exfiltrated bits."""
    if ax is None:
        fig, ax = plt.subplots(figsize=(12, 6))
    
    if leaked_bits is None:
        leaked_bits = [(witness >> i) & 1 for i in range(32)]
    
    bit_positions = np.arange(32)
    true_bits = [(witness >> i) & 1 for i in range(32)]
    
    colors = ['#e74c3c' if b == 1 else '#3498db' for b in true_bits]
    ax.bar(bit_positions - 0.2, [1] * 32, 0.35, color=colors, edgecolor='black',
           label='True witness', alpha=0.6)
    
    recovered_colors = ['#27ae60' if l == t else '#e74c3c'
                        for l, t in zip(leaked_bits, true_bits)]
    ax.bar(bit_positions + 0.2, [0.8] * 32, 0.35, color=recovered_colors, edgecolor='black',
           label='Recovered bits', alpha=0.8)
    
    ax.set_xlabel('Bit Position', fontsize=11)
    ax.set_ylabel('Bit Value', fontsize=11)
    ax.set_title(f'Witness Recovery: True=0x{witness:08X}', fontsize=13, fontweight='bold')
    ax.set_xticks(bit_positions[::4])
    ax.set_xlim(-1, 32)
    
    binary_str = f'{witness:032b}'
    ax.text(16, 1.15, f'Binary: {binary_str[:16]}', ha='center', fontsize=9, family='monospace')
    ax.text(16, 1.05, f'        {binary_str[16:]}', ha='center', fontsize=9, family='monospace')
    
    accuracy = sum(l == t for l, t in zip(leaked_bits, true_bits)) / 32
    ax.text(16, -0.2, f'Recovery Accuracy: {accuracy * 100:.1f}%', ha='center', fontsize=11, fontweight='bold')
    
    legend_elements = [
        mpatches.Patch(facecolor='#e74c3c', edgecolor='black', label='Bit = 1'),
        mpatches.Patch(facecolor='#3498db', edgecolor='black', label='Bit = 0'),
        mpatches.Patch(facecolor='#27ae60', edgecolor='black', label='Correct recovery'),
    ]
    ax.legend(handles=legend_elements, loc='upper right')
    
    return ax


def create_comprehensive_trojan_figure(save_path=None):
    """Create comprehensive figure with all Trojan visualizations."""
    fig = plt.figure(figsize=(16, 14))
    gs = gridspec.GridSpec(3, 2, height_ratios=[1.2, 1, 1], hspace=0.35, wspace=0.3)
    
    ax1 = fig.add_subplot(gs[0, :])
    create_trojan_taxonomy_diagram(ax1)
    ax1.text(-0.02, 1.02, 'A', transform=ax1.transAxes, fontsize=16, fontweight='bold')
    
    ax2 = fig.add_subplot(gs[1, 0])
    plot_trojan_timeline(ax=ax2)
    ax2.text(-0.1, 1.05, 'B', transform=ax2.transAxes, fontsize=16, fontweight='bold')
    
    ax3 = fig.add_subplot(gs[1, 1])
    plot_detection_comparison(ax=ax3)
    ax3.text(-0.1, 1.05, 'C', transform=ax3.transAxes, fontsize=16, fontweight='bold')
    
    ax4 = fig.add_subplot(gs[2, 0])
    plot_exfiltration_reconstruction(ax=ax4)
    ax4.text(-0.1, 1.05, 'D', transform=ax4.transAxes, fontsize=16, fontweight='bold')
    
    ax5 = fig.add_subplot(gs[2, 1], projection='polar')
    
    categories = ['Confidentiality', 'Integrity', 'Availability', 'Detectability']
    trojans = {
        'Witness Exfil': [0.95, 0.1, 0.1, 0.6],
        'Proof Corrupt': [0.1, 0.9, 0.2, 0.4],
        'DoS Attack': [0.1, 0.1, 0.95, 0.8],
        'Bias Inject': [0.3, 0.7, 0.1, 0.2]
    }
    
    angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist()
    angles += angles[:1]
    
    colors = ['#e74c3c', '#3498db', '#2ecc71', '#f39c12']
    for (name, values), color in zip(trojans.items(), colors):
        values = values + values[:1]
        ax5.plot(angles, values, 'o-', linewidth=2, label=name, color=color)
        ax5.fill(angles, values, alpha=0.15, color=color)
    
    ax5.set_xticks(angles[:-1])
    ax5.set_xticklabels(categories, fontsize=9)
    ax5.set_ylim(0, 1)
    ax5.set_title('E. Trojan Impact Analysis', fontsize=13, fontweight='bold', y=1.1)
    ax5.legend(loc='upper right', bbox_to_anchor=(1.35, 1), fontsize=8)
    
    fig.suptitle('Hardware Trojans in ZKP Accelerators: Taxonomy, Detection, and Impact',
                 fontsize=16, fontweight='bold', y=0.98)
    
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight', facecolor='white')
        print(f"Figure saved to: {save_path}")
    
    plt.close(fig)
    return fig


def create_html_dashboard(output_dir='visualizations'):
    """Create interactive HTML dashboard for Trojan analysis."""
    os.makedirs(output_dir, exist_ok=True)
    
    fig1, _ = plt.subplots(figsize=(14, 10))
    create_trojan_taxonomy_diagram(fig1.gca())
    fig1.savefig(f'{output_dir}/taxonomy.png', dpi=150, bbox_inches='tight')
    plt.close(fig1)
    
    fig2, ax2 = plt.subplots(figsize=(12, 5))
    plot_trojan_timeline(ax=ax2)
    fig2.savefig(f'{output_dir}/timeline.png', dpi=150, bbox_inches='tight')
    plt.close(fig2)
    
    fig3, ax3 = plt.subplots(figsize=(10, 6))
    plot_detection_comparison(ax=ax3)
    fig3.savefig(f'{output_dir}/detection.png', dpi=150, bbox_inches='tight')
    plt.close(fig3)
    
    fig4, ax4 = plt.subplots(figsize=(12, 6))
    plot_exfiltration_reconstruction(ax=ax4)
    fig4.savefig(f'{output_dir}/exfiltration.png', dpi=150, bbox_inches='tight')
    plt.close(fig4)
    
    create_comprehensive_trojan_figure(f'{output_dir}/comprehensive.png')
    
    html = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Hardware Trojan Analysis - ZKP Accelerators</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { 
            font-family: 'Segoe UI', sans-serif;
            background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
            color: #fff;
            min-height: 100vh;
        }
        .header {
            background: rgba(0,0,0,0.3);
            padding: 30px;
            text-align: center;
        }
        .header h1 { font-size: 2.5em; }
        .container { max-width: 1400px; margin: 0 auto; padding: 30px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(600px, 1fr)); gap: 25px; }
        .card {
            background: rgba(255,255,255,0.1);
            border-radius: 15px;
            padding: 25px;
            backdrop-filter: blur(10px);
        }
        .card h2 { color: #ffd700; margin-bottom: 15px; }
        .card img { width: 100%; border-radius: 10px; }
        .full-width { grid-column: 1 / -1; }
        .alert-box {
            background: rgba(231,76,60,0.3);
            border-left: 4px solid #e74c3c;
            padding: 15px;
            margin: 20px 0;
            border-radius: 5px;
        }
        .footer {
            text-align: center;
            padding: 30px;
            color: #aaa;
            border-top: 1px solid rgba(255,255,255,0.1);
            margin-top: 50px;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🔓 Hardware Trojan Analysis</h1>
        <p>Security Assessment of ZKP Accelerators Against Supply Chain Attacks</p>
    </div>
    <div class="container">
        <div class="alert-box">
            <strong>⚠️ Critical Finding:</strong> ZKP accelerators are vulnerable to hardware Trojans 
            that can exfiltrate secret witnesses, compromise proof integrity, or cause denial of service.
        </div>
        <div class="grid">
            <div class="card full-width">
                <h2>📊 Trojan Taxonomy</h2>
                <img src="taxonomy.png" alt="Taxonomy">
            </div>
            <div class="card">
                <h2>⏱️ Attack Timeline</h2>
                <img src="timeline.png" alt="Timeline">
            </div>
            <div class="card">
                <h2>🔍 Detection Methods</h2>
                <img src="detection.png" alt="Detection">
            </div>
            <div class="card full-width">
                <h2>🔐 Witness Exfiltration Demo</h2>
                <img src="exfiltration.png" alt="Exfiltration">
            </div>
            <div class="card full-width">
                <h2>🔬 Comprehensive Analysis</h2>
                <img src="comprehensive.png" alt="Comprehensive">
            </div>
        </div>
        <div class="footer">
            <p>Research Project | Target Advisors: Prof. Ramesh Karri & Prof. Siddharth Garg | NYU Tandon</p>
        </div>
    </div>
</body>
</html>'''
    
    with open(f'{output_dir}/dashboard.html', 'w') as f:
        f.write(html)
    
    print(f"Dashboard created: {output_dir}/dashboard.html")


if __name__ == "__main__":
    output_dir = os.path.join(os.path.dirname(__file__), '..', 'visualizations')
    create_html_dashboard(output_dir)
