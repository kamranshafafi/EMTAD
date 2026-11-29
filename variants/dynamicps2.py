import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import json
import math
from typing import Dict, List, Tuple, Set
from itertools import combinations
import time
import argparse
from multiprocessing import Pool, cpu_count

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

# OPTIMIZATION 1: Fast pairwise intersection check
def spheres_can_intersect(centers: List[Tuple], radii: List[float]) -> bool:
    """Quick check to see if a set of spheres can possibly intersect."""
    for i in range(len(centers)):
        for j in range(i+1, len(centers)):
            dist = math.sqrt(sum((a-b)**2 for a, b in zip(centers[i], centers[j])))
            if dist > radii[i] + radii[j]:  # Too far apart
                return False
            if dist < abs(radii[i] - radii[j]):  # One inside the other with no intersection
                return False
    return True

# OPTIMIZATION 2: Vectorized point checking with NumPy
def points_in_spheres(points: np.ndarray, centers: List[Tuple], radii: List[float]) -> np.ndarray:
    """Vectorized check if points are inside all spheres."""
    # Print message for visibility during execution
    print(f"Checking {len(points)} points against {len(centers)} spheres...")
    
    centers_array = np.array(centers)
    radii_array = np.array(radii)
    
    # Calculate distances from each point to each center (vectorized)
    # Shape: [n_points, n_centers]
    diff = points[:, np.newaxis, :] - centers_array[np.newaxis, :, :]
    distances = np.sqrt(np.sum(diff**2, axis=2))
    
    # Check if each point is inside all spheres
    inside_mask = np.all(distances <= radii_array, axis=1)
    
    # Print how many points were found
    valid_points = np.sum(inside_mask)
    print(f"Found {valid_points} valid intersection points")
    
    return inside_mask

# OPTIMIZATION 3: Smarter point sampling
def find_intersection_points(centers: List[Tuple], radii: List[float], 
                           sphere_indices: List[int], precision: float = 1.0) -> List[Tuple]:
    """Find intersection points between multiple spheres using optimized algorithms."""
    # Adjust for 0-based indexing
    selected_centers = [centers[i-1] for i in sphere_indices]
    selected_radii = [radii[i-1] for i in sphere_indices]
    
    # OPTIMIZATION: Early rejection check
    if not spheres_can_intersect(selected_centers, selected_radii):
        return []
    
    # OPTIMIZATION: Special case for 2 spheres
    if len(selected_centers) == 2:
        return find_two_sphere_intersection(selected_centers, selected_radii, precision)
    
    # OPTIMIZATION: Smarter sampling - use centroid as starting point
    center = np.mean(selected_centers, axis=0)
    r_max = min(selected_radii) * 0.95  # Slightly smaller to ensure we stay within all spheres
    
    # OPTIMIZATION: Reduce sampling density but maintain quality
    # Use fewer points with adaptive density 
    n_r = max(3, min(int(r_max/precision), 5))       # Radial samples - max 5
    n_theta = max(4, min(int(r_max/precision), 8))   # Theta samples - max 8 
    n_phi = max(6, min(int(r_max*2/precision), 12))  # Phi samples - max 12
    
    # Create spherical coordinates grid
    r = np.linspace(0, r_max, n_r)
    theta = np.linspace(0, np.pi, n_theta)
    phi = np.linspace(0, 2*np.pi, n_phi)
    
    # Generate points using meshgrid (much faster than nested loops)
    r_grid, theta_grid, phi_grid = np.meshgrid(r, theta, phi, indexing='ij')
    
    # Convert to Cartesian coordinates
    x = center[0] + r_grid * np.sin(theta_grid) * np.cos(phi_grid)
    y = center[1] + r_grid * np.sin(theta_grid) * np.sin(phi_grid)
    z = center[2] + r_grid * np.cos(theta_grid)
    
    # Reshape to a list of points
    points = np.vstack((x.flatten(), y.flatten(), z.flatten())).T
    
    # Vectorized check if points are inside all spheres
    inside_mask = points_in_spheres(points, selected_centers, selected_radii)
    
    # Convert back to tuples and round to desired precision
    valid_points = []
    for p in points[inside_mask]:
        valid_points.append((round(p[0], 1), round(p[1], 1), round(p[2], 1)))
    
    # Remove duplicates by converting to a set and back to a list
    return list(set(valid_points))

# Helper function for 2-sphere case
def find_two_sphere_intersection(centers, radii, precision):
    """Find the intersection circle between two spheres and sample points."""
    c1, c2 = centers
    r1, r2 = radii
    
    # Calculate distance between centers
    dist = math.sqrt(sum((a-b)**2 for a, b in zip(c1, c2)))
    
    # Check if spheres intersect
    if dist > r1 + r2 or dist < abs(r1 - r2):
        return []
    
    # Calculate radius of the circle of intersection
    h = (r1*r1 - r2*r2 + dist*dist) / (2 * dist)
    circle_radius = math.sqrt(max(0, r1*r1 - h*h))
    
    # Calculate unit vector from c1 to c2
    unit_vec = [(c2[i] - c1[i])/dist for i in range(3)]
    
    # Calculate center of the intersection circle
    circle_center = [c1[i] + unit_vec[i] * h for i in range(3)]
    
    # Find a vector perpendicular to unit_vec
    perp = None
    if abs(unit_vec[0]) < 0.9:  # If not pointing in x direction
        perp = [1, 0, 0]
    else:
        perp = [0, 1, 0]
    
    # Calculate cross product to get perpendicular vector
    cross = [
        unit_vec[1]*perp[2] - unit_vec[2]*perp[1],
        unit_vec[2]*perp[0] - unit_vec[0]*perp[2],
        unit_vec[0]*perp[1] - unit_vec[1]*perp[0]
    ]
    
    # Normalize cross product
    cross_norm = math.sqrt(sum(x*x for x in cross))
    cross = [x/cross_norm for x in cross]
    
    # Get another perpendicular vector using cross product
    perp2 = [
        unit_vec[1]*cross[2] - unit_vec[2]*cross[1],
        unit_vec[2]*cross[0] - unit_vec[0]*cross[2],
        unit_vec[0]*cross[1] - unit_vec[1]*cross[0]
    ]
    
    # Sample points on the circle
    n_points = max(8, min(int(2 * math.pi * circle_radius / precision), 20))
    points = []
    for i in range(n_points):
        angle = 2 * math.pi * i / n_points
        x = circle_center[0] + circle_radius * (cross[0] * math.cos(angle) + perp2[0] * math.sin(angle))
        y = circle_center[1] + circle_radius * (cross[1] * math.cos(angle) + perp2[1] * math.sin(angle))
        z = circle_center[2] + circle_radius * (cross[2] * math.cos(angle) + perp2[2] * math.sin(angle))
        points.append((round(x, 1), round(y, 1), round(z, 1)))
    
    return points

# OPTIMIZATION 4: Cache for faster lookup
intersection_cache = {}

def find_intersection_with_cache(centers, radii, sphere_indices, precision=1.0):
    """Use memoization to avoid recalculating the same intersections."""
    # Create a hashable key for the cache
    key = tuple(sorted(sphere_indices))
    if key in intersection_cache:
        return intersection_cache[key]
    
    # Calculate the intersection
    result = find_intersection_points(centers, radii, sphere_indices, precision)
    
    # Store the result in cache
    intersection_cache[key] = result
    return result

# OPTIMIZATION 5: Parallel processing for joint areas
def process_combination(args):
    """Process a single combination of spheres to find joint area."""
    centers, radii, combo, precision = args
    
    # Quick check for pairwise intersections before full computation
    selected_centers = [centers[i-1] for i in combo]
    selected_radii = [radii[i-1] for i in combo]
    
    # Skip combinations that definitely don't intersect
    if not spheres_can_intersect(selected_centers, selected_radii):
        return None
    
    # Print progress for very large combinations occasionally
    if len(combo) > 5 and sum(combo) % 50 == 0:  # Arbitrary condition to limit output
        print(f"Checking large combination of UEs: {combo}")
    
    points = find_intersection_with_cache(centers, radii, list(combo), precision)
    if points:
        if len(points) > 50:  # Report large intersection areas
            print(f"Found large intersection with {len(points)} points for UEs {combo}")
        return {
            'spheres': list(combo),
            'points': points,
            'n_points': len(points)
        }
    return None

def find_all_joint_areas(centers: List[Tuple], radii: List[float], precision: float = 1.0) -> Dict:
    """Find all joint areas using parallel processing."""
    joint_areas = {}
    area_id = 1
    n_ues = len(centers)
    
    print(f"\nTrying to find joint area for all {n_ues} UEs together...")
    all_ues = list(range(1, n_ues + 1))
    points = find_intersection_with_cache(centers, radii, all_ues, precision)
    
    if points:
        print(f"Found joint area with all {n_ues} UEs!")
        joint_areas[area_id] = {
            'spheres': all_ues,
            'points': points,
            'n_points': len(points)
        }
        area_id += 1
        # If we found an intersection with all UEs, we can return early
        return joint_areas
    
    # OPTIMIZATION: Process combinations in parallel
    print("\nFinding all possible combinations in parallel...")
    all_combinations = []
    total_combos = 0
    
    # Only consider combinations of 2 or more spheres
    for size in range(2, n_ues):
        size_combos = math.comb(n_ues, size)
        total_combos += size_combos
        print(f"Preparing combinations of {size} UEs... ({size_combos} combinations)")
        for combo in combinations(range(1, n_ues + 1), size):
            all_combinations.append((centers, radii, combo, precision))
    
    # Use multiprocessing to process combinations in parallel
    n_cores = cpu_count()
    print(f"Using {n_cores} CPU cores to process {total_combos} combinations in parallel...")
    
    # Add progress reporting
    processed = 0
    joint_areas_found = 0
    print_interval = max(1, total_combos // 20)  # Print progress ~20 times
    
    results = []
    with Pool(processes=n_cores) as pool:
        # Use imap to process results as they come in
        for result in pool.imap_unordered(process_combination, all_combinations):
            processed += 1
            
            # Print progress updates regularly
            if processed % print_interval == 0 or processed == total_combos:
                print(f"Progress: {processed}/{total_combos} combinations processed ({(processed/total_combos)*100:.1f}%)")
            
            if result:
                joint_areas_found += 1
                if joint_areas_found % 10 == 0:  # Report every 10 joint areas found
                    print(f"Found {joint_areas_found} joint areas so far...")
                results.append(result)
    
    # Build the joint_areas dictionary from results
    print(f"\nProcessing complete! Found {len(results)} joint areas out of {total_combos} combinations.")
    for result in results:
        joint_areas[area_id] = result
        area_id += 1
    
    return joint_areas

def find_best_combination(joint_areas: Dict, total_ues: int) -> List[int]:
    """Find the best combination of areas to cover all UEs."""
    # OPTIMIZATION: Use sets for faster operations
    all_ues = set(range(1, total_ues + 1))
    
    # First check for single area solutions
    print("Checking single areas...")
    for area_id, area_data in joint_areas.items():
        covered_ues = set(area_data['spheres'])
        if covered_ues == all_ues:
            print("Found perfect solution with single area!")
            return [area_id]
    
    # OPTIMIZATION: Sort areas by number of UEs covered (descending)
    # This greedy approach often finds good solutions faster
    sorted_areas = sorted(
        joint_areas.items(), 
        key=lambda x: (len(x[1]['spheres']), -len(x[1]['points'])), 
        reverse=True
    )
    
    # Check small combinations first (2-3 areas)
    for max_areas in range(2, 4):
        print(f"Checking combinations of up to {max_areas} areas...")
        best = find_combination_covering_all(sorted_areas, all_ues, max_areas)
        if best:
            print(f"Found solution with {len(best)} areas!")
            return best
    
    # If we need more areas, use a greedy approach
    print("Using greedy approach for larger combinations...")
    return greedy_set_cover(sorted_areas, all_ues)

def find_combination_covering_all(sorted_areas, all_ues, max_size):
    """Find a combination of areas that cover all UEs up to max_size."""
    def backtrack(idx, current, covered):
        # Base case: all UEs covered
        if covered == all_ues:
            return current.copy()
        
        # Base case: max size reached or no more areas to check
        if len(current) == max_size or idx == len(sorted_areas):
            return None
        
        # Try including this area
        area_id, area_data = sorted_areas[idx]
        new_covered = covered.union(set(area_data['spheres']))
        
        # If adding this area helps cover more UEs, try it
        if len(new_covered) > len(covered):
            current.append(area_id)
            result = backtrack(idx + 1, current, new_covered)
            if result:
                return result
            current.pop()
        
        # Try skipping this area
        return backtrack(idx + 1, current, covered)
    
    return backtrack(0, [], set())

def greedy_set_cover(sorted_areas, all_ues):
    """Use a greedy algorithm to find a set of areas covering all UEs."""
    result = []
    covered = set()
    
    while covered != all_ues and sorted_areas:
        best_area_idx = -1
        best_new_coverage = -1
        
        # Find the area that covers the most uncovered UEs
        for i, (area_id, area_data) in enumerate(sorted_areas):
            new_covered = set(area_data['spheres']) - covered
            if len(new_covered) > best_new_coverage:
                best_new_coverage = len(new_covered)
                best_area_idx = i
        
        if best_area_idx == -1 or best_new_coverage == 0:
            break  # No improvement possible
            
        # Add the best area to our solution
        area_id, area_data = sorted_areas.pop(best_area_idx)
        result.append(area_id)
        covered.update(area_data['spheres'])
    
    if covered == all_ues:
        return result
    return []

def export_positions_to_json(joint_areas: Dict, output_file: str) -> None:
    """Export joint areas to JSON."""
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
    """Create a visualization of UE coverage and joint areas."""
    fig = plt.figure(figsize=(12, 8))
    ax = fig.add_subplot(111, projection='3d')
    
    # OPTIMIZATION: Only draw simplified spheres (wireframe instead of surface)
    for i, (center, radius) in enumerate(zip(centers, radii)):
        # Draw simplified sphere representation
        u = np.linspace(0, 2 * np.pi, 20)  # Reduced from 50
        v = np.linspace(0, np.pi, 20)      # Reduced from 50
        
        # Only plot points at the intersections of u and v
        x = radius * np.outer(np.cos(u), np.sin(v)) + center[0]
        y = radius * np.outer(np.sin(u), np.sin(v)) + center[1]
        z = radius * np.outer(np.ones(np.size(u)), np.cos(v)) + center[2]
        
        # Use wireframe for faster rendering
        ax.plot_wireframe(x, y, z, color=f'C{i}', alpha=0.1, rstride=4, cstride=4)
        ax.scatter(center[0], center[1], center[2], color=f'C{i}', label=f'UE {i+1}')
        ax.text(center[0], center[1], center[2], f'UE{i+1}', color='black', fontsize=8)
    
    colors = plt.cm.rainbow(np.linspace(0, 1, len(joint_areas)))
    
    # Plot joint areas - limit the number of points displayed
    for idx, (area_id, area_data) in enumerate(joint_areas.items()):
        points = area_data['points']
        if points:
            # If too many points, sample a subset
            max_display_points = 500
            if len(points) > max_display_points:
                indices = np.linspace(0, len(points)-1, max_display_points, dtype=int)
                points = [points[i] for i in indices]
            
            x_shared, y_shared, z_shared = zip(*points)
            ax.scatter(x_shared, y_shared, z_shared, 
                      color=colors[idx], 
                      label=f'Area {area_id} (UEs {area_data["spheres"]}, {area_data["n_points"]} points)', 
                      alpha=0.5, s=10)
    
    ax.set_xlabel('X (meters)')
    ax.set_ylabel('Y (meters)')
    ax.set_zlabel('Z (meters)')
    
    # Use a more efficient legend with smaller font
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small')
    
    plt.title('UE Coverage Spheres and Joint Areas')
    plt.tight_layout()
    
    # Save the plot to a file at a lower resolution for speed
    plt.savefig(output_plot_file, dpi=150, bbox_inches='tight')
    plt.close(fig)  # Close the figure to free memory
    print(f"Plot saved as {output_plot_file}")

def process_input_file(input_file: str) -> None:
    """Process a single input file with optimized algorithms."""
    start_time = time.time()
    
    try:
        with open(input_file, 'r') as file:
            inputs = json.load(file)
        print(f"\n{'='*20} PROCESSING FILE {'='*20}")
        print(f"Starting analysis of {input_file}...")
        
        # Print UE information for visibility
        ue_count = len(inputs.get("UENodes", []))
        print(f"File contains {ue_count} UEs")
        
        # Print some key parameters for reference
        wifi_standard = inputs.get("configSim", {}).get("wifiStandard", "unknown")
        tx_power = inputs.get("defaultValues", {}).get("txpower", "unknown")
        print(f"WiFi standard: {wifi_standard}")
        print(f"TX power: {tx_power}")
        
        print(f"Calculating sphere parameters...", end="")
        centers, radii = get_spheres_data(input_file)
        n_ues = len(centers)
        print(f" Done! ({n_ues} UEs)")
        
        # Print the centers and radii for visibility
        print("\nUE positions and coverage radii:")
        for i, (center, radius) in enumerate(zip(centers, radii)):
            print(f"UE {i+1}: position {center}, radius {radius:.2f}m")
        
        # Set precision based on number of UEs
        # More UEs = lower precision to ensure reasonable performance
        precision = 1.0
        if n_ues > 15:
            precision = 2.0
        elif n_ues > 10:
            precision = 1.5
        
        print(f"\n{'='*20} FINDING JOINT AREAS {'='*20}")
        print(f"Finding all possible joint areas (precision={precision})...")
        print(f"This may take some time for {n_ues} UEs...")
        print(f"Progress updates will be shown during processing...")
        
        # Clear the cache for each new file
        global intersection_cache
        intersection_cache = {}
        
        # Record time before joint area calculation
        joint_area_start = time.time()
        joint_areas = find_all_joint_areas(centers, radii, precision)
        joint_area_time = time.time() - joint_area_start
        
        processing_time = time.time() - start_time
        print(f"\n{'='*20} JOINT AREAS FOUND {'='*20}")
        print(f"Found {len(joint_areas)} possible joint areas in {joint_area_time:.2f} seconds")
        
        # Show summary of areas found
        print(f"\nSummary of Joint Areas:")
        for area_id, area_data in joint_areas.items():
            spheres = area_data['spheres']
            points = area_data['n_points']
            print(f"Area {area_id}: UEs {spheres} ({len(spheres)} UEs, {points} points)")
        
        print(f"\n{'='*20} FINDING BEST COMBINATION {'='*20}")
        print(f"Finding best combination of areas to cover all UEs...")
        best_areas_start = time.time()
        best_areas = find_best_combination(joint_areas, len(centers))
        best_areas_time = time.time() - best_areas_start
        print(f"Best combination found in {best_areas_time:.2f} seconds")
        
        if best_areas:
            print(f"\n{'='*20} BEST SOLUTION {'='*20}")
            print(f"Best combination for {input_file}:")
            covered_ues = set()
            for area_id in best_areas:
                print(f"Area {area_id}: UEs {joint_areas[area_id]['spheres']} ({len(joint_areas[area_id]['points'])} points)")
                covered_ues.update(joint_areas[area_id]['spheres'])
            print(f"\nTotal areas needed: {len(best_areas)}")
            print(f"All UEs covered: {sorted(list(covered_ues))}")
            
            print(f"\n{'='*20} EXPORTING RESULTS {'='*20}")
            selected_joint_areas = {k: joint_areas[k] for k in best_areas}
            output_json_file = f"pso_{input_file.split('.')[0]}.json"
            export_positions_to_json(selected_joint_areas, output_json_file)
            
            # Generate a unique plot filename based on the input file
            output_plot_file = f"plot_{input_file.split('.')[0]}.png"
            print(f"Creating and saving visualization...")
            visualize_joint_areas(centers, radii, selected_joint_areas, output_plot_file)
        else:
            print(f"Could not find a combination to cover all UEs in {input_file}")
        
        total_time = time.time() - start_time
        print(f"\n{'='*20} COMPLETE {'='*20}")
        print(f"Total processing time: {total_time:.2f} seconds")
        print(f"- Joint areas calculation: {joint_area_time:.2f} seconds")
        print(f"- Best combination search: {best_areas_time:.2f} seconds")
        print(f"- Other operations: {total_time - joint_area_time - best_areas_time:.2f} seconds")
        
    except FileNotFoundError:
        print(f"Error: File {input_file} not found")
    except json.JSONDecodeError:
        print(f"Error: File {input_file} contains invalid JSON")
    except Exception as e:
        print(f"Error processing {input_file}: {str(e)}")
        import traceback
        traceback.print_exc()  # Print full stack trace for debugging

def main():
    parser = argparse.ArgumentParser(description='Process JSON input files for UE coverage analysis with optimized algorithms')
    parser.add_argument('input_files', nargs='+', help='List of input JSON files (e.g., InputA1.json InputA2.json)')
    parser.add_argument('--precision', type=float, default=1.0, help='Precision for intersection points (smaller = more precise but slower)')
    args = parser.parse_args()
    
    print("UE Coverage Analysis (Optimized Version)")
    print(f"Using {cpu_count()} CPU cores for parallel processing")
    
    for input_file in args.input_files:
        process_input_file(input_file)
        print("\n" + "="*50 + "\n")

if __name__ == "__main__":
    main()