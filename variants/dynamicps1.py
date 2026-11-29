import math
import json
import sys
from typing import Dict, List, Tuple
import numpy as np
from itertools import combinations

def determine_wifi_frequency_hz(inputs: Dict) -> float:
    wifi_standard = inputs["configSim"]["wifiStandard"]
    channel_number = float(inputs["defaultValues"]["wifiChannelNumber"])
    if wifi_standard == "WIFI_STANDARD_80211ac":
        return (5e3 + 5 * channel_number) * 1e6
    return (2407 + 5 * channel_number) * 1e6

def calculate_radius(snr: float, pt: float, frequency: float, pn: float) -> float:
    power = (pt - snr - 20 * math.log10(frequency) - 20 * math.log10(4 * math.pi / 299792458.0) - pn) / 20
    return math.pow(10, power)

def euclidean_distance_3d(p1: tuple, p2: tuple) -> float:
    return math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2 + (p1[2] - p2[2])**2)

def find_intersection_points(centers: List[tuple], radii: List[float], precision: float = 1.0) -> List[Dict[str, float]]:
    """Generate points in the intersection of specified spheres using spherical coordinates, rounded to 1 decimal place."""
    if not centers:
        return []
    
    # Compute bounding box for the intersection
    min_coords = [max(c - r for c, r in zip(coord, radii)) for coord in zip(*centers)]
    max_coords = [min(c + r for c, r in zip(coord, radii)) for coord in zip(*centers)]
    
    if any(max_coord < min_coord for min_coord, max_coord in zip(min_coords, max_coords)):
        return []
    
    # Use the mean of centers as the sampling center
    center = np.mean(centers, axis=0)
    r_max = min(radii)  # Use the smallest radius for sampling
    phi = np.linspace(0, 2 * np.pi, 20)  # Reduced resolution for fewer points
    theta = np.linspace(0, np.pi, 10)
    r = np.linspace(0, r_max, int(r_max / precision))
    
    intersection_points = set()
    for r_val in r:
        for theta_val in theta:
            for phi_val in phi:
                x = round(center[0] + r_val * np.sin(theta_val) * np.cos(phi_val), 1)
                y = round(center[1] + r_val * np.sin(theta_val) * np.sin(phi_val), 1)
                z = round(center[2] + r_val * np.cos(theta_val), 1)
                
                within_all = all(
                    euclidean_distance_3d((x, y, z), c) <= r 
                    for c, r in zip(centers, radii)
                )
                if within_all:
                    intersection_points.add((x, y, z))
    
    # Convert to list of dictionaries
    return [{"x": x, "y": y, "z": z} for x, y, z in intersection_points]

def find_minimum_spheres(json_data: Dict) -> tuple[int, List[List[int]], Dict, List[tuple], List[float]]:
    # Extract parameters
    config = json_data["configSim"]
    defaults = json_data["defaultValues"]
    ues = json_data["UENodes"]
    n = len(ues)
    
    # Calculate frequency
    freq = determine_wifi_frequency_hz(json_data)
    
    # Calculate radii and store positions
    positions = []
    radii = []
    for ue in ues:
        pos = (ue["position"][0], ue["position"][1], ue["position"][2])  # x, y, z coordinates
        snr = ue["SNR"]
        pt = defaults["txpower"]
        pn = defaults["PN"]
        radius = calculate_radius(snr, pt, freq, pn)
        positions.append(pos)
        radii.append(radius)
    
    # Build coverage sets
    coverage = [[] for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if euclidean_distance_3d(positions[i], positions[j]) <= radii[i]:
                coverage[i].append(j)
    
    # Greedy set cover
    uncovered = set(range(n))
    selected_spheres = []
    while uncovered:
        max_cover = 0
        best_sphere = -1
        for i in range(n):
            cover_count = len(set(coverage[i]) & uncovered)
            if cover_count > max_cover:
                max_cover = cover_count
                best_sphere = i
        if best_sphere == -1:
            break
        selected_spheres.append(coverage[best_sphere])
        uncovered -= set(coverage[best_sphere])
    
    # Find intersection regions for selected spheres
    joint_areas = {}
    area_id = 1
    # For each selected sphere, find overlapping spheres and compute the intersection
    for selected_ue_indices in selected_spheres:
        # Find all spheres that overlap with the selected sphere's UEs
        overlapping_spheres = set()
        for ue_idx in selected_ue_indices:
            for i in range(n):
                if ue_idx in coverage[i]:
                    overlapping_spheres.add(i)
        overlapping_spheres = list(overlapping_spheres)
        
        if len(overlapping_spheres) > 1:
            points = find_intersection_points(
                [positions[i] for i in overlapping_spheres],
                [radii[i] for i in overlapping_spheres]
            )
            if points:
                joint_areas[area_id] = {
                    'spheres': [i + 1 for i in overlapping_spheres],  # 1-based UE IDs
                    'points': points,
                    'n_points': len(points)
                }
                area_id += 1
    
    return len(selected_spheres), selected_spheres, joint_areas, positions, radii

def main():
    # Check for command-line argument
    if len(sys.argv) != 2:
        print("Usage: python min_spheres.py <json_file>")
        sys.exit(1)
    
    # Read JSON file
    json_file = sys.argv[1]
    try:
        with open(json_file, 'r') as f:
            json_data = json.load(f)
    except FileNotFoundError:
        print(f"Error: File '{json_file}' not found")
        sys.exit(1)
    except json.JSONDecodeError:
        print(f"Error: File '{json_file}' is not a valid JSON")
        sys.exit(1)
    
    # Compute minimum spheres
    try:
        min_spheres, covered_ues, joint_areas, positions, radii = find_minimum_spheres(json_data)
        # Print total number of UEs
        total_ues = len(json_data["UENodes"])
        print(f"Total number of UEs: {total_ues}")
        # Print minimum number of spheres
        print(f"Minimum number of spheres: {min_spheres}")
        # Print UEs in each sphere
        for i, ue_list in enumerate(covered_ues, 1):
            ue_ids = [json_data["UENodes"][j]["id"] for j in ue_list]
            print(f"Sphere {i} covers UEs with IDs: {ue_ids}")
        
        # Print joint areas (like S_p)
        if joint_areas:
            print("\nFound Joint Areas (Intersections like S_p):")
            for area_id, area_data in joint_areas.items():
                print(f"\nArea {area_id}:")
                print(f"  UEs involved: {area_data['spheres']} ({len(area_data['spheres'])} UEs)")
                print(f"  Number of points: {area_data['n_points']}")
        
        # Export joint areas to JSON
        output_file = f"pso_{json_file}"
        output_data = {}
        for area_id, area_data in joint_areas.items():
            output_data[f"joint_area_{area_id}"] = {
                "ues_involved": area_data['spheres'],
                "number_of_points": area_data['n_points'],
                "positions": area_data['points']
            }
        
        with open(output_file, 'w') as f:
            json.dump(output_data, f, indent=4)
        print(f"\nExported {len(joint_areas)} joint areas to {output_file}")
    
    except KeyError as e:
        print(f"Error: Missing required key in JSON: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()