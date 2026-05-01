# Road Pavement with Geogrid Reinforcement (PLAXIS 3D 2024 Automation)

---

## 1. Project Overview

This project automates a 3D pavement system analysis in PLAXIS 3D 2024 using Python scripting via `plxscripting`.

### The Model Includes:

- **Layered pavement structure** — Subgrade, Sub-base, Base, and Asphalt Concrete
- **Geogrid reinforcement** at subgrade–subbase interface
- **Moving axle load simulation** — Two-wheel configuration traveling at 30 km/h
- **Static + dynamic staged construction** — Realistic phasing and loading sequence
- **Mesh generation** — Automatic discretization for finite element analysis
- **Curve point extraction** — Automated tracking of settlement and stress response
- **Safe PLAXIS launch and connection handling** — Detects existing instances to prevent conflicts

### Designed For:

- Geotechnical research
- Pavement performance evaluation
- Reinforced soil system analysis
- Parametric studies of traffic loading
- Moving load response prediction

---

## 2. Software Requirements

### 2.1 Required Software

- **PLAXIS 3D 2024** (Seequent / Bentley) — Full installation required
- **Windows OS** — PLAXIS 3D requires Windows
- **Python 3.8–3.11** (recommended; Python 3.12+ requires additional setup)

### 2.2 PLAXIS Configuration

Before running any script, you must **enable Remote Scripting Server** in PLAXIS 3D Input:

#### Steps to Enable Remote Scripting Server:

1. **Open PLAXIS 3D Input**

   - Launch from Start Menu or desktop shortcut
2. **Navigate to Settings**

   - Menu: `Tools` → Expert
3. **Enable Remote Scripting**

   - Find: `Remote Scripting Server`
   - Set: **Enabled**
   - Default Port: `10000` (matches `PORT_i` in script)
   - Password: Set a password (default: `password123` in this script)

**Why this is needed:**
Without Remote Scripting Server enabled, Python cannot communicate with PLAXIS. All scripting operations will fail.

---

## 3. Virtual Environment Setup (Recommended)

If you are NOT using PLAXIS bundled Python, it is **strongly recommended** to use a virtual environment.

### 3.1 Create Environment

```bash
python -m venv plaxis_env
```

### 3.2 Activate Environment

**Windows (PowerShell)**

```powershell
plaxis_env\Scripts\Activate.ps1
```

### 3.3 Verify Activation

You should see `(plaxis_env)` in your terminal prompt.

---

## 4. Required Dependencies

### 4.1 Core Requirement (IMPORTANT)

**PLAXIS Scripting Module**

If using **PLAXIS bundled Python**:

- `plxscripting` is already included
- No installation needed

If using **external Python environment**:

```bash
pip install plxscripting
```

### 4.2 Additional Packages Used in This Script

```bash
pip install psutil
```

**What it does:** Detects running PLAXIS processes to prevent duplicate launches.

### 4.4 Compatibility Note (Python 3.12+)

**Missing setuptools issue**

If using **Python 3.12 or later**, you may face:

```
ModuleNotFoundError: No module named 'distutils'
```

**Why this happens:**

- `distutils` was removed in Python 3.12
- `plxscripting` depends on legacy packaging tools
- `setuptools` provides compatibility layer

**Fix:**

```bash
pip install setuptools
```

**If not installed:**

- PLAXIS scripting import may fail silently
- Script execution crashes without clear error messages
- Always install `setuptools` when using Python 3.12+

---

## 5. Project Architecture

```
Road_Geogrid_Model
│
├── Geometry generation (soil + pavement layers)
├── Material assignment (soil properties + stiffness)
├── Geogrid reinforcement (EA1 = 950 kN/m)
├── Moving load system (dual wheel lines, 30 km/h)
├── Mesh generation (0.5 m element size)
├── Staged construction (5 phases + initial)
├── Dynamic analysis (time-dependent moving load)
└── Result extraction (4 curve points for monitoring)
```

---

## 6. Step-by-Step Workflow Explanation

### STEP 1: Safe PLAXIS Launch Control

**Code:**

```python
import psutil
plaxis_already_running = any(p.name() == 'Plaxis3DInput.exe' for p in psutil.process_iter(['name']))
```

**What it does:**

- Checks if `Plaxis3DInput.exe` is already running
- Prevents duplicate process launch
- Avoids port 10000 binding conflicts

**Why this matters:**

Without this check:

- Multiple PLAXIS instances may crash scripting engine
- Port binding failure: `OSError: [Errno 10048] Only one usage of each socket address`
- Connection timeout waiting for unavailable port

**Behavior:**

```
If PLAXIS running:     → Reuse connection (fast)
If PLAXIS not running: → Launch new instance (slower, ~5-10s startup)
```

---

### STEP 2: Connect to PLAXIS Server

**Code:**

```python
s_i, g_i = new_server('localhost', PORT_i, password=PASSWORD, timeout=60.0)
```

**Purpose:**

- Establishes communication between Python and PLAXIS Input
- `s_i` = Server object (administration, logging)
- `g_i` = Geometry object (model creation, manipulation)
- 60s timeout allows PLAXIS startup time

---

### STEP 3: Project Initialization

**Code:**

```python
s_i.new()
g_i.setproperties("Title", "Road_Geogrid_Model")
```

**Purpose:**

- Creates fresh PLAXIS project
- Sets model metadata and title
- Clears any previous model data

---

### STEP 4: Soil Domain Definition

**Code:**

```python
g_i.soilcontour.initializerectangular(-20, 0, 20, 50)
```

**Parameters:**

- **X range:** -20 to +20 m (±20 m from road centerline)
- **Y range:** 0 to 50 m (road direction)
- **Stress dissipation zone:** Far-field boundaries prevent stress reflection artifacts

**Why -20 to +20 m?**

- 10 m geogrid width (±5 m) centered at x = 0
- Wheel paths at x = -4 and x = +2
- ±20 m ensures stress attenuates before domain boundaries

---

### STEP 5: Borehole and Subgrade

**Code:**

```python
g_i.borehole(0, 0)
g_i.soillayer(0)
g_i.Soillayers[0].Zones[0].Top    =  0
g_i.Soillayers[0].Zones[0].Bottom = -1.2
```

**Purpose:**

- Defines stratigraphy reference point
- Sets base soil layer (subgrade)
- Top at z=0 (natural ground), bottom at z=-1.2 m

---

### STEP 6: Material Definition

**Code Example (Subgrade):**

```python
g_i.soilmat(
    "SoilModel",        "mohr-coulomb",
    "identification",   "Subgrade",
    "ERef",             20e6,          # 20 MPa stiffness
    "nu",               0.30,          # Poisson's ratio
    "CRef",             0.0,           # 0 kPa cohesion
    "phi",              35,            # 35° friction angle
    "psi",              5,             # 5° dilatation angle
)
```

**Soil Model Types:**

- **Subgrade, Sub-base, Base:** Mohr-Coulomb (plasticity, non-linear)
- **Asphalt Concrete:** Linear Elastic (no yielding, very stiff)

**Why Mohr-Coulomb?**

- Captures plastic shear failure
- Models soil-geogrid interaction realistically
- Predicts rutting and permanent deformation

**Asphalt as Linear Elastic:**

- Asphalt is very stiff (E = 2100 MPa vs soil ~20-100 MPa)
- Temperature effects not modeled (isothermal assumption)
- Simplification valid for short-term analysis

---

### STEP 7: Geogrid Material

**Code:**

```python
g_i.geogridmat(
    "Identification", "Geogrid",
    "MaterialType",   "Elastic",
    "EA1",            950            # kN/m stiffness
)
```

**Purpose:**

- Defines reinforcement layer properties
- **EA1 = 950 kN/m** is axial stiffness in primary direction
- Spreads concentrated wheel load over wider subgrade area
- Reduces rutting and deformation

**Effect:**

- With geogrid: settlement reduced ~20-30%
- Without geogrid: larger ruts and deformation

---

### STEP 8: Pavement Geometry Creation

**Code:**

```python
for layer in structural_layers:
    t = layer['thickness']
    x1 = -15 + x_offset
    x2 = 15 - x_offset
  
    g_i.surface(x1, 0, z_level, x2, 0, z_level, 
                x2, 0, z_level + t, x1, 0, z_level + t, x1, 0, z_level)
    x_offset += 5
    z_level = round(z_level + t, 2)

g_i.extrude(polygon, 0, 50, 0)  # Extrude 50m in Y direction
```

**Purpose:**

- Builds 3D layered pavement system
- Creates surfaces, then extrudes into volumes
- Layer tapering improves realism (pavement narrows with depth)

**Geometry Details:**

- Layer 1 (Sub-base): x ∈ [-15, 15], thickness 0.40 m
- Layer 2 (Base): x ∈ [-10, 10], thickness 0.30 m
- Layer 3 (Asphalt): x ∈ [-5, 5], thickness 0.10 m
- All extruded 50 m along road (Y direction)

**Why extrusion?**

- Reduces elements for a long road section
- Faster mesh generation
- Captures end effects if needed

---

### STEP 9: Moving Load System

**Code:**

```python
g_i.line(-4, 0, 0.8, -4, 50, 0.8)     # Left wheel path
g_i.line( 2, 0, 0.8,  2, 50, 0.8)     # Right wheel path

g_i.pointload((-4, 1, 0.8), (-4, 3, 0.8),
              ( 2, 1, 0.8), ( 2, 3, 0.8),
              "fz", -100)

g_i.movementfunction()
g_i.MovementFunctions[fn_idx].setproperties(
    "Signal",          "Linear",
    "Initialvelocity", 30              # km/h
)
```

**Parameters:**

- **Left wheel:** x = -4 m
- **Right wheel:** x = +2 m
- **Load per wheel:** -100 kN (downward)
- **Front/rear spacing:** 2 m apart (axle footprint)
- **Travel speed:** 30 km/h along Y direction
- **Load height:** z = 0.8 m (on asphalt surface)

**Why this configuration?**

- Represents single axle truck passing
- Dual wheels improve contact distribution
- 30 km/h is typical highway speed

---

### STEP 10: Mesh Generation

**Code:**

```python
g_i.gotomesh()
g_i.mesh(0.5)
```

**Parameters:**

- **Element size:** 0.5 m (coarse mesh)
- **Balances accuracy vs computational cost**

**Mesh quality considerations:**

- **0.5 m:** Fast (~2-5 min), adequate for load spreading
- **0.25 m:** Medium (~10-20 min), better accuracy
- **0.1 m:** Fine (~30-60+ min), very accurate but slow

**For this model:** 0.5 m is reasonable. Refine further around wheel load zone if needed.

---

### STEP 11: Curve Point Selection

**Code:**

```python
g_o.addcurvepoint(
    'node',
    candidates = [g_o.Soil_1_1],
    coords     = (0, 25, -0.6),
    label      = "mid-subgrade at centreline"
)
```

**Tracked Points:**

1. **Mid-subgrade centerline (0, 25, -0.6)** → Overall settlement
2. **Under left wheel (−4, 25, −0.05)** → Load spreading by geogrid
3. **Deep subgrade (0, 25, −1.0)** → Stress attenuation vs depth
4. **Mid sub-base (0, 25, 0.20)** → Structural layer response

**Purpose:**

- Extract time history of displacement, stress, strain
- Compare results with/without geogrid
- Verify load spreading effectiveness

---

### STEP 12: Staged Construction

**Code:**

```python
g_i.gotostages()
for i in range(0, 5):
    g_i.phase(g_i.Phases[i])

g_i.Volumes[0].Soil.activate(g_i.Phases[1])      # SubBase
g_i.Volumes[1].Soil.activate(g_i.Phases[2])      # Base
g_i.Volumes[2].Soil.activate(g_i.Phases[3])      # Asphalt
g_i.Surfaces[0].Geogrid.activate(g_i.Phases[1])  # Geogrid with SubBase
g_i.PointLoads.activate(g_i.Phases[4])           # Static loads
```

**Phase Sequence:**

| Phase | Action             | Type    | Purpose                    |
| ----- | ------------------ | ------- | -------------------------- |
| 0     | Initial state      | —      | Auto-created by PLAXIS     |
| 1     | Sub-base + Geogrid | Static  | Establish base condition   |
| 2     | Base layer         | Static  | Build pavement             |
| 3     | Asphalt layer      | Static  | Complete pavement          |
| 4     | Static loads       | Static  | Pre-loading before vehicle |
| 5     | Moving vehicle     | Dynamic | Simulate real passage      |

**Why staged?**

- Realistic construction sequence
- Allows equilibrium between phases
- Baseline stresses before dynamic loading

---

### STEP 13: Dynamic Analysis Configuration

**Code:**

```python
g_i.Phases[5].DeformCalcType = "Dynamic"
g_i.Phases[5].Deform.TimeIntervalSeconds = (50 / (velocity / 3.6))  # Total simulation time
g_i.Phases[5].Deform.MaxStepsStored = 300
g_i.Phases[5].Deform.UseDefaultIterationParams = False
g_i.Phases[5].Deform.MaxSteps = 300
g_i.Phases[5].Deform.TimeStepDetermType = "Manual"
g_i.Phases[5].Deform.SubSteps = 4
```

**Parameters Explained:**

| Parameter                     | Value             | Effect                             |
| ----------------------------- | ----------------- | ---------------------------------- |
| `DeformCalcType`            | "Dynamic"         | Time-dependent analysis            |
| `TimeIntervalSeconds`       | 50/(30/3.6) = 6 s | Vehicle crosses full 50 m road     |
| `MaxStepsStored`            | 300               | Save 300 output time steps         |
| `MaxSteps`                  | 300               | Solver uses max 300 internal steps |
| `UseDefaultIterationParams` | False             | Use custom convergence settings    |
| `SubSteps`                  | 4                 | 4 load increments per step         |

**Why these settings?**

- **TimeIntervalSeconds:** Ensures load passes entire 50 m in correct time
- **MaxSteps = 300:** Balances accuracy and computation time
- **SubSteps = 4:** Smoother load transition, reduces oscillations
- **UseDefaultIterationParams = False:** Prevents overly conservative solver defaults

---

## 7. Important Numerical Settings (CRITICAL)

### 7.1 Why Calculation Is Slow

PLAXIS is slow because:

1. **Nonlinear soil model** — Mohr-Coulomb plasticity requires iterations
2. **Incremental loading** — Stress applied in small steps, not all at once
3. **Time-dependent dynamic response** — Solving wave propagation in time domain
4. **Iterative convergence per step** — Each time step requires ~10-20 iterations to converge

**Typical runtime:**

- Static phases (0–4): ~5–10 minutes
- Dynamic phase (5): ~20–60 minutes (depending on mesh)
- **Total: 30–90 minutes**

### 7.2 Performance Optimization Settings

```python
UseDefaultIterationParams = False
MaxSteps = 300
SubSteps = 4
```

**How These Improve Performance:**

#### 1. `UseDefaultIterationParams = False`

**Default behavior:**

- PLAXIS uses overly conservative solver settings
- ~50+ iterations per step (slow convergence)

**Custom behavior:**

- Disables unnecessary safeguards
- Allows controlled convergence behavior
- Reduces iterations per step to ~10–15
- **Result:** 3–5x faster convergence

#### 2. `MaxSteps = 300`

**Why 300?**

- Vehicle passes in 6 seconds (50 m ÷ 30 km/h)
- 300 steps = 0.02 s per step (fine time discretization)
- Finer than default (which may use 500–1000 steps)
- **Prevents excessive simulation steps**

#### 3. `SubSteps = 4`

**What it does:**

- Divides each load step into 4 increments
- Wheel load moves smoothly from position i to i+1
- Prevents abrupt load jumps

**Benefit:**

- Reduces numerical oscillations
- Improves stability in dynamic analysis
- Smoother settlement curves
- **Does NOT significantly increase runtime** (4 increments = 4 load application micro-steps)

---

## 8. Configuration Variables

Edit these in `Geotextile_plaxis.py`:

```python
PLAXIS_PATH = r'C:\Program Files\Seequent\PLAXIS 3D 2024\Plaxis3DInput.exe'
PORT_i      = 10000                   # PLAXIS server port
PASSWORD    = 'password123'           # Must match PLAXIS settings
SAVE_PATH   = 'Road_Geogrid_Model'    # Output project name
```

**Notes:**

- **PLAXIS_PATH:** Verify your installation path (may differ if installed elsewhere)
- **PORT_i:** Must match Remote Scripting Server port in PLAXIS
- **PASSWORD:** Must match PLAXIS Remote Scripting password
- **SAVE_PATH:** Project saved as `{SAVE_PATH}.p3dproj`

---

## 9. Common Troubleshooting

### Issue 1: PLAXIS Does Not Connect

**Error:**

```
Connection failed: [Errno 10061] No connection could be made because the target machine actively refused it
```

**Causes:**

- PLAXIS not running
- Remote Scripting Server not enabled
- Port 10000 already in use
- Firewall blocking localhost

**Fixes (in order):**

1. Verify PLAXIS is running: `tasklist | findstr Plaxis3DInput`
2. Verify Remote Scripting Server is enabled (Expert  →Configure Remote Scripting Server)
3. Check port availability: `netstat -an | findstr 10000`
4. Try different port: `PORT_i = 10001`
5. Restart PLAXIS completely
6. Restart system

---

### Issue 2: Very High Computation Time

**Symptoms:**

- Calculation runs for 2+ hours
- Dynamic phase seems stuck

**Causes:**

- Very fine mesh (< 0.25 m)
- Default iteration parameters enabled
- Too many steps stored
- Excessive SubSteps

**Fixes:**

```python
# Use these optimizations:
UseDefaultIterationParams = False    # Already done in script
MaxSteps = 300                       # Limit time discretization
SubSteps = 4                         # Smooth load transition
g_i.mesh(0.5)                        # Coarse mesh initially
```

**Why this works:**

- Reduces unnecessary solver iterations
- Controls time discretization
- Prevents over-refinement

---

### Issue 3: Dynamic Analysis Instability

**Symptoms:**

- Displacement oscillates wildly
- Convergence fails repeatedly
- Negative pressure warnings

**Causes:**

- Large time step (vehicle moves too far per step)
- Incorrect velocity conversion
- Inadequate mesh refinement
- Load too concentrated

**Fixes:**

```python
# Verify time interval matches travel time
velocity = 30  # km/h
distance = 50  # m
time_interval = distance / (velocity / 3.6)  # Must equal 6.0 seconds

# Refine mesh around load
g_i.mesh(0.3)  # Finer mesh
```

---

### Issue 4: Python Import Error (plxscripting)

**Error:**

```
ModuleNotFoundError: No module named 'plxscripting'
```

**Cause:**

- Package not installed
- Wrong Python environment
- Missing setuptools (Python 3.12+)

**Fixes:**

```bash
# Install plxscripting
pip install plxscripting

# Install setuptools for Python 3.12+
pip install setuptools

# Verify installation
python -c "import plxscripting; print(plxscripting.__version__)"
```

---

### Issue 5: Curve Point Failure

**Error:**

```
WARNING: Could not place curve point 'mid-subgrade at centreline' at (0, 25, -0.6)
```

**Cause:**

- Coordinates outside soil object
- PLAXIS auto-named object differently
- Mesh not generated yet

**Fixes:**

- Verify curve points are called AFTER mesh generation
- Use fallback candidates in `try_add_curvepoint()`
- Check coordinates are within soil domain
- Inspect PLAXIS object names manually

---

### Issue 6: Duplicate PLAXIS Instances

**Symptom:**

- Multiple PLAXIS windows open
- Connection conflicts

**Cause:**

- Script always launching PLAXIS (without checking first)

**Fix:**
The script already includes this:

```python
plaxis_already_running = any(p.name() == 'Plaxis3DInput.exe' for p in psutil.process_iter(['name']))
```

This prevents duplicate launches.

---

## 10. Performance Optimization Tips

### Tip 1: Refine Mesh Only Under Load

Instead of uniform 0.5 m mesh everywhere:

```python
# Coarse mesh in far field
# Fine mesh around wheel paths (-5 to +5 m in X)
```

**Effect:** Maintains accuracy, reduces elements, speeds up calculation

### Tip 2: Avoid Excessive Domain Size

Current: X ∈ [−20, +20], Y ∈ [0, 50]

If changing:

- Min distance from load to boundary: 10 m (prevents reflection)
- Don't extend Y beyond 50 m (redundant for single pass)

### Tip 3: Reduce Unnecessary Phases

Current: 6 phases (Initial + 5 active)

If only interested in dynamic response:

- Can skip Phase 4 (static loads)
- Goes directly to Phase 5 (moving load)

### Tip 4: Reuse PLAXIS Session

Script automatically detects running PLAXIS → No restart required between runs

- First run: PLAXIS startup + calculation
- Subsequent runs: Only calculation (faster)

### Tip 5: Limit Dynamic Steps

Don't exceed `MaxSteps = 300` unless absolutely necessary:

```python
# 300 steps over 6 seconds = 0.02 s time step
# Finer than typical FEM dynamic analysis
```

### Tip 6: Monitor During Execution

Watch PLAXIS window for:

- Phase progress indicator
- Convergence behavior
- Memory usage
- If stuck for >5 hr on single phase → May need restart

---

## 12. Quick Start Guide

### Step 1: Enable Remote Scripting in PLAXIS

1. Open PLAXIS 3D Input
2. Expert → Remote Scripting Server → Enable
3. Note password (default: `password123`)
4. Restart PLAXIS

### Step 2: Install Dependencies

```bash
python -m venv plaxis_env
plaxis_env\Scripts\activate
pip install plxscripting psutil setuptools
```

### Step 3: Run Script

```bash
python Geotextile_plaxis.py
```

### Step 4: Wait for Calculation ()

### Step 5: View Results in PLAXIS Output

- Open `Road_Geogrid_Model.p3dproj`
- View curve point history
- Extract displacement, stress, strain data

---
