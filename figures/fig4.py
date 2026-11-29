import matplotlib.pyplot as plt
import numpy as np

# Data from your table
num_ues = [20, 30, 40, 50, 60]
num_uavs = [1, 1, 2, 2, 2]
max_ues_per_uav = [39, 39, 39, 39, 39]
third_curve = [2, 3, 4, 5, 6]

# Create a figure and axis with dual y-axes
fig, ax1 = plt.subplots(figsize=(8, 6))

# Plot Number of UAVs on the left y-axis (blue)
ax1.plot(num_ues, num_uavs, 'b-o', label='Number of UAVs ($K_{max}$)')
# Plot third curve on the left y-axis (green)
ax1.plot(num_ues, third_curve, 'g--^', label=r'Number of UAVs with $n^{\text{MAX}}_k$ (baseline)')

ax1.set_xlabel('Number of UEs (N)', fontsize=16, fontweight='bold')
ax1.set_ylabel('Number of UAVs / Additional Metric', color='k', fontsize=16, fontweight='bold')
ax1.tick_params(axis='y', labelcolor='k')
ax1.grid(True)
ax1.set_xticks(num_ues)

# Add data labels for Number of UAVs
for i, txt in enumerate(num_uavs):
    ax1.annotate(txt, (num_ues[i], num_uavs[i]), textcoords="offset points", xytext=(0,10), ha='center', color='b')

# Add data labels for third curve
for i, txt in enumerate(third_curve):
    ax1.annotate(txt, (num_ues[i], third_curve[i]), textcoords="offset points", xytext=(0,-15), ha='center', color='g')

# Create a second y-axis for Max_UES/UAV (red)
ax2 = ax1.twinx()
ax2.plot(num_ues, max_ues_per_uav, 'r-s', label=r'Maximum UEs/UAV ($n^{\text{MAX}}_k$)')
ax2.set_ylabel(r'Maximum UEs/UAV ($n^{\text{MAX}}_k$)', color='r', fontsize=16, fontweight='bold')
ax2.tick_params(axis='y', labelcolor='r')
ax2.set_ylim(35, max(max_ues_per_uav) + 5)

# Add data labels for Max_UES/UAV
for i, txt in enumerate(max_ues_per_uav):
    ax2.annotate(txt, (num_ues[i], max_ues_per_uav[i]), textcoords="offset points", xytext=(0,10), ha='center', color='r')

# Combine legends from both y-axes
lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper left', fontsize=12)

# Save the plot
plt.tight_layout()
plt.savefig('4.png', dpi=300)
plt.show()
