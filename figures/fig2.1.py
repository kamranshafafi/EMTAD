import matplotlib.pyplot as plt
import numpy as np

# Data from your table
traffic_demand = [6.5, 13, 19.5, 26, 39, 52]
throughput_mtopa = [1.7, 5.025, 7.248, 8.684, 11.712, 13.804]
throughput_nue_10 = [1.51, 4.829, 7.13, 8.63, 11.75, 2.3]
throughput_zp_20m = [0.9, 3, 4, 6, 7.2, 8]

# Create a figure and axis
fig, ax = plt.subplots(figsize=(8, 6))

# Plot the three throughput lines
ax.plot(traffic_demand, throughput_mtopa, 'b-o', label='EMTAD')
ax.plot(traffic_demand, throughput_nue_10, 'r-s', label=r'Fix number of UEs/UAV ($n^{\text{MAX}}_k = 10$)')
ax.plot(traffic_demand, throughput_zp_20m, 'g-^', label=r'Fix UAV altitude ($z_k = 20 \, \text{m}$)')

# Set axis labels with bold and larger font
ax.set_xlabel(r'$T_i(\tau)$ [Mbit/s]', fontsize=16, fontweight='bold')
ax.set_ylabel('Average Throughput [Mbit/s]', fontsize=16, fontweight='bold')

# Set x-axis ticks to match the Traffic demand column values
ax.set_xticks(traffic_demand)

# Add data labels for each line
# Blue (MTOPA) above the points
for i, txt in enumerate(throughput_mtopa):
    ax.annotate(txt, (traffic_demand[i], throughput_mtopa[i]), textcoords="offset points", xytext=(0,10), ha='center', color='b')

# Red (N_UE = 10) below the points
for i, txt in enumerate(throughput_nue_10):
    ax.annotate(txt, (traffic_demand[i], throughput_nue_10[i]), textcoords="offset points", xytext=(0,-15), ha='center', color='r')

# Green (Z_p = 20 m) above the points
for i, txt in enumerate(throughput_zp_20m):
    ax.annotate(txt, (traffic_demand[i], throughput_zp_20m[i]), textcoords="offset points", xytext=(0,10), ha='center', color='g')

# Add grid and legend
ax.grid(True)
ax.legend(loc='upper left',fontsize=12)

# Save the plot
plt.savefig('2.1.png')