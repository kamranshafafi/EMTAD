import matplotlib.pyplot as plt
import numpy as np

# Data from your table
num_ues = [20, 30, 40, 50, 60]
mtopa = [1.696, 2.544, 3.192, 4.04, 4.888]
fix_nue_10 = [1.696, 2.544, 3.592, 4.44, 5.188]
fix_zp_20m = [1.496, 2.144, 2.592, 3.14, 3.4]

# Create a figure and axis
fig, ax = plt.subplots(figsize=(8, 6))

# Plot the three lines
ax.plot(num_ues, mtopa, 'b-o', label='EMTAD')
ax.plot(num_ues, fix_nue_10, 'r-s', label=r'Fix number of UEs/UAV ($n^{\text{MAX}}_k = 10$)')
ax.plot(num_ues, fix_zp_20m, 'g-^', label=r'Fix UAV altitude ($z_k = 20 \, \text{m}$)')

# Set axis labels with bold and larger font
ax.set_xlabel(r'Number of UEs ($N$)', fontsize=16, fontweight='bold')
ax.set_ylabel('Average Throughput [Mbit/s]', fontsize=16, fontweight='bold')

# Set x-axis ticks to match the Number of UEs column values
ax.set_xticks(num_ues)

# Add data labels for each line
# Blue (MTOPA) above the points
for i, txt in enumerate(mtopa):
    ax.annotate(txt, (num_ues[i], mtopa[i]), textcoords="offset points", xytext=(0,10), ha='center', color='b')

# Red (N_UE = 10) below the points
for i, txt in enumerate(fix_nue_10):
    ax.annotate(txt, (num_ues[i], fix_nue_10[i]), textcoords="offset points", xytext=(0,-15), ha='center', color='r')

# Green (Z_k = 20 m) to the right of the points
for i, txt in enumerate(fix_zp_20m):
    ax.annotate(txt, (num_ues[i], fix_zp_20m[i]), textcoords="offset points", xytext=(25,0), ha='left', color='g')

# Add grid and legend
ax.grid(True)
ax.legend(loc='upper left', fontsize=12)

# Save the plot
plt.savefig('4.1.png')