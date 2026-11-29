import matplotlib.pyplot as plt
import numpy as np

# Data from your table
venue_sizes = [10000, 40000, 90000, 160000, 250000]
num_uavs = [1, 1, 1, 2, 3]
max_ues_per_uav = [39, 39, 39, 39, 39]
baseline_uavs = [2] * len(venue_sizes)  # Baseline with n^MAX_k = 10

# Create figure and primary axis
fig, ax1 = plt.subplots(figsize=(8, 6))

# Plot Number of UAVs (EMTAD)
ax1.plot(venue_sizes, num_uavs, 'b-o', label='Number of UAVs ($K_{max}$)')
ax1.set_xlabel('Venue Size ($m^2$)', fontsize=16, fontweight='bold')
ax1.set_ylabel('Number of UAVs ($K_{max}$)', color='b', fontsize=16, fontweight='bold')
ax1.tick_params(axis='y', labelcolor='b')
ax1.grid(True)
ax1.set_xticks(venue_sizes)

# Annotate EMTAD UAVs
for i, txt in enumerate(num_uavs):
    ax1.annotate(txt, (venue_sizes[i], num_uavs[i]), textcoords="offset points", xytext=(0,10), ha='center', color='b')

# Plot baseline UAVs (on same axis as UAVs)
ax1.plot(venue_sizes, baseline_uavs, 'g--^', label=r'Number of UAVs with $n^{\text{MAX}}_k=10$ (baseline)')
for i, txt in enumerate(baseline_uavs):
    ax1.annotate(txt, (venue_sizes[i], baseline_uavs[i]), textcoords="offset points", xytext=(0,-15), ha='center', color='g')

# Create secondary axis for Max UEs/UAV
ax2 = ax1.twinx()
ax2.plot(venue_sizes, max_ues_per_uav, 'r-s', label=r'Maximum UEs/UAV ($n^{\text{MAX}}_k$)')
ax2.set_ylabel(r'Maximum UEs/UAV ($n^{\text{MAX}}_k$)', color='r', fontsize=16, fontweight='bold')
ax2.tick_params(axis='y', labelcolor='r')
ax2.set_ylim(35, 41)  # Set second y-axis to start from 35

# Annotate Max_UEs/UAV
for i, txt in enumerate(max_ues_per_uav):
    ax2.annotate(txt, (venue_sizes[i], max_ues_per_uav[i]), textcoords="offset points", xytext=(0,10), ha='center', color='r')

# Combine legends from both axes
lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper left', fontsize=12)

# Finalize and save
plt.tight_layout()
plt.savefig('3.png', dpi=300)
plt.show()
