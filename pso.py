import numpy as np
import matplotlib.pyplot as plt
from typing import List, Dict, Tuple
import random
import json
import math
import argparse

def calculate_average_distance(position: List[float], ue_positions: List[List[float]]) -> float:
    distances = [math.sqrt(sum((p - u) ** 2 for p, u in zip(position, ue_pos))) 
                 for ue_pos in ue_positions]
    return sum(distances) / len(distances)

def calculate_global_bounds(input_data: dict) -> Dict:
    x_coords = [ue['position'][0] for ue in input_data['UENodes']]
    y_coords = [ue['position'][1] for ue in input_data['UENodes']]
    buffer = 10.0
    return {
        'x_min': min(x_coords) - buffer,
        'x_max': max(x_coords) + buffer,
        'y_min': min(y_coords) - buffer,
        'y_max': max(y_coords) + buffer
    }

class Particle:
    def __init__(self, position_index: int, original_positions: List[Dict]):
        self.original_positions = original_positions
        self.current_index = position_index
        self.best_index = position_index
        self.best_score = np.inf
    
    def move_to_position(self, new_index: int):
        self.current_index = new_index
        
    def get_current_position(self) -> Dict:
        return self.original_positions[self.current_index]
    
    def get_best_position(self) -> Dict:
        return self.original_positions[self.best_index]

class PSO:
    def __init__(self, area_positions: List[Dict], target_ues: List[int], 
                 area_ue_positions: List[List[float]], area_bounds: Dict,
                 n_particles: int = 30, n_iterations: int = 100,
                 c1: float = 9.6, c2: float = 0.28, eps_threshold: float = 0.9,
                 min_los_count: int = None):
        self.target_ues = [ue_id - 1 for ue_id in target_ues]  # Convert to 0-based
        self.ue_positions = area_ue_positions
        self.n_iterations = n_iterations
        self.original_positions = area_positions
        self.c1, self.c2 = c1, c2
        self.eps_threshold = eps_threshold
        self.min_los_count = min_los_count if min_los_count is not None else len(self.ue_positions)
        
        print(f"\nTarget UEs (0-based): {self.target_ues}")
        print(f"Number of UE positions: {len(self.ue_positions)}")
        print(f"Sample UE positions: {self.ue_positions[:2] if self.ue_positions else 'None'}")
        
        x_min, x_max = area_bounds['x_min'], area_bounds['x_max']
        y_min, y_max = area_bounds['y_min'], area_bounds['y_max']
        print(f"\nUAV Position Boundaries:")
        print(f"X: [{x_min:.1f}, {x_max:.1f}] meters")
        print(f"Y: [{y_min:.1f}, {y_max:.1f}] meters")
        print(f"Z: [0.0, 100.0] meters")
        print(f"LoS Threshold: {self.eps_threshold}")
        print(f"Minimum LoS Count: {self.min_los_count}/{len(self.ue_positions)}")
        
        self.valid_indices = [i for i, pos in enumerate(area_positions) 
                             if (0.0 <= pos['z'] <= 100.0 and 
                                 x_min <= pos['x'] <= x_max and 
                                 y_min <= pos['y'] <= y_max)]
        print(f"Found {len(self.valid_indices)} valid positions within bounds")
        print(f"Sample valid positions: {[area_positions[i] for i in self.valid_indices[:2]] if self.valid_indices else 'None'}")
        if not self.valid_indices:
            print("WARNING: No valid positions available!")
        
        self.particles = [Particle(random.choice(self.valid_indices), area_positions) 
                         for _ in range(n_particles)] if self.valid_indices else []
        self.good_positions = []

    def evaluate_fitness(self, position: Dict) -> Tuple[float, int, List[Dict]]:
        pos = [position['x'], position['y'], position['z']]
        los_status = []
        n_k = 0
        eps_values = []
        for i, ue_pos in enumerate(self.ue_positions):
            d_ik = math.sqrt(sum((p - u) ** 2 for p, u in zip(pos, ue_pos)))
            h = pos[2] - ue_pos[2]
            theta = math.asin(h / d_ik) * 180 / math.pi
            eps_los = 1 / (1 + self.c1 * math.exp(-self.c2 * (theta - self.c1)))
            eps_values.append(round(eps_los, 3))
            is_los = eps_los >= self.eps_threshold
            los_status.append({"id": self.target_ues[i], "LoS": 1 if is_los else 0})
            if is_los:
                n_k += 1
        avg_dist = calculate_average_distance(pos, self.ue_positions) if n_k > 0 else np.inf
        print(f"Position {pos}: LoS {n_k}/{len(self.ue_positions)}, Eps values: {eps_values}")
        return avg_dist, n_k, los_status

    def optimize(self) -> List[Dict]:
        if not self.valid_indices:
            print("No optimization possible due to no valid positions.")
            return []
        
        print("\nTesting all valid positions:")
        for idx in self.valid_indices[:50]:  # Limit to 50 for brevity
            pos = self.original_positions[idx]
            score, los_count, los_status = self.evaluate_fitness(pos)
            if los_count >= self.min_los_count:
                self.good_positions.append({
                    'position_index': idx,
                    'position': pos,
                    'avg_distance': round(score, 2),
                    'los_count': los_count,
                    'ues': los_status
                })
        
        for iteration in range(self.n_iterations):
            print(f"Iteration {iteration + 1}/{self.n_iterations}")
            for particle in self.particles:
                current_pos = particle.get_current_position()
                score, los_count, los_status = self.evaluate_fitness(current_pos)
                if los_count >= self.min_los_count:
                    self.good_positions.append({
                        'position_index': particle.current_index,
                        'position': current_pos,
                        'avg_distance': round(score, 2),
                        'los_count': los_count,
                        'ues': los_status
                    })
                if score < particle.best_score:
                    particle.best_score = score
                    particle.best_index = particle.current_index
                new_index = random.choice(self.valid_indices)
                particle.move_to_position(new_index)
            print(f"Found {len(self.good_positions)} positions with at least {self.min_los_count}/{len(self.ue_positions)} LoS")
        
        self.good_positions.sort(key=lambda x: (-x['los_count'], x['avg_distance']))
        unique_positions = []
        seen_indices = set()
        for pos in self.good_positions:
            if pos['position_index'] not in seen_indices:
                seen_indices.add(pos['position_index'])
                unique_positions.append(pos)
        return unique_positions

def visualize_2d_results(input_data: dict, all_areas_data: List[Dict], output_plot_file: str):
    plt.figure(figsize=(12, 8))
    colors = ['r', 'b', 'g', 'm', 'c', 'y']
    all_ues = {ue['id']: ue for ue in input_data['UENodes']}
    
    for area_idx, area_data in enumerate(all_areas_data):
        color = colors[area_idx % len(colors)]
        area_name = area_data['name']
        target_ues = [ue_id - 1 for ue_id in area_data['ues']]
        
        ue_x = [all_ues[ue_id]['position'][0] for ue_id in target_ues]
        ue_y = [all_ues[ue_id]['position'][1] for ue_id in target_ues]
        
        buffer = 5.0
        plt.plot([min(ue_x)-buffer, max(ue_x)+buffer, 
                  max(ue_x)+buffer, min(ue_x)-buffer, min(ue_x)-buffer],
                 [min(ue_y)-buffer, min(ue_y)-buffer, 
                  max(ue_y)+buffer, max(ue_y)+buffer, min(ue_y)-buffer], 
                 f'{color}--', label=f'UE Group {area_name}')
        
        for ue_id in target_ues:
            ue = all_ues[ue_id]
            plt.plot(ue['position'][0], ue['position'][1], f'{color}s', 
                     markersize=8, label=f'UEs Area {area_name}' if ue_id == target_ues[0] else "")
            plt.annotate(f'UE{ue_id + 1}', 
                         xy=(ue['position'][0], ue['position'][1]),
                         xytext=(5, 5), textcoords='offset points')
        
        if area_data['positions']:
            position = area_data['positions'][0]['position']
            print(f"Plotting best position for {area_name}: [x={position['x']:.1f}, y={position['y']:.1f}, z={position['z']:.1f}]")
            plt.plot(position['x'], position['y'], f'{color}o', markersize=8,
                     label=f'UAV position Area {area_name}')
            plt.annotate(f'UAV{area_name}-Best\n(h={position["z"]:.1f}m)', 
                         xy=(position['x'], position['y']),
                         xytext=(5, 5), textcoords='offset points')
        else:
            print(f"No positions to plot for {area_name}")
    
    plt.xlabel('X (meters)')
    plt.ylabel('Y (meters)')
    plt.title('2D View of UEs and Best UAV Position - All Areas (MTOPA Phase 1)')
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    plt.grid(True)
    plt.axis('equal')
    plt.tight_layout()
    plt.savefig(output_plot_file, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Visualization saved as {output_plot_file}")

def process_input_pair(input_file: str, pso_file: str):
    print(f"\nLoading data from {input_file} and {pso_file}...")
    with open(input_file, 'r') as f:
        input_data = json.load(f)
    with open(pso_file, 'r') as f:
        pso_data = json.load(f)
    
    global_bounds = calculate_global_bounds(input_data)
    print("\nGlobal UAV boundaries:")
    print(f"X: [{global_bounds['x_min']:.1f}, {global_bounds['x_max']:.1f}] meters")
    print(f"Y: [{global_bounds['y_min']:.1f}, {global_bounds['y_max']:.1f}] meters")
    print(f"Z: [0.0, 100.0] meters")
    
    results = {}
    all_areas_data = []
    K = len(pso_data)
    for area_name, area_data in list(pso_data.items())[:K]:
        print(f"\nProcessing {area_name}...")
        target_ues_1based = area_data['ues_involved']  # 1-based
        target_ues = [ue_id - 1 for ue_id in target_ues_1based]  # 0-based
        area_ue_positions = [ue["position"] for ue in input_data["UENodes"] 
                            if ue["id"] in target_ues]
        try:
            min_los = len(target_ues)
            good_positions = []
            while min_los >= max(1, len(target_ues) - 3):  # Allow up to 3 NLoS
                print(f"Trying with minimum LoS count: {min_los}")
                pso = PSO(area_data['positions'], target_ues_1based, area_ue_positions, 
                          global_bounds, min_los_count=min_los)
                good_positions = pso.optimize()
                if good_positions:
                    break
                min_los -= 1
            
            results[area_name] = {
                'target_ues': target_ues,
                'positions_found': len(good_positions),
                'good_positions': good_positions
            }
            if good_positions:
                all_areas_data.append({
                    'name': area_name,
                    'ues': target_ues_1based,
                    'positions': good_positions
                })
                best_pos = good_positions[0]['position']
                print(f"Best position for {area_name} before visualization: [x={best_pos['x']:.1f}, y={best_pos['y']:.1f}, z={best_pos['z']:.1f}]")
            print(f"\nResults for {area_name}:")
            print(f"Found {len(good_positions)} positions with at least {min_los}/{len(target_ues)} LoS")
            if good_positions:
                print("\nTop 5 positions (sorted by LoS count, then average distance):")
                for i, pos in enumerate(good_positions[:5]):
                    print(f"{i+1}. Position: [x={pos['position']['x']}, y={pos['position']['y']}, z={pos['position']['z']}]")
                    print(f"   Position index in pso.json: {pos['position_index']}")
                    print(f"   Average distance to UEs: {pos['avg_distance']:.2f} meters")
                    print(f"   LoS connections (n_k): {pos['los_count']} out of {len(target_ues)} UEs")
                    print(f"   UEs LoS status: {[ue for ue in pos['ues']]}")
        except ValueError as e:
            print(f"Error processing area {area_name}: {str(e)}")
            results[area_name] = {
                'target_ues': target_ues,
                'positions_found': 0,
                'good_positions': [],
                'error': str(e)
            }
    
    all_areas_data.sort(key=lambda x: x['name'])
    
    input_base_name = input_file.split('.')[0]
    output_json_file = f"pso_results_{input_base_name}.json"
    output_plot_file = f"pso_results_visualization_{input_base_name}.png"
    
    if all_areas_data:
        visualize_2d_results(input_data, all_areas_data, output_plot_file)
    
    with open(output_json_file, 'w') as f:
        json.dump(results, f, indent=4)
    
    area_success = {area: result['positions_found'] > 0 for area, result in results.items()}
    total_areas = len(results)
    successful_areas = sum(area_success.values())
    
    print(f"\nResults saved to {output_json_file}")
    print("\n" + "="*50)
    print("DETAILED RESULTS FOR ALL AREAS")
    print("="*50)
    for area_name, result in sorted(results.items()):
        print(f"\nResults for {area_name}:")
        print(f"Number of target UEs: {len(result['target_ues'])}")
        print(f"Target UEs: {result['target_ues']}")
        print(f"Total positions found: {result['positions_found']}")
        if result['positions_found'] > 0:
            print(f"LoS Threshold Used: 0.9")
            print("\nTop 5 positions (sorted by LoS count, then average distance):")
            for i, pos in enumerate(result['good_positions'][:5]):
                print(f"{i+1}. Position: [x={pos['position']['x']:.1f}, y={pos['position']['y']:.1f}, z={pos['position']['z']:.1f}]")
                print(f"   Position index in pso.json: {pos['position_index']}")
                print(f"   Average distance to UEs: {pos['avg_distance']:.2f} meters")
                print(f"   LoS connections (n_k): {pos['los_count']} out of {len(result['target_ues'])} UEs")
                print(f"   UEs LoS status: {[ue for ue in pos['ues']]}")
        else:
            print("No valid positions found" if 'error' not in result else f"Error: {result['error']}")
        print("-"*50)
    
    print("\n" + "="*50)
    print("AREA COVERAGE SUMMARY")
    print("="*50)
    print(f"\nTotal number of areas processed: {total_areas}")
    print(f"Areas with successful positions: {successful_areas}/{total_areas}")
    print(f"Coverage rate: {(successful_areas/total_areas)*100:.1f}%")

def main():
    parser = argparse.ArgumentParser(description='PSO optimization for pairs of input and PSO JSON files')
    parser.add_argument('file_pairs', nargs='+', help='Pairs of input and PSO JSON files (e.g., InputA0.json pso_InputA0.json InputA1.json pso_InputA1.json)')
    
    args = parser.parse_args()
    
    # Check if the number of arguments is even (pairs)
    if len(args.file_pairs) % 2 != 0:
        print("Error: Number of arguments must be even (each input file needs a corresponding PSO file)")
        return
    
    # Process pairs of files
    for i in range(0, len(args.file_pairs), 2):
        input_file = args.file_pairs[i]
        pso_file = args.file_pairs[i + 1]
        print(f"\nProcessing pair: {input_file} and {pso_file}")
        try:
            process_input_pair(input_file, pso_file)
        except FileNotFoundError as e:
            print(f"Error: {e}")
        except json.JSONDecodeError:
            print(f"Error: Invalid JSON in {input_file} or {pso_file}")
        except Exception as e:
            print(f"Error processing pair {input_file} and {pso_file}: {str(e)}")
        print("\n" + "="*50 + "\n")

if __name__ == "__main__":
    main()