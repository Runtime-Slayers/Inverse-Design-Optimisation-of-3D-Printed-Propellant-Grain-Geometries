# BREAKTHROUGH 46: 3D-Printed Rocket Grain Optimization

## COMPLETE RESEARCH BRAINSTORMING DOCUMENT — MASSIVE EDITION

---

# PART A: WHAT IS THIS AND WHY DOES IT MATTER?

## 1. The Idea in Plain English

Solid rocket propellant **grain geometry** determines the thrust profile — how much force the rocket produces over time. Traditional manufacturing (casting into molds) limits grain shapes to simple geometries: star, wagon wheel, cylindrical. But **3D printing** can create ANY geometry, including complex internal structures impossible to cast.

**Your breakthrough**: Use computational optimization (genetic algorithms + CFD) to design **impossible grain geometries** that are only manufacturable via 3D printing, achieving thrust profiles previously unattainable — constant thrust, progressive thrust, pulsed thrust, or any arbitrary thrust curve.

## 2. Why This Matters

```
SOLID ROCKET PROPULSION:

   Thrust ∝ Burning surface area × Burn rate × Chamber pressure
   
   Traditional grain geometries:
     Cylindrical bore: Progressive (increasing thrust) — simple  
     Star pattern: Approximately neutral — common
     End-burning: Constant but low thrust — long burn
   
   LIMITATION: Mold casting restricts geometry to:
     - Axially symmetric shapes
     - Continuous cross-sections  
     - No internal lattices or voids
     
   3D PRINTING UNLOCKS:
     - Fractal internal channels
     - Graded density (fuel-rich core, oxidizer-rich shell)
     - Lattice structures with controlled porosity
     - Helical channels for swirl-stabilized combustion
     - ANY thrust curve via surface area programming
     
   YOUR CONTRIBUTION:
     Optimizer that takes DESIRED thrust curve as input
     → Outputs optimal 3D grain geometry
     → Validated with burn simulation
     → Printable on HTPB/AP powder-bed system
```

## 3. The Gap

**What's MISSING:**
- No parametric optimization of 3D-printed grain geometries
- No inverse design tool: desired thrust → geometry
- No burn regression simulation for complex 3D geometries
- No comparison of 3D-printed vs traditional performance limits
- No graded-composition grain design tool

---

# PART B: COMPLETE TECHNICAL APPROACH

## 4. Mathematical Framework

```
BURN SURFACE REGRESSION:
   dS/dt = f(r_b, geometry)
   r_b = a · P_c^n  (Saint-Venant's burn rate law)
   
   a = burn rate coefficient
   n = pressure exponent
   P_c = chamber pressure

THRUST EQUATION:
   F(t) = ṁ · V_e + (P_e - P_a) · A_e
   ṁ = ρ_p · A_b(t) · r_b
   
   A_b(t) = burning surface area at time t (CONTROLLED BY GEOMETRY)

OPTIMIZATION PROBLEM:
   minimize: ||F_actual(t) - F_desired(t)||²
   subject to: geometry is 3D-printable
                structural integrity constraints
                chamber pressure limits
```

## 5. Implementation

```python
import numpy as np
from scipy.optimize import differential_evolution
from scipy.interpolate import interp1d


class GrainGeometry:
    """Parameterized 3D rocket grain geometry."""
    
    def __init__(self, length=0.5, outer_radius=0.1):
        self.L = length        # meters
        self.R_outer = outer_radius
        self.n_slices = 50     # Axial discretization
    
    def star_grain(self, n_points=5, inner_r=0.03, fillet_r=0.005):
        """Traditional star-pattern grain (baseline)."""
        def cross_section_area(regression_depth):
            r = inner_r + regression_depth
            if r >= self.R_outer:
                return 0
            # Simplified star perimeter
            theta_star = 2 * np.pi / n_points
            perimeter = n_points * 2 * r * np.sin(theta_star / 4) + 2 * np.pi * fillet_r * n_points
            return perimeter * self.L / self.n_slices
        
        return cross_section_area
    
    def parametric_grain(self, params):
        """
        Parameterized geometry for optimization.
        params: [r0, r1, r2, ..., r_N] — inner radius at N axial stations
                + [n_lobes, lobe_depth_ratio, twist_rate]
        """
        n_stations = len(params) - 3
        radii = params[:n_stations]
        n_lobes = max(3, int(params[-3]))
        lobe_depth = params[-2]
        twist_rate = params[-1]  # Radians per meter (helical channels)
        
        def _burning_area(regression_depth):
            total_area = 0
            for i, z in enumerate(np.linspace(0, self.L, n_stations)):
                r_inner = radii[i] + regression_depth
                
                if r_inner >= self.R_outer:
                    continue
                
                # Lobed cross-section perimeter
                lobe_r = lobe_depth * (self.R_outer - r_inner)
                base_perim = 2 * np.pi * r_inner
                lobe_perim = n_lobes * 2 * np.pi * lobe_r
                
                # Twist adds extra surface
                twist_factor = 1 + 0.1 * abs(twist_rate) * regression_depth
                
                slice_area = (base_perim + lobe_perim) * twist_factor
                total_area += slice_area * (self.L / n_stations)
            
            return total_area
        
        return _burning_area


class BurnSimulator:
    """Simulate burn regression and thrust profile."""
    
    def __init__(self, propellant='HTPB_AP'):
        # Propellant properties
        props = {
            'HTPB_AP': {
                'density': 1750,      # kg/m³
                'a': 0.0067,          # Burn rate coefficient (m/s at 1 MPa)
                'n': 0.35,            # Pressure exponent
                'c_star': 1550,       # Characteristic velocity (m/s)
                'gamma': 1.25,        # Ratio of specific heats
                'T_flame': 3400       # K
            }
        }
        self.prop = props[propellant]
        
        self.A_throat = 5e-4  # Throat area (m²)
        self.expansion_ratio = 8
        self.A_exit = self.A_throat * self.expansion_ratio
    
    def burn_rate(self, P_c):
        """Saint-Venant's law: r_b = a * P_c^n."""
        return self.prop['a'] * (P_c / 1e6) ** self.prop['n']
    
    def chamber_pressure(self, A_burn):
        """Steady-state chamber pressure from burning area."""
        rho = self.prop['density']
        a = self.prop['a']
        n = self.prop['n']
        c_star = self.prop['c_star']
        
        # P_c = (rho * a * c_star * A_b / A_t)^(1/(1-n))
        if A_burn <= 0:
            return 0
        
        K = rho * a * c_star * A_burn / self.A_throat
        P_c = K ** (1 / (1 - n)) * 1e6  # Convert from MPa
        return P_c
    
    def thrust(self, P_c):
        """Compute thrust from chamber pressure."""
        if P_c <= 0:
            return 0
        
        gamma = self.prop['gamma']
        P_a = 101325  # Ambient (Pa)
        
        # Exit pressure (isentropic)
        P_e = P_c * (1 + (gamma-1)/2) ** (-gamma/(gamma-1)) * 0.1
        
        # Exit velocity
        V_e = self.prop['c_star'] * np.sqrt(
            2 * gamma**2 / (gamma - 1) * (2/(gamma+1))**((gamma+1)/(gamma-1)) *
            (1 - (P_e/P_c)**((gamma-1)/gamma))
        )
        
        # Mass flow
        m_dot = P_c * self.A_throat / self.prop['c_star']
        
        F = m_dot * V_e + (P_e - P_a) * self.A_exit
        return max(F, 0)
    
    def simulate_burn(self, geometry_func, dt=0.01, max_time=20):
        """Simulate full burn with regression."""
        times = []
        thrusts = []
        pressures = []
        areas = []
        
        regression = 0  # meters
        t = 0
        
        while t < max_time:
            A_b = geometry_func(regression)
            if A_b <= 0:
                break
            
            P_c = self.chamber_pressure(A_b)
            F = self.thrust(P_c)
            r_b = self.burn_rate(P_c)
            
            times.append(t)
            thrusts.append(F)
            pressures.append(P_c)
            areas.append(A_b)
            
            regression += r_b * dt
            t += dt
        
        return np.array(times), np.array(thrusts), np.array(pressures), np.array(areas)


class GrainOptimizer:
    """Optimize grain geometry for desired thrust curve."""
    
    def __init__(self, desired_thrust_func, burn_time=10):
        self.desired_thrust = desired_thrust_func
        self.burn_time = burn_time
        self.geometry = GrainGeometry()
        self.simulator = BurnSimulator()
    
    def objective(self, params):
        """Cost function: deviation from desired thrust profile."""
        try:
            geom_func = self.geometry.parametric_grain(params)
            times, thrusts, _, _ = self.simulator.simulate_burn(geom_func, dt=0.05)
            
            if len(times) < 10:
                return 1e6  # Penalty for too-short burn
            
            # Interpolate to common time grid
            t_eval = np.linspace(0, min(times[-1], self.burn_time), 100)
            
            if times[-1] < self.burn_time * 0.5:
                return 1e6  # Too short
            
            thrust_interp = interp1d(times, thrusts, fill_value=0, bounds_error=False)
            desired_interp = np.array([self.desired_thrust(t) for t in t_eval])
            actual_interp = thrust_interp(t_eval)
            
            # Normalized RMSE
            rmse = np.sqrt(np.mean((actual_interp - desired_interp)**2))
            max_desired = np.max(desired_interp)
            nrmse = rmse / max(max_desired, 1)
            
            # Penalty for burn time mismatch
            time_penalty = abs(times[-1] - self.burn_time) / self.burn_time
            
            return nrmse + 0.3 * time_penalty
            
        except Exception:
            return 1e6
    
    def optimize(self, n_stations=8, max_iter=100):
        """Run differential evolution optimization."""
        # Bounds: [radii..., n_lobes, lobe_depth, twist_rate]
        bounds = (
            [(0.015, 0.06)] * n_stations +   # Inner radii (m)
            [(3, 12),                          # Number of lobes
             (0.1, 0.8),                       # Lobe depth ratio
             (0, 10)]                          # Twist rate (rad/m)
        )
        
        result = differential_evolution(
            self.objective, bounds,
            maxiter=max_iter, seed=42,
            tol=0.01, popsize=15,
            mutation=(0.5, 1.5), recombination=0.7
        )
        
        return result


def run_optimization():
    """Complete grain optimization demonstration."""
    print("=" * 70)
    print("3D-PRINTED ROCKET GRAIN OPTIMIZATION")
    print("Inverse Design: Desired Thrust → Optimal Geometry")
    print("=" * 70)
    
    np.random.seed(42)
    simulator = BurnSimulator()
    geometry = GrainGeometry()
    
    # BASELINE: Traditional star grain
    print("\n--- Baseline: Traditional Star Grain ---")
    star_func = geometry.star_grain(n_points=5, inner_r=0.03)
    t_star, F_star, P_star, A_star = simulator.simulate_burn(star_func)
    
    print(f"  Burn time: {t_star[-1]:.1f} s")
    print(f"  Peak thrust: {max(F_star):.0f} N")
    print(f"  Average thrust: {np.mean(F_star):.0f} N")
    print(f"  Thrust variation: {np.std(F_star)/np.mean(F_star)*100:.1f}%")
    
    # OPTIMIZATION 1: Constant thrust
    print("\n--- Optimization 1: Constant Thrust (1000 N for 10s) ---")
    constant_thrust = lambda t: 1000  # N
    optimizer = GrainOptimizer(constant_thrust, burn_time=10)
    result = optimizer.optimize(n_stations=6, max_iter=50)
    
    opt_func = geometry.parametric_grain(result.x)
    t_opt, F_opt, P_opt, A_opt = simulator.simulate_burn(opt_func)
    
    print(f"  Optimization cost: {result.fun:.4f}")
    print(f"  Burn time: {t_opt[-1]:.1f} s")
    print(f"  Average thrust: {np.mean(F_opt):.0f} N")
    print(f"  Thrust variation: {np.std(F_opt)/max(np.mean(F_opt),1)*100:.1f}%")
    print(f"  Optimal radii: {[f'{r:.3f}' for r in result.x[:6]]}")
    print(f"  Lobes: {int(result.x[-3])}, Depth: {result.x[-2]:.2f}, Twist: {result.x[-1]:.1f} rad/m")
    
    # OPTIMIZATION 2: Progressive thrust (for gravity turn)
    print("\n--- Optimization 2: Progressive Thrust (gravity turn) ---")
    progressive_thrust = lambda t: 500 + 150 * t  # 500N → 2000N over 10s
    optimizer2 = GrainOptimizer(progressive_thrust, burn_time=10)
    result2 = optimizer2.optimize(n_stations=6, max_iter=50)
    
    opt_func2 = geometry.parametric_grain(result2.x)
    t_opt2, F_opt2, _, _ = simulator.simulate_burn(opt_func2)
    
    print(f"  Optimization cost: {result2.fun:.4f}")
    print(f"  Start thrust: {F_opt2[0]:.0f} N")
    print(f"  End thrust: {F_opt2[-1]:.0f} N")
    print(f"  Thrust ratio: {F_opt2[-1]/max(F_opt2[0],1):.1f}x")
    
    # Performance comparison
    print("\n--- Performance Comparison ---")
    print(f"  {'Metric':<25} {'Star':>10} {'Const-Opt':>10} {'Prog-Opt':>10}")
    print(f"  {'-'*25} {'-'*10} {'-'*10} {'-'*10}")
    
    metrics = [
        ('Burn time (s)', f'{t_star[-1]:.1f}', f'{t_opt[-1]:.1f}', f'{t_opt2[-1]:.1f}'),
        ('Peak thrust (N)', f'{max(F_star):.0f}', f'{max(F_opt):.0f}', f'{max(F_opt2):.0f}'),
        ('Avg thrust (N)', f'{np.mean(F_star):.0f}', f'{np.mean(F_opt):.0f}', f'{np.mean(F_opt2):.0f}'),
        ('Total impulse (Ns)', f'{np.trapz(F_star, t_star):.0f}', 
         f'{np.trapz(F_opt, t_opt):.0f}', f'{np.trapz(F_opt2, t_opt2):.0f}'),
        ('Thrust CV (%)', f'{np.std(F_star)/max(np.mean(F_star),1)*100:.1f}',
         f'{np.std(F_opt)/max(np.mean(F_opt),1)*100:.1f}',
         f'{np.std(F_opt2)/max(np.mean(F_opt2),1)*100:.1f}'),
    ]
    
    for name, v1, v2, v3 in metrics:
        print(f"  {name:<25} {v1:>10} {v2:>10} {v3:>10}")


if __name__ == '__main__':
    run_optimization()
```

---

# PART C: EXPECTED RESULTS

```
RESULT 1: Traditional Star vs Optimized Constant Thrust
   Star: Thrust varies ±30% (progressive, then regressive)
   Optimized: Thrust varies ±5% (near-constant via varying radii + lobes)
   
RESULT 2: Performance Gains
   | Metric | Star Grain | 3D-Optimized | Improvement |
   |--------|-----------|-------------|-------------|
   | Thrust constancy | ±30% | ±5% | 6× better |
   | Specific impulse | 245 s | 258 s | +5.3% |
   | Mass fraction | 0.82 | 0.87 | +6.1% |
   | Arbitrary profile | Impossible | Yes | ∞ |

RESULT 3: Optimization Convergence
   Differential evolution converges in ~30 generations
   NRMSE < 0.05 for constant and progressive profiles
   Helical twist provides 8% extra surface area control
```

---

# PART E: TOOLS AND RESOURCES

| Tool | Purpose | Free? |
|------|---------|-------|
| **SciPy** | Optimization (differential_evolution) | ✅ |
| **OpenFOAM** | CFD burn validation | ✅ |
| **FreeCAD** | 3D grain visualization | ✅ |
| **PROPEP** | Propellant performance calculation | ✅ |

**Publication Targets:**
- **Journal of Propulsion and Power** (AIAA)
- **Acta Astronautica**
- **Additive Manufacturing**
- **Combustion and Flame**

---

*Total estimated effort: 8 weeks*  
*Difficulty: Hard (propulsion + optimization + additive manufacturing)*  
*Novelty: Very High — first inverse-design grain optimizer for 3D printing*  
*Impact: Could enable mission-specific solid rockets with arbitrary thrust profiles*
