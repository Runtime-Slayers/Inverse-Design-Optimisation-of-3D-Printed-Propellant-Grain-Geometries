"""
Inverse-Design Optimisation of 3D-Printed Solid Rocket Propellant Grain
Genetic Algorithm with Burn-Back Simulation
"""
import numpy as np

def burn_rate(pressure_pa, a=3.17e-5, n=0.32):
    """Saint-Robert/Vieille burn rate law: r = a * P^n  (m/s)"""
    return a * (pressure_pa ** n)

def compute_burn_area(geometry, web_burned):
    """
    Simplified burn area for a star-grain with N points.
    geometry = (N_points, inner_r, outer_r, point_depth)
    """
    N, ri, ro, depth = geometry
    # Regressing web reduces star depth
    effective_depth = max(0, depth - web_burned)
    star_perimeter = 2 * N * (ri * np.tan(np.pi / N) + effective_depth)
    base_circle = 2 * np.pi * (ri + web_burned)
    L_grain = 0.3  # 30 cm grain length
    Ab = max(star_perimeter, base_circle) * L_grain
    return Ab

def simulate_burn(geometry, p_chamber=5e6, rho_p=1750, dt=0.001, t_max=5.0):
    """Simulate grain burn-back and thrust profile."""
    thrust_profile = []
    web = 0.0
    t = 0.0
    A_throat = 0.001  # 1 cm^2 nozzle throat
    cf = 1.5          # thrust coefficient
    while t < t_max:
        Ab = compute_burn_area(geometry, web)
        if Ab <= 0:
            break
        r = burn_rate(p_chamber)
        d_web = r * dt
        web += d_web
        P = rho_p * r * Ab / A_throat * cf * 1000
        thrust_profile.append((t, P, Ab))
        t += dt
    return np.array(thrust_profile)

def evaluate_fitness(geometry, target_thrust=5000, target_burn_time=3.0):
    """GA fitness: penalise deviation from target thrust/burn time."""
    profile = simulate_burn(geometry)
    if len(profile) == 0:
        return -1e6
    thrust = profile[:, 1]
    times  = profile[:, 0]
    mean_thrust = thrust.mean()
    burn_time   = times[-1]
    fitness = -(abs(mean_thrust - target_thrust) / target_thrust +
                abs(burn_time - target_burn_time) / target_burn_time)
    return fitness

def genetic_algorithm(pop_size=30, generations=50, seed=42):
    np.random.seed(seed)
    # Genome: [N_points(int), inner_r, outer_r, depth]
    pop = np.random.rand(pop_size, 4)
    pop[:, 0] = np.random.randint(4, 9, pop_size)   # 4-8 star points
    pop[:, 1] = 0.02 + pop[:, 1] * 0.03             # inner radius 2-5 cm
    pop[:, 2] = pop[:, 1] + 0.02 + pop[:, 2] * 0.03 # outer radius
    pop[:, 3] = 0.005 + pop[:, 3] * 0.02            # depth 5-25 mm

    best_fitness = -np.inf
    best_genome  = None
    for gen in range(generations):
        fitness = np.array([evaluate_fitness(
            (int(g[0]), g[1], g[2], g[3])) for g in pop])
        best_idx = np.argmax(fitness)
        if fitness[best_idx] > best_fitness:
            best_fitness = fitness[best_idx]
            best_genome  = pop[best_idx].copy()
        # Selection + crossover + mutation
        order = np.argsort(fitness)[::-1]
        parents = pop[order[:pop_size//2]]
        children = []
        for i in range(pop_size // 2):
            p1, p2 = parents[i], parents[np.random.randint(pop_size//2)]
            cut = np.random.randint(1, 4)
            child = np.concatenate([p1[:cut], p2[cut:]])
            child += np.random.randn(4) * 0.002
            children.append(child)
        pop = np.vstack([parents, np.array(children)])
        if (gen + 1) % 10 == 0:
            print(f"  Gen {gen+1:3d}  best fitness={best_fitness:.4f}")
    return best_genome, best_fitness

if __name__ == "__main__":
    print("Running genetic algorithm for propellant grain optimisation...")
    best, fit = genetic_algorithm(pop_size=30, generations=50)
    print(f"  Best geometry: N={int(best[0])} points, ri={best[1]*100:.1f}cm, "
          f"ro={best[2]*100:.1f}cm, depth={best[3]*1000:.1f}mm")
    print(f"  Best fitness : {fit:.4f}")
    profile = simulate_burn((int(best[0]), best[1], best[2], best[3]))
    if len(profile):
        print(f"  Burn time    : {profile[-1,0]:.2f}s")
        print(f"  Mean thrust  : {profile[:,1].mean():.1f} N")
    print("Propellant grain optimisation complete.")
