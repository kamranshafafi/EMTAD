import matplotlib.pyplot as plt
import numpy as np

# Data from your table
venue_sizes = [10000, 40000, 90000, 160000, 250000]
mtopa = [1.696, 0.424, 0.188, 0.106, 0.068]
fix_nue_10 = [1.696, 0.424, 0.188, 0.106, 0.02]
fix_zp_20m = [1.4, 0.368, 0.165, 0.102, 0.05]

# Create a figure and axis
fig, ax = plt.subplots(figsize=(8, 6))

# Plot the three lines
ax.plot(venue_sizes, mtopa, 'b-o', label='EMTAD')
ax.plot(venue_sizes, fix_nue_10, 'r-s', label=r'Fix number of UEs/UAV ($n^{\text{MAX}}_k = 10$)')
ax.plot(venue_sizes, fix_zp_20m, 'g-^', label=r'Fix UAV altitude ($z_k = 20 \, \text{m}$)')

# Set axis labels with bold and larger font
ax.set_xlabel(r'Venue Size ($\text{m}^2$)', fontsize=16, fontweight='bold')
ax.set_ylabel('Average Throughput [Mbit/s]', fontsize=16, fontweight='bold')

# Set x-axis ticks to match the Venue Size column values
ax.set_xticks(venue_sizes)

# Apply logarithmic scale to y-axis
ax.set_yscale('log')

# Set y-axis limits to focus on the range of interest (slightly above 0 to avoid log(0) issues)
ax.set_ylim(0.01, 2)

# Add data labels for each line
# Blue (MTOPA) above the points
for i, txt in enumerate(mtopa):
    ax.annotate(txt, (venue_sizes[i], mtopa[i]), textcoords="offset points", xytext=(0,15), ha='center', color='b')

# Red (N_UE = 10) below the points
for i, txt in enumerate(fix_nue_10):
    ax.annotate(txt, (venue_sizes[i], fix_nue_10[i]), textcoords="offset points", xytext=(0,-20), ha='center', color='r')

# Green (Z_k = 20 m) to the right of the points
for i, txt in enumerate(fix_zp_20m):
    ax.annotate(txt, (venue_sizes[i], fix_zp_20m[i]), textcoords="offset points", xytext=(25,0), ha='left', color='g')

# Add grid and legend
ax.grid(True, which="both", ls="--")
ax.legend(loc='upper right', fontsize=12)

# Save the plot
plt.savefig('3.1.png')