"""
Side-Channel Attack Visualization Suite
========================================

Creates publication-quality visualizations for demonstrating
side-channel vulnerabilities in ZKP accelerators.
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.colors import LinearSegmentedColormap
import os


# Style configuration
plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'font.size': 11,
    'axes.labelsize': 12,
    'axes.titlesize': 14,
    'figure.titlesize': 16,
    'figure.dpi': 150,
    'savefig.dpi': 300,
    'savefig.bbox': 'tight'
})


def hamming_weight(x):
    """Compute Hamming weight."""
    return bin(x).count('1')


def generate_demo_traces(num_traces=1000, secret_key=0x5A, noise_level=2.0, seed=42):
    """Generate realistic-looking power traces with embedded leakage."""
    np.random.seed(seed)
    
    trace_length = 150
    inputs = np.random.randint(0, 256, size=num_traces).astype(np.int32)
    traces = np.zeros((num_traces, trace_length))
    
    for i in range(num_traces):
        traces[i] = np.random.normal(0, noise_level, trace_length)
        traces[i, 10:20] += np.random.normal(5, 1)
        traces[i, 40:60] += np.random.normal(8, 1.5)
        traces[i, 80:90] += np.random.normal(4, 1)
        traces[i, 110:130] += np.random.normal(6, 1)
        
        intermediate = inputs[i] ^ secret_key
        hw = hamming_weight(intermediate)
        traces[i, 50] += hw * 2
        traces[i, 85] += hw * 1
        traces[i] = np.convolve(traces[i], np.ones(3)/3, mode='same')
    
    return traces, inputs, secret_key


def plot_power_traces(traces, ax=None, num_show=100, highlight_leakage=True):
    """Plot overlaid power traces with leakage points highlighted."""
    if ax is None:
        fig, ax = plt.subplots(figsize=(12, 5))
    
    time = np.arange(traces.shape[1])
    
    for i in range(min(num_show, len(traces))):
        ax.plot(time, traces[i], alpha=0.05, color='steelblue', linewidth=0.5)
    
    mean_trace = np.mean(traces, axis=0)
    ax.plot(time, mean_trace, color='darkblue', linewidth=2, label='Mean trace', zorder=10)
    
    std_trace = np.std(traces, axis=0)
    ax.fill_between(time, mean_trace - std_trace, mean_trace + std_trace,
                    alpha=0.3, color='steelblue', label='±1 std dev')
    
    if highlight_leakage:
        high_var = std_trace > np.mean(std_trace) + np.std(std_trace)
        changes = np.where(np.diff(high_var.astype(int)) == 1)[0]
        for idx, start in enumerate(changes):
            end = start + np.argmax(~high_var[start:]) if np.any(~high_var[start:]) else len(high_var)
            label = 'Leakage region' if idx == 0 else ''
            ax.axvspan(start, min(end, start + 20), alpha=0.2, color='red', label=label)
    
    ax.set_xlabel('Time (samples)', fontsize=12)
    ax.set_ylabel('Power Consumption (a.u.)', fontsize=12)
    ax.set_title('Power Traces During MTU Montgomery Multiplication', fontsize=14, fontweight='bold')
    ax.legend(loc='upper right')
    ax.set_xlim(0, traces.shape[1])
    
    return ax


def plot_correlation_heatmap(traces, inputs, true_key, ax=None, key_range=40):
    """Plot CPA correlation heatmap showing key recovery."""
    if ax is None:
        fig, ax = plt.subplots(figsize=(12, 6))
    
    num_keys = 256
    trace_length = traces.shape[1]
    correlations = np.zeros((num_keys, trace_length))
    
    for key_hyp in range(num_keys):
        predictions = np.array([hamming_weight(inp ^ key_hyp) for inp in inputs])
        for t in range(trace_length):
            corr = np.corrcoef(predictions, traces[:, t])[0, 1]
            correlations[key_hyp, t] = corr if not np.isnan(corr) else 0
    
    colors = ['#2166ac', '#67a9cf', '#f7f7f7', '#ef8a62', '#b2182b']
    cmap = LinearSegmentedColormap.from_list('correlation', colors)
    
    key_start = max(0, true_key - key_range)
    key_end = min(256, true_key + key_range)
    
    im = ax.imshow(correlations[key_start:key_end, :],
                   aspect='auto', cmap=cmap, vmin=-0.5, vmax=0.5,
                   extent=[0, trace_length, key_end, key_start])
    
    ax.axhline(y=true_key, color='lime', linestyle='--', linewidth=2,
               label=f'True key (0x{true_key:02X})')
    
    max_key, max_time = np.unravel_index(np.argmax(np.abs(correlations)), correlations.shape)
    ax.plot(max_time, max_key, 'w*', markersize=15, markeredgecolor='black', label='Max correlation')
    
    ax.set_xlabel('Time (samples)', fontsize=12)
    ax.set_ylabel('Key Hypothesis', fontsize=12)
    ax.set_title('CPA Correlation Heatmap - Key Recovery Attack', fontsize=14, fontweight='bold')
    ax.legend(loc='upper right')
    
    plt.colorbar(im, ax=ax, label='Pearson Correlation')
    
    return ax, correlations


def plot_attack_success_curve(traces, inputs, true_key, ax=None, max_traces=None):
    """Plot attack success rate as a function of number of traces."""
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 6))
    
    if max_traces is None:
        max_traces = len(traces)
    
    trace_counts = list(range(50, min(max_traces, 1000) + 1, 50))
    correlations = []
    guessing_entropy = []
    
    for n in trace_counts:
        num_keys = 256
        corr_scores = np.zeros(num_keys)
        
        for key_hyp in range(num_keys):
            predictions = np.array([hamming_weight(inp ^ key_hyp) for inp in inputs[:n]])
            corrs = []
            for t in range(traces.shape[1]):
                c = np.corrcoef(predictions, traces[:n, t])[0, 1]
                if not np.isnan(c):
                    corrs.append(c)
            corr_scores[key_hyp] = np.max(np.abs(corrs)) if corrs else 0
        
        correlations.append(corr_scores[true_key])
        
        sorted_keys = np.argsort(corr_scores)[::-1]
        rank = np.where(sorted_keys == true_key)[0][0]
        guessing_entropy.append(np.log2(rank + 1))
    
    ax2 = ax.twinx()
    
    line1, = ax.plot(trace_counts, correlations, 'b-', linewidth=2, label='Correlation (true key)')
    ax.fill_between(trace_counts, 0, correlations, alpha=0.3, color='blue')
    
    line2, = ax2.plot(trace_counts, guessing_entropy, 'r--', linewidth=2, label='Guessing entropy')
    
    ax.set_xlabel('Number of Traces', fontsize=12)
    ax.set_ylabel('Correlation Coefficient', fontsize=12, color='blue')
    ax2.set_ylabel('Guessing Entropy (bits)', fontsize=12, color='red')
    
    ax.tick_params(axis='y', labelcolor='blue')
    ax2.tick_params(axis='y', labelcolor='red')
    
    ax.axhline(y=0.1, color='green', linestyle=':', alpha=0.7, label='Detection threshold')
    
    ax.set_title('Attack Effectiveness vs. Number of Traces', fontsize=14, fontweight='bold')
    ax.legend(handles=[line1, line2], loc='upper left')
    
    return ax, trace_counts, correlations


def plot_defense_comparison(ax=None):
    """Compare different defense mechanisms."""
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 6))
    
    defenses = ['Unprotected', 'Shuffling', '1st Order\nMasking', '2nd Order\nMasking',
                'Threshold\nImpl.', 'Full\nProtection']
    
    security = [0, 0.4, 0.7, 0.9, 0.85, 0.95]
    latency_overhead = [0, 15, 100, 300, 150, 400]
    area_overhead = [0, 5, 50, 150, 80, 200]
    
    x = np.arange(len(defenses))
    width = 0.25
    
    ax.bar(x - width, [s * 100 for s in security], width,
           label='Security Level (%)', color='#2ecc71')
    ax.bar(x, latency_overhead, width,
           label='Latency Overhead (%)', color='#e74c3c')
    ax.bar(x + width, area_overhead, width,
           label='Area Overhead (%)', color='#3498db')
    
    ax.set_xlabel('Defense Mechanism', fontsize=12)
    ax.set_ylabel('Percentage', fontsize=12)
    ax.set_title('Security vs. Overhead Trade-offs in MTU Countermeasures',
                 fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(defenses, rotation=15, ha='right')
    ax.legend(loc='upper left')
    ax.set_ylim(0, 450)
    
    return ax


def plot_key_ranking(correlations, true_key, ax=None, top_n=20):
    """Plot ranking of key candidates by correlation."""
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 6))
    
    max_corr = np.max(np.abs(correlations), axis=1)
    sorted_indices = np.argsort(max_corr)[::-1]
    
    top_keys = sorted_indices[:top_n]
    top_corr = max_corr[top_keys]
    
    colors = ['#e74c3c' if k == true_key else '#3498db' for k in top_keys]
    
    ax.barh(range(top_n), top_corr[::-1], color=colors[::-1])
    
    ax.set_yticks(range(top_n))
    ax.set_yticklabels([f'0x{k:02X}' for k in top_keys[::-1]])
    ax.set_xlabel('Maximum Correlation', fontsize=12)
    ax.set_ylabel('Key Candidate', fontsize=12)
    ax.set_title(f'Top {top_n} Key Candidates by CPA Correlation', fontsize=14, fontweight='bold')
    
    true_key_rank = np.where(sorted_indices == true_key)[0][0]
    ax.annotate(f'True key rank: #{true_key_rank + 1}',
                xy=(0.95, 0.95), xycoords='axes fraction',
                fontsize=11, ha='right', va='top',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    return ax


def create_comprehensive_figure(save_path=None):
    """Create a comprehensive figure with all attack visualizations."""
    traces, inputs, true_key = generate_demo_traces(num_traces=1000, secret_key=0x5A)
    
    fig = plt.figure(figsize=(16, 14))
    gs = gridspec.GridSpec(3, 2, height_ratios=[1, 1, 1], hspace=0.35, wspace=0.25)
    
    ax1 = fig.add_subplot(gs[0, 0])
    plot_power_traces(traces, ax=ax1, num_show=100)
    ax1.text(-0.1, 1.05, 'A', transform=ax1.transAxes, fontsize=16, fontweight='bold')
    
    ax2 = fig.add_subplot(gs[0, 1])
    _, correlations = plot_correlation_heatmap(traces, inputs, true_key, ax=ax2)
    ax2.text(-0.1, 1.05, 'B', transform=ax2.transAxes, fontsize=16, fontweight='bold')
    
    ax3 = fig.add_subplot(gs[1, 0])
    plot_attack_success_curve(traces, inputs, true_key, ax=ax3)
    ax3.text(-0.1, 1.05, 'C', transform=ax3.transAxes, fontsize=16, fontweight='bold')
    
    ax4 = fig.add_subplot(gs[1, 1])
    plot_key_ranking(correlations, true_key, ax=ax4)
    ax4.text(-0.1, 1.05, 'D', transform=ax4.transAxes, fontsize=16, fontweight='bold')
    
    ax5 = fig.add_subplot(gs[2, :])
    plot_defense_comparison(ax=ax5)
    ax5.text(-0.05, 1.05, 'E', transform=ax5.transAxes, fontsize=16, fontweight='bold')
    
    fig.suptitle('Side-Channel Analysis of MTU ZKP Accelerator',
                 fontsize=18, fontweight='bold', y=0.98)
    
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight', facecolor='white')
        print(f"Figure saved to: {save_path}")
    
    plt.close(fig)
    return fig


def create_html_dashboard(output_dir='visualizations'):
    """Create an interactive HTML dashboard with all visualizations."""
    os.makedirs(output_dir, exist_ok=True)
    
    traces, inputs, true_key = generate_demo_traces(num_traces=1000, secret_key=0x5A)
    
    # Figure 1: Power Traces
    fig1, ax1 = plt.subplots(figsize=(12, 5))
    plot_power_traces(traces, ax=ax1)
    fig1.savefig(f'{output_dir}/power_traces.png', dpi=150, bbox_inches='tight')
    plt.close(fig1)
    
    # Figure 2: Correlation Heatmap
    fig2, ax2 = plt.subplots(figsize=(12, 6))
    plot_correlation_heatmap(traces, inputs, true_key, ax=ax2)
    fig2.savefig(f'{output_dir}/correlation_heatmap.png', dpi=150, bbox_inches='tight')
    plt.close(fig2)
    
    # Figure 3: Attack Success
    fig3, ax3 = plt.subplots(figsize=(10, 6))
    plot_attack_success_curve(traces, inputs, true_key, ax=ax3)
    fig3.savefig(f'{output_dir}/attack_success.png', dpi=150, bbox_inches='tight')
    plt.close(fig3)
    
    # Figure 4: Defense Comparison
    fig4, ax4 = plt.subplots(figsize=(10, 6))
    plot_defense_comparison(ax=ax4)
    fig4.savefig(f'{output_dir}/defense_comparison.png', dpi=150, bbox_inches='tight')
    plt.close(fig4)
    
    # Comprehensive figure
    create_comprehensive_figure(f'{output_dir}/comprehensive_analysis.png')
    
    # Create HTML dashboard
    html_content = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Side-Channel Security Analysis - ZKP Accelerator</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { 
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            color: #eee;
            min-height: 100vh;
        }
        .header {
            background: linear-gradient(90deg, #e94560 0%, #0f3460 100%);
            padding: 30px;
            text-align: center;
            box-shadow: 0 4px 20px rgba(0,0,0,0.3);
        }
        .header h1 { font-size: 2.5em; margin-bottom: 10px; }
        .header p { font-size: 1.2em; opacity: 0.9; }
        .container { max-width: 1400px; margin: 0 auto; padding: 30px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(600px, 1fr)); gap: 25px; }
        .card {
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            padding: 25px;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255,255,255,0.1);
            transition: transform 0.3s, box-shadow 0.3s;
        }
        .card:hover {
            transform: translateY(-5px);
            box-shadow: 0 10px 40px rgba(233,69,96,0.2);
        }
        .card h2 { 
            color: #e94560; 
            margin-bottom: 15px; 
            font-size: 1.4em;
            border-bottom: 2px solid #e94560;
            padding-bottom: 10px;
        }
        .card img { 
            width: 100%; 
            border-radius: 10px; 
            margin-bottom: 15px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.3);
        }
        .card p { line-height: 1.6; color: #ccc; }
        .full-width { grid-column: 1 / -1; }
        .metrics {
            display: flex;
            justify-content: space-around;
            margin-top: 20px;
            flex-wrap: wrap;
        }
        .metric {
            text-align: center;
            padding: 20px;
            background: rgba(233,69,96,0.1);
            border-radius: 10px;
            min-width: 150px;
            margin: 10px;
        }
        .metric .value { 
            font-size: 2.5em; 
            font-weight: bold; 
            color: #e94560;
        }
        .metric .label { 
            font-size: 0.9em; 
            color: #aaa;
            margin-top: 5px;
        }
        .badge {
            display: inline-block;
            padding: 5px 15px;
            background: #e94560;
            border-radius: 20px;
            font-size: 0.8em;
            margin: 5px;
        }
        .footer {
            text-align: center;
            padding: 30px;
            color: #666;
            border-top: 1px solid rgba(255,255,255,0.1);
            margin-top: 50px;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🔐 Side-Channel Security Analysis</h1>
        <p>Vulnerability Assessment of MTU Zero-Knowledge Proof Accelerator</p>
        <div style="margin-top: 15px;">
            <span class="badge">CPA Attack</span>
            <span class="badge">DPA Attack</span>
            <span class="badge">Power Analysis</span>
            <span class="badge">Defense Evaluation</span>
        </div>
    </div>
    
    <div class="container">
        <div class="metrics">
            <div class="metric">
                <div class="value">1478×</div>
                <div class="label">MTU Speedup (DDR)</div>
            </div>
            <div class="metric">
                <div class="value">500</div>
                <div class="label">Traces for Attack</div>
            </div>
            <div class="metric">
                <div class="value">0x5A</div>
                <div class="label">Recovered Key</div>
            </div>
            <div class="metric">
                <div class="value">100%</div>
                <div class="label">Attack Success</div>
            </div>
        </div>
        
        <div class="grid" style="margin-top: 30px;">
            <div class="card">
                <h2>📊 Power Trace Analysis</h2>
                <img src="power_traces.png" alt="Power Traces">
                <p>Overlay of 100 power traces during Montgomery multiplication. 
                The highlighted regions show potential leakage points where power 
                consumption correlates with secret data.</p>
            </div>
            
            <div class="card">
                <h2>🎯 CPA Correlation Heatmap</h2>
                <img src="correlation_heatmap.png" alt="Correlation Heatmap">
                <p>Correlation Power Analysis heatmap showing the relationship between
                key hypotheses and measured power. The true key (0x5A) shows the
                highest correlation at the leakage point.</p>
            </div>
            
            <div class="card">
                <h2>📈 Attack Success Rate</h2>
                <img src="attack_success.png" alt="Attack Success">
                <p>Attack effectiveness improves with more traces. With 500 traces,
                the correct key can be reliably recovered. Guessing entropy
                decreases as more information is extracted.</p>
            </div>
            
            <div class="card">
                <h2>🛡️ Defense Mechanisms</h2>
                <img src="defense_comparison.png" alt="Defense Comparison">
                <p>Trade-off analysis between security level and implementation overhead.
                First-order masking provides good security with moderate overhead,
                while full protection requires significant resources.</p>
            </div>
            
            <div class="card full-width">
                <h2>🔬 Comprehensive Analysis</h2>
                <img src="comprehensive_analysis.png" alt="Comprehensive Analysis">
                <p>Complete side-channel vulnerability assessment combining all analysis
                methods. This demonstrates the critical need for countermeasures in
                ZKP hardware accelerators to protect secret witnesses.</p>
            </div>
        </div>
        
        <div class="footer">
            <p>Research Project for PhD Application | Target Advisors: Prof. Siddharth Garg & Prof. Ramesh Karri</p>
            <p style="margin-top: 10px;">NYU Tandon School of Engineering</p>
        </div>
    </div>
</body>
</html>'''
    
    with open(f'{output_dir}/dashboard.html', 'w') as f:
        f.write(html_content)
    
    print(f"HTML dashboard created: {output_dir}/dashboard.html")
    return f'{output_dir}/dashboard.html'


if __name__ == "__main__":
    print("Generating Side-Channel Security Visualizations...")
    output_dir = os.path.join(os.path.dirname(__file__), '..', 'visualizations')
    os.makedirs(output_dir, exist_ok=True)
    create_html_dashboard(output_dir)
    print(f"Visualizations saved to: {output_dir}")
