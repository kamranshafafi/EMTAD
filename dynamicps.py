import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import json
import math
from typing import Dict, List, Tuple, Set
from itertools import combinations
import time
import argparse

def determine_wifi_frequency_hz(inputs: dict) -> float:
    wifi_standard = inputs["configSim"]["wifiStandard"]
    channel_number = float(inputs["defaultValues"]["wifiChannelNumber"])
    
    if wifi_standard == "WIFI_STANDARD_80211ac":
        return (5e3 + 5 * channel_number) * (1e6)
    else:
        return (2407 + 5 * channel_number) * (1e6)

def calculate_radius(snr: float, pt: float, frequency: float, pn: float) -> float:
    power = (pt - snr - 20 * math.log10(frequency) - 20 * math.log10(4 * math.pi / 299792458.0) - pn) / 20
    return math.pow(10, power)

def get_spheres_data(json_file: str) -> Tuple[List[Tuple], List[float]]:
    with open(json_file, 'r') as file:
        inputs = json.load(file)
    
    frequency = determine_wifi_frequency_hz(inputs)
    pt = float(inputs["defaultValues"]["txpower"])
    pn = float(inputs["defaultValues"]["PN"])
    
    centers = []
    radii = []
    
    for ue in inputs["UENodes"]:
        centers.append(tuple(ue["position"]))
        radius = calculate_radius(float(ue["SNR"]), pt, frequency, pn)
        radii.append(radius)
    
    return centers, radii

def find_intersection_points(centers: List[Tuple], radii: List[float], 
                           sphere_indices: List[int], precision: float = 1.0) -> List[Tuple]:
    selected_centers = [centers[i-1] for i in sphere_indices]  # Adjust for 0-based indexing
    selected_radii = [radii[i-1] for i in sphere_indices]
    
    min_coords = [max(c - r for c, r in zip(coord, selected_radii)) for coord in zip(*selected_centers)]
    max_coords = [min(c + r for c, r in zip(coord, selected_radii)) for coord in zip(*selected_centers)]
    
    if any(max_coord < min_coord for min_coord, max_coord in zip(min_coords, max_coords)):
        return []
    
    center = np.mean(selected_centers, axis=0)
    r_max = min(selected_radii)
    phi = np.linspace(0, 2*np.pi, int(20))
    theta = np.linspace(0, np.pi, int(10))
    r = np.linspace(0, r_max, int(r_max/precision))
    
    intersection_points = set()
    for r_val in r:
        for theta_val in theta:
            for phi_val in phi:
                x = round(center[0] + r_val * np.sin(theta_val) * np.cos(phi_val), 1)
                y = round(center[1] + r_val * np.sin(theta_val) * np.sin(phi_val), 1)
                z = round(center[2] + r_val * np.cos(theta_val), 1)
                
                within_all = all(
                    math.sqrt((x - c[0])**2 + (y - c[1])**2 + (z - c[2])**2) <= r 
                    for c, r in zip(selected_centers, selected_radii)
                )
                if within_all:
                    intersection_points.add((x, y, z))
    
    return list(intersection_points)

def find_all_joint_areas(centers: List[Tuple], radii: List[float]) -> Dict:
    joint_areas = {}
    area_id = 1
    n_ues = len(centers)
    
    print(f"\nTrying to find joint area for all {n_ues} UEs together...")
    all_ues = list(range(1, n_ues + 1))
    points = find_intersection_points(centers, radii, all_ues)
    
    if points:
        print(f"Found joint area with all {n_ues} UEs!")
        joint_areas[area_id] = {
            'spheres': all_ues,
            'points': points,
            'n_points': len(points)
        }
        area_id += 1
    
    print("\nFinding all possible combinations...")
    for size in range(2, n_ues):
        print(f"Checking combinations of {size} UEs...")
        for combination in combinations(range(1, n_ues + 1), size):
            points = find_intersection_points(centers, radii, list(combination))
            if points:
                joint_areas[area_id] = {
                    'spheres': list(combination),
                    'points': points,
                    'n_points': len(points)
                }
                area_id += 1
    
    return joint_areas

def find_best_combination(joint_areas: Dict, total_ues: int) -> List[int]:
    print("Checking single areas...")
    for area_id in joint_areas.keys():
        covered_ues = set(joint_areas[area_id]['spheres'])
        if len(covered_ues) == total_ues:
            print("Found perfect solution with single area!")
            return [area_id]
    
    print("Checking combinations of 2 areas...")
    for areas_combo in combinations(joint_areas.keys(), 2):
        covered_ues = set()
        for area_id in areas_combo:
            covered_ues.update(joint_areas[area_id]['spheres'])
        
        if len(covered_ues) == total_ues:
            print("Found good solution with two areas!")
            return list(areas_combo)
    
    print("No solution found with 1 or 2 areas. Searching for other combinations...")
    best_combination = None
    min_areas = float('inf')
    
    for n_areas in range(3, len(joint_areas) + 1):
        print(f"Checking combinations of {n_areas} areas...")
        for areas_combo in combinations(joint_areas.keys(), n_areas):
            covered_ues = set()
            for area_id in areas_combo:
                covered_ues.update(joint_areas[area_id]['spheres'])
            
            if len(covered_ues) == total_ues:
                min_areas = n_areas
                best_combination = areas_combo
                print(f"Found solution with {n_areas} areas.")
                return list(best_combination)
    
    return list(best_combination) if best_combination else []

def export_positions_to_json(joint_areas: Dict, output_file: str) -> None:
    export_data = {}
    
    for area_id, area_data in joint_areas.items():
        formatted_points = [
            {"x": round(x, 1), "y": round(y, 1), "z": round(z, 1)}
            for x, y, z in area_data['points']
        ]
        
        export_data[f"joint_area_{area_id}"] = {
            "ues_involved": area_data['spheres'],
            "number_of_points": area_data['n_points'],
            "positions": formatted_points
        }
    
    with open(output_file, 'w') as f:
        json.dump(export_data, f, indent=4)
    
    print(f"\nExported {len(joint_areas)} joint areas to {output_file}")

def visualize_joint_areas(centers: List[Tuple], radii: List[float], joint_areas: Dict, output_plot_file: str):
    fig = plt.figure(figsize=(12, 8))
    ax = fig.add_subplot(111, projection='3d')
    
    for i, (center, radius) in enumerate(zip(centers, radii)):
        u = np.linspace(0, 2 * np.pi, 50)
        v = np.linspace(0, np.pi, 50)
        x = radius * np.outer(np.cos(u), np.sin(v)) + center[0]
        y = radius * np.outer(np.sin(u), np.sin(v)) + center[1]
        z = radius * np.outer(np.ones(np.size(u)), np.cos(v)) + center[2]
        
        ax.plot_surface(x, y, z, color=f'C{i}', alpha=0.1)
        ax.scatter(center[0], center[1], center[2], color=f'C{i}', label=f'UE {i+1}')
        ax.text(center[0], center[1], center[2], f'UE{i+1}', color='black', fontsize=8)
    
    colors = plt.cm.rainbow(np.linspace(0, 1, len(joint_areas)))
    for idx, (area_id, area_data) in enumerate(joint_areas.items()):
        points = area_data['points']
        if points:
            x_shared, y_shared, z_shared = zip(*points)
            ax.scatter(x_shared, y_shared, z_shared, 
                      color=colors[idx], 
                      label=f'Area {area_id} (UEs {area_data["spheres"]}, {area_data["n_points"]} points)', 
                      alpha=0.5, s=10)
    
    ax.set_xlabel('X (meters)')
    ax.set_ylabel('Y (meters)')
    ax.set_zlabel('Z (meters)')
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    
    plt.title('UE Coverage Spheres and Joint Areas')
    plt.tight_layout()
    
    # Save the plot to a file instead of showing it
    plt.savefig(output_plot_file, dpi=300, bbox_inches='tight')
    plt.close(fig)  # Close the figure to free memory
    print(f"Plot saved as {output_plot_file}")

def process_input_file(input_file: str) -> None:
    start_time = time.time()
    
    with open(input_file, 'r') as file:
        inputs = json.load(file)
    print(f"\nProcessing {input_file}...")
    print(f"Input contents of {input_file}:")
    print(json.dumps(inputs, indent=4))
    
    centers, radii = get_spheres_data(input_file)
    
    print(f"\nFinding all possible joint areas for {input_file}...")
    joint_areas = find_all_joint_areas(centers, radii)
    
    print(f"\nFound {len(joint_areas)} possible joint areas in {time.time() - start_time:.2f} seconds")
    
    print(f"\nAll Possible Joint Areas Found for {input_file}:")
    for area_id, area_data in joint_areas.items():
        print(f"\nArea {area_id}:")
        print(f"  UEs involved: {area_data['spheres']} ({len(area_data['spheres'])} UEs)")
        print(f"  Number of points: {area_data['n_points']}")
    
    print(f"\nFinding best combination of areas to cover all UEs in {input_file}...")
    best_areas = find_best_combination(joint_areas, len(centers))
    
    if best_areas:
        print(f"\nBest combination found for {input_file}:")
        covered_ues = set()
        for area_id in best_areas:
            print(f"\nArea {area_id}:")
            print(f"  UEs involved: {joint_areas[area_id]['spheres']} ({len(joint_areas[area_id]['spheres'])} UEs)")
            print(f"  Number of points: {joint_areas[area_id]['n_points']}")
            covered_ues.update(joint_areas[area_id]['spheres'])
        print(f"\nTotal areas needed: {len(best_areas)}")
        print(f"All UEs covered: {sorted(list(covered_ues))}")
        
        selected_joint_areas = {k: joint_areas[k] for k in best_areas}
        output_json_file = f"pso_{input_file.split('.')[0]}.json"
        export_positions_to_json(selected_joint_areas, output_json_file)
        
        # Generate a unique plot filename based on the input file
        output_plot_file = f"plot_{input_file.split('.')[0]}.png"
        print(f"\nCreating and saving visualization for {input_file}...")
        visualize_joint_areas(centers, radii, selected_joint_areas, output_plot_file)
    else:
        print(f"Could not find a combination to cover all UEs in {input_file}")

def main():
    parser = argparse.ArgumentParser(description='Process multiple JSON input files for UE coverage analysis')
    parser.add_argument('input_files', nargs='+', help='List of input JSON files (e.g., InputA1.json InputA2.json)')
    args = parser.parse_args()
    
    for input_file in args.input_files:
        try:
            process_input_file(input_file)
        except FileNotFoundError:
            print(f"Error: File {input_file} not found")
        except json.JSONDecodeError:
            print(f"Error: File {input_file} contains invalid JSON")
        except Exception as e:
            print(f"Error processing {input_file}: {str(e)}")
        
        print("\n" + "="*50 + "\n")

if __name__ == "__main__":
    main()