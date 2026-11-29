import matplotlib.pyplot as plt
import numpy as np

# Data from your table
traffic_demand = [6.5, 13, 19.5, 26, 39, 52]
num_uavs = [1, 1, 1, 1, 2, 5]
max_ues_per_uav = [39, 31, 27, 22, 16, 13]
baseline_uavs = [2] * len(traffic_demand)  # Baseline with n^MAX_k = 10

# Create a figure and axis with dual y-axes
fig, ax1 = plt.subplots(figsize=(8, 6))

# Plot Number of UAVs (EMTAD) on the left y-axis
ax1.plot(traffic_demand, num_uavs, 'b-o', label='Number of UAVs (EMTAD) ($K_{max}$)')
ax1.set_xlabel(r'$T_i(\tau)$ [Mbit/s]', fontsize=16, fontweight='bold')
ax1.set_ylabel('Number of UAVs (EMTAD) ($K_{max}$)', color='b', fontsize=16, fontweight='bold')
ax1.tick_params(axis='y', labelcolor='b')
ax1.grid(True)
ax1.set_xticks(traffic_demand)

# Annotate Number of UAVs (EMTAD)
for i, txt in enumerate(num_uavs):
    ax1.annotate(txt, (traffic_demand[i], num_uavs[i]), textcoords="offset points", xytext=(0,10), ha='center', color='b')

# Plot baseline UAV curve
ax1.plot(traffic_demand, baseline_uavs, 'g--^', label=r'Number of UAVs with $n^{\text{MAX}}_k=10$ (baseline)')

# Annotate baseline UAVs
for i, txt in enumerate(baseline_uavs):
    ax1.annotate(txt, (traffic_demand[i], baseline_uavs[i]), textcoords="offset points", xytext=(0,-15), ha='center', color='g')

# Create a second y-axis for Max_UEs/UAV
ax2 = ax1.twinx()
ax2.plot(traffic_demand, max_ues_per_uav, 'r-s', label=r'Maximum UEs/UAV ($n^{\text{MAX}}_k$)')
ax2.set_ylabel(r'Maximum UEs/UAV ($n^{\text{MAX}}_k$)', color='r', fontsize=16, fontweight='bold')
ax2.tick_params(axis='y', labelcolor='r')

# Annotate Max_UEs/UAV
for i, txt in enumerate(max_ues_per_uav):
    ax2.annotate(txt, (traffic_demand[i], max_ues_per_uav[i]), textcoords="offset points", xytext=(0,10), ha='center', color='r')

# Add combined legend
lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper center', fontsize=12)

# Save the plot
plt.tight_layout()
plt.savefig('2.png', dpi=300)
plt.show()
