import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

df = pd.read_csv(r'318\GRASP\2205063_3.csv')
df['g_id'] = df['Problem Name'].apply(lambda x: int(x[1:]))
df = df.sort_values('g_id').reset_index(drop=True)

# Define algorithm columns and clean labels
alg_cols = [
    'Simple Randomized',
    'Simple Greedy',
    'Semi-Greedy (alpha=0.5)',
    'Local Search Average Value',
    'GRASP Best Value'
]
labels = ['Randomized', 'Greedy', 'Semi-Greedy', 'Local Search (Avg)', 'GRASP (Best)']
colors = ['#7293cb', '#e1974c', '#84ba5b', '#d65f5f', '#7f7f7f']

means = [df[col].mean() for col in alg_cols]

fig1, ax1 = plt.subplots(figsize=(9, 5.2), dpi=300)
bars = ax1.bar(labels, means, color=colors, width=0.75, edgecolor='none')

ax1.set_title('Overall Average Performance Comparison', fontsize=14, pad=12)
ax1.set_ylabel('Average Cut Weight across 54 Graphs', fontsize=12, labelpad=10)
ax1.set_ylim(0, 9800)

for bar, val in zip(bars, means):
    ax1.text(
        bar.get_x() + bar.get_width() / 2.0, 
        val + 180, 
        f'{val:.1f}', 
        ha='center', 
        va='bottom', 
        fontsize=10.5
    )

ax1.tick_params(axis='both', labelsize=12)
for spine in ax1.spines.values():
    spine.set_linewidth(0.8)
    spine.set_color('black')

ax1.grid(False)
plt.tight_layout()
plt.savefig('1_overall_average_performance.png', dpi=300)
plt.close()

fig2, ax2 = plt.subplots(figsize=(15, 6), dpi=300)
x_all = np.arange(len(df))
markers = ['o', 's', '^', 'd', '*']

for i, col in enumerate(alg_cols):
    ax2.plot(
        x_all, df[col], 
        marker=markers[i], markersize=4, 
        label=labels[i], color=colors[i], 
        alpha=0.85, linewidth=1.5
    )

ax2.set_xticks(x_all[::2])
ax2.set_xticklabels(df['Problem Name'][::2], rotation=45, ha='right', fontsize=9)
ax2.set_xlabel('Graph Instance', fontsize=11, fontweight='bold')
ax2.set_ylabel('Cut Weight Value', fontsize=11, fontweight='bold')
ax2.set_title('MAX-CUT Trajectory across All 54 Benchmark Graphs', fontsize=13, fontweight='bold', pad=10)
ax2.legend(loc='upper right', frameon=True, facecolor='white', framealpha=0.9)
ax2.grid(True, linestyle='--', alpha=0.5)

plt.tight_layout()
plt.savefig('2_trajectory_line_plot.png', dpi=300)
plt.close()


fig3, axes = plt.subplots(5, 1, figsize=(15, 18), sharey=False)

chunks = [
    (0, 10, "Graphs G1 – G10"),
    (10, 20, "Graphs G11 – G20"),
    (20, 30, "Graphs G21 – G30"),
    (30, 40, "Graphs G31 – G40"),
    (40, 54, "Graphs G41 – G54")
]

for idx, (start, end, title) in enumerate(chunks):
    sub_df = df.iloc[start:end]
    ax = axes[idx]
    
    x = np.arange(len(sub_df))
    width = 0.15
    
    for i, col in enumerate(alg_cols):
        ax.bar(x + (i - 2) * width, sub_df[col], width, label=labels[i], color=colors[i])
    
    ax.set_xticks(x)
    ax.set_xticklabels(sub_df['Problem Name'], fontsize=10, fontweight='bold')
    ax.set_ylabel('Cut Weight', fontsize=10, fontweight='bold')
    ax.set_title(title, fontsize=11, fontweight='bold', loc='left', pad=4)
    ax.grid(axis='y', linestyle='--', alpha=0.5)
    
    if idx == 0:
        ax.legend(loc='upper right', frameon=True, facecolor='white', framealpha=0.9, fontsize=10)

plt.suptitle("MAX-CUT Benchmark: Full 54-Graph Performance Comparison", fontsize=15, fontweight='bold', y=0.995)
plt.tight_layout()
plt.savefig('3_faceted_grouped_bar_chart.png', dpi=300)
plt.close()

print("All 3 graphs created and saved successfully.")