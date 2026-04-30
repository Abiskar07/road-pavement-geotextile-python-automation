
#  Road Pavement with Geogrid Reinforcement - PLAXIS 3D 2024
#  Moving load simulation on layered road cross-section
#  Written using the PLAXIS HTTP REST API (plxscripting)

from plxscripting.easy import *
import subprocess
import csv
import os


# Configuration 


PLAXIS_PATH = r'C:\Program Files\Seequent\PLAXIS 3D 2024\Plaxis3DInput.exe'
PORT_i      = 10000
PASSWORD    = 'password123'
SAVE_PATH   = r'C:\PlaxisProjects\Road_Geogrid_Model'
CSV_OUTPUT  = r'C:\PlaxisProjects\road_results.csv'
IMG_OUTPUT  = r'C:\PlaxisProjects\road_displacement.png'


#  HELPER ,Curve point adder with fallback candidates
#  PLAXIS rejects addcurvepoint if the coordinates don't sit inside the given soil object, so we try multiple objects until one accepts the point. 


def try_add_curvepoint(g_o, point_type, candidates, coords, label):
    for obj in candidates:
        try:
            g_o.addcurvepoint(point_type, obj, coords)
            print(f"  Curve point OK : {label} at {coords}")
            return True
        except Exception:
            continue
    print(f"  WARNING: Could not place curve point '{label}' at {coords}")
    return False



# Phase report after calculate()

def report_phases(phases_list):
    lines = []
    for phase in phases_list:
        name    = phase.Identification.value if hasattr(phase.Identification, 'value') else str(phase.Identification)
        loginfo = phase.LogInfo.value        if hasattr(phase.LogInfo,         'value') else str(phase.LogInfo)
        status  = "[OK]  " if loginfo == '0' else "[FAIL]"
        suffix  = "" if loginfo == '0' else f"  -- LogInfo: {loginfo}"
        lines.append(f"  {status}  {name}{suffix}")
    return "\n".join(lines)



#  STEP 1 — Launch PLAXIS 3D Input

print("Starting PLAXIS 3D...")

try:
    plaxis_proc = subprocess.Popen(
        [PLAXIS_PATH,
         f'--AppServerPassword={PASSWORD}',
         f'--AppServerPort={PORT_i}'],
        shell=False
    )
except FileNotFoundError:
    print(f"\nCouldn't find PLAXIS at: {PLAXIS_PATH}")
    print("Check the PLAXIS_PATH variable at the top of this script.")
    exit(1)


#  STEP 2 — Connect to Input server
#  timeout=60 means it waits up to 60 seconds for PLAXIS to finish starting up

print("Waiting for PLAXIS to come online (timeout = 60s)...")

try:
    s_i, g_i = new_server('localhost', PORT_i, password=PASSWORD, timeout=60.0)
    print("Connected to Input server.\n")
except Exception as e:
    print(f"Connection failed: {e}")
    print("Is PLAXIS installed? Is the port free? ")
    exit(1)


#  STEP 3 — New project, soil contour, borehole

s_i.new()
g_i.setproperties("title", "Road_Geogrid_Model")

# Soil contour: x from -20 to +20m, y from 0 to 50m (road direction)
g_i.soilcontour.initializerectangular(-20, 0, 20, 50)

# Single borehole — the model has a uniform cross-section
g_i.borehole(0, 0)

# Subgrade layer: top at z=0, bottom at z=-1.2m
g_i.soillayer(0)
g_i.Soillayers[0].Zones[0].Top    =  0
g_i.Soillayers[0].Zones[0].Bottom = -1.2


#  STEP 4 — Layer definitions
#  Subgrade lives in the borehole; the other three are volumes
#  we'll build manually above z=0 in the structures mode.


layers = [
    {
        'name'            : 'Subgrade',
        'thickness'       : 1.20,
        'E'               : 20e6,
        'nu'              : 0.30,
        'gammaunsat'      : 17.0,
        'gammasat'        : 18.0,
        'cohesion'        : 0.0,
        'friction_angle'  : 35,
        'dilatation_angle': 5,
        'k0'              : 0.426,  
    },
    {
        'name'            : 'SubBase',
        'thickness'       : 0.40,
        'E'               : 50e6,
        'nu'              : 0.30,
        'gammaunsat'      : 18.0,
        'gammasat'        : 20.0,
        'cohesion'        : 20.0,
        'friction_angle'  : 40,
        'dilatation_angle': 14,
        'k0'              : 0.357,
    },
    {
        'name'            : 'Base',
        'thickness'       : 0.30,
        'E'               : 100e6,
        'nu'              : 0.35,
        'gammaunsat'      : 20.0,
        'gammasat'        : 20.0,
        'cohesion'        : 22.0,
        'friction_angle'  : 30,
        'dilatation_angle': 20,
        'k0'              : 0.500,
    },
    {
        'name'       : 'AsphaltConcrete',
        'thickness'  : 0.10,
        'E'          : 2100e6,
        'nu'         : 0.35,  
        'gammaunsat' : 24.0, 
        'gammasat'   : 24.0,
    },
]



#  STEP 5 — Create soil materials
#  Store the returned object in a dict so we never have to guess what PLAXIS decided to call it internally.

materials = {}

for layer in layers:
    if layer['name'] != 'AsphaltConcrete':
        mat = g_i.soilmat(
            "SoilModel",        "mohr-coulomb",
            "identification",   layer['name'],
            "ERef",             layer['E'],
            "nu",               layer['nu'],
            "gammaunsat",       layer['gammaunsat'],
            "gammasat",         layer['gammasat'],
            "CRef",             layer['cohesion'],
            "phi",              layer['friction_angle'],
            "psi",              layer['dilatation_angle'],
            "k0determination",  "manual",
            "k0primary",        layer['k0'],
        )
    else:
        mat = g_i.soilmat(
            "SoilModel",      "LinearElastic",
            "identification", layer['name'],
            "ERef",           layer['E'],
            "nu",             layer['nu'],
            "gammaunsat",     layer['gammaunsat'],
            "gammasat",       layer['gammasat'],
        )
    materials[layer['name']] = mat
    print(f"  Created: {layer['name']}")

# Assign subgrade to the borehole layer 
g_i.Soillayers[0].Soil.Material = materials['Subgrade']


#  STEP 6 — Geogrid material

geogrid_mat = g_i.geogridmat(
    "Identification", "Geogrid",
    "MaterialType",   "Elastic",
    "EA1",            950          # kN/m — stiffness in primary direction
)
print("  Created: Geogrid material")


#  STEP 7 — Pavement layer volumes
#  Each layer is a flat surface that we extrude 50m in Y.
#  The x-extent tapers slightly per layer (x_offset += 5)

print("\nBuilding pavement layer volumes...")
g_i.gotostructures()

x_offset = 0
z_level  = 0.0

structural_layers = [l for l in layers if l['name'] != 'Subgrade']

for layer in structural_layers:
    t  = layer['thickness']
    x1 = -15 + x_offset
    x2 =  15 - x_offset

    g_i.surface(
        x1, 0, z_level,
        x2, 0, z_level,
        x2, 0, z_level + t,
        x1, 0, z_level + t,
        x1, 0, z_level         # close it
    )
    x_offset = x_offset + 5
    z_level  = z_level + t
    print(f"  Surface created for: {layer['name']}, top at z={z_level}m")

print("Extruding surfaces into volumes...")
for polygon in g_i.Surfaces[:]:
    g_i.extrude(polygon, 0, 50, 0)
    g_i.delete(polygon)

# Volumes are in creation order: [0]=SubBase, [1]=Base, [2]=AsphaltConcrete
g_i.Volumes[0].Soil.Material = materials['SubBase']
g_i.Volumes[1].Soil.Material = materials['Base']
g_i.Volumes[2].Soil.Material = materials['AsphaltConcrete']
print("  Materials assigned to volumes.")



#  STEP 8 — Geogrid at the subgrade / sub-base interface
#  10m wide centred on road, at z=0 (the natural ground surface)


g_i.geogrid(-5, 0, 0,  5, 0, 0,  5, 50, 0,  -5, 50, 0)
g_i.Surfaces[0].Geogrid.Material = geogrid_mat
print("  Geogrid placed at z=0.0m (subgrade-subbase interface).")


#  STEP 9 — Moving axle load
#  Two wheel lines running the full 50m road length.
#  Left wheel at x=-4, right wheel at x=+2.
#  Each wheel carries 100 kN (downward).
#  Loads travel at 30 km/h using Linear movement functions.

print("\nSetting up moving axle load...")

# These lines define the travel paths (parallel to road, in Y direction)
g_i.line(-4, 0, 0.8,  -4, 50, 0.8)   # left wheel path
g_i.line( 2, 0, 0.8,   2, 50, 0.8)   # right wheel path

# Two point loads per wheel path (front and rear of axle footprint)
g_i.pointload(
    (-4,  1, 0.8),
    (-4,  3, 0.8),
    ( 2,  1, 0.8),
    ( 2,  3, 0.8),
    "fz", -100
)

# movement paths and velocities
# Points[4..7] are the four load points we just created
for i in range(4, 8):
    g_i.pointmovement(g_i.Points[i])

    if i < 6:
        g_i.Points[i].PointLoad.Movement.Path = g_i.Lines[0]   # left path
    else:
        g_i.Points[i].PointLoad.Movement.Path = g_i.Lines[1]   # right path

    g_i.movementfunction()
    fn_idx = i - 4   # MovementFunctions[0] through [3]

    g_i.MovementFunctions[fn_idx].setproperties(
        "Signal",          "Linear",
        "Initialvelocity", 30       # km/h
    )
    g_i.Points[i].PointLoad.Movement.MovementFunction = g_i.MovementFunctions[fn_idx]

print("  Moving loads configured, v=30 km/h, Fz=-100 kN per wheel.")

#  STEP 10 — Mesh generation

print("\nGenerating mesh (this might take a minute)...")
g_i.gotomesh()
g_i.mesh(0.25)
print("  Mesh done.")


#  STEP 11 — Curve point selection for result history


print("\nSelecting curve points for result tracking...")

output_port = g_i.selectmeshpoints()
s_o, g_o   = new_server('localhost', output_port, password=PASSWORD, timeout=30.0)

# Subgrade points (Soil_1_1 is definitely correct here)

# Centreline, mid-depth of subgrade — good for seeing overall settlement
try_add_curvepoint(
    g_o, 'node',
    candidates = [g_o.Soil_1_1],
    coords     = (0, 25, -0.6),
    label      = "mid-subgrade at centreline"
)

# Under left wheel path, just below geogrid level
# This one shows how much the geogrid is spreading the load
try_add_curvepoint(
    g_o, 'node',
    candidates = [g_o.Soil_1_1],
    coords     = (-4, 25, -0.05),   # 5cm below the geogrid interface
    label      = "subgrade top under left wheel"
)

# Deeper point to see how stress/displacement attenuates with depth
try_add_curvepoint(
    g_o, 'node',
    candidates = [g_o.Soil_1_1],
    coords     = (0, 25, -1.0),
    label      = "deep subgrade at z=-1.0m"
)

# Structural layer point (volume name is unpredictable)
# Try the most common auto-names PLAXIS assigns to extruded volumes.
# If none match, the warning is printed and we continue without it.
structural_volume_candidates = []
for candidate_name in ['Soil_2_1', 'Soil_3_1', 'Soil_4_1', 'Soil_5_1']:
    try:
        structural_volume_candidates.append(getattr(g_o, candidate_name))
    except Exception:
        pass

if structural_volume_candidates:
    try_add_curvepoint(
        g_o, 'node',
        candidates = structural_volume_candidates,
        coords     = (0, 25, 0.20),     # mid sub-base layer
        label      = "mid sub-base layer"
    )
else:
    print("  Note: Could not find structural volume objects by name,skipping that point.")

# Closes the Output window and locks in the curve point selection
g_o.update()
print("  Curve point selection done.\n")



#  STEP 12 — Staged construction
#  Phase sequence:
#    Phases[0] = Initial (auto-created by PLAXIS)
#    Phases[1] = SubBase volume + Geogrid activated
#    Phases[2] = Base volume activated
#    Phases[3] = AsphaltConcrete volume activated
#    Phases[4] = Static point loads applied
#    Phases[5] = Dynamic moving load first pass
#    Phases[6] = Dynamic moving load second pass

print("Configuring staged construction...")
g_i.gotostages()

# We need 6 phases on top of the auto-created Initial phase
for i in range(0, 6):
    g_i.phase(g_i.Phases[i])

# Layer activation — building up the pavement from bottom to top
g_i.Volumes[0].Soil.activate(g_i.Phases[1])        # SubBase
g_i.Volumes[1].Soil.activate(g_i.Phases[2])        # Base
g_i.Volumes[2].Soil.activate(g_i.Phases[3])        # AsphaltConcrete

# Geogrid goes in with the SubBase (same phase) — that's when it's installed
g_i.Surfaces[0].Geogrid.activate(g_i.Phases[1])

# Static load phase before dynamic — so we can see the immediate rut
g_i.PointLoads.activate(g_i.Phases[4])

# Dynamic phases — moving vehicle passes
for i in range(5, 7):
    g_i.Phases[i].DeformCalcType             = "Dynamic"
    g_i.Phases[i].Deform.TimeIntervalSeconds = 1
    g_i.Phases[i].MaxStepsStored             = 20

# reset and update mesh for all non-initial phases
for i in range(1, 7):
    g_i.Phases[i].Deform.ResetDisplacementsToZero = True
    g_i.Phases[i].Deform.UseUpdatedMesh           = True

print("  Phase sequence:")
print("Phases[0] Initial")
print("Phases[1] SubBase + Geogrid (static)")
print("Phases[2] Base layer (static)")
print("Phases[3] Asphalt layer (static)")
print("Phases[4] Static point loads")
print("Phases[5] Dynamic: moving load pass 1")
print("Phases[6] Dynamic: moving load pass 2")


#  STEP 13 — Calculate

print("\nRunning calculation, go grab a coffee, this takes a while...(if you have potato laptop goto sleep...)")

try:
    g_i.calculate()
except Exception as e:
    # PLAXIS sometimes raises even on partial success,
    # just log it and check the phase report below
    print(f"  Note: calculate() raised an exception: {e}")

print("\n--- Calculation Report ---")
print(report_phases(g_i.Phases[:]))
print("--------------------------\n")


#  STEP 14 — Connect to Output and extract results
#  g_i.view() returns the port for the Output server.
#  We must reconnect using new_server() — the old g_o from selectmeshpoints() is long gone after g_o.update().



print("Extracting results from Output...")

try:
    output_port = g_i.view(g_i.Phases[-1])
    s_o, g_o   = new_server('localhost', output_port, password=PASSWORD, timeout=30.0)

    results = []

    for phase in g_o.Phases:
        phase_name = phase.Identification.value if hasattr(phase.Identification, 'value') else str(phase.Identification)

        try:
            utot = g_o.getcurveresults(
                g_o.CurvePoints.Nodes.value[0],
                phase,
                g_o.ResultTypes.Soil.Utot
            )
            uy = g_o.getcurveresults(
                g_o.CurvePoints.Nodes.value[0],
                phase,
                g_o.ResultTypes.Soil.Uy
            )
            results.append({'Phase': phase_name, 'Utot_m': utot, 'Settlement_Uy_m': uy})

        except Exception:
            # Initial phase or phases with no data — not a problem, just skip
            results.append({'Phase': phase_name, 'Utot_m': 'N/A', 'Settlement_Uy_m': 'N/A'})

    # Make sure output folder exists before writing
    os.makedirs(os.path.dirname(CSV_OUTPUT), exist_ok=True)

    with open(CSV_OUTPUT, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['Phase', 'Utot_m', 'Settlement_Uy_m'])
        writer.writeheader()
        writer.writerows(results)

    print(f"  Results saved to: {CSV_OUTPUT}")
    print(f"\n  {'Phase':<30} {'Utot (m)':<20} {'Settlement Uy (m)'}")
    print("  " + "-" * 65)
    for r in results:
        print(f"  {r['Phase']:<30} {str(r['Utot_m']):<20} {str(r['Settlement_Uy_m'])}")

except Exception as e:
    print(f"  Could not extract results: {e}")


#  STEP 15 — Export displacement shading plot as image
#  Requires Pillow: python -m pip install Pillow


try:
    plot            = g_o.Plots[-1]
    plot.ResultType = g_o.ResultTypes.Soil.Utot
    plot.PlotType   = 'shadings'
    plot.Phase      = g_o.Phases[-1]

    image_wrapper = plot.export(1920, 1080)
    image_wrapper.save(IMG_OUTPUT)
    print(f"\n  Displacement plot saved: {IMG_OUTPUT}")

except Exception as e:
    print(f"\n  Plot export skipped: {e}")
    print("  If Pillow isn't installed, run: python -m pip install Pillow")


#  STEP 16 — Wrap up

try:
    g_o.update()
except Exception:
    pass

g_i.save(SAVE_PATH)
print(f"\nProject saved to: {SAVE_PATH}")
print("All done!\n")



#  Model Summary
#
#  Geometry   : 40m wide x 50m long x 1.8m deep road section
#  Subgrade   : 1.2m thick, E=20MPa, MC, phi=35
#  SubBase    : 0.4m thick, E=50MPa, MC, phi=40
#  Base       : 0.3m thick, E=100MPa, MC, phi=30
#  Asphalt    : 0.1m thick, E=2100MPa, Linear Elastic
#  Geogrid    : 10m wide at z=0, EA1=950 kN/m
#  Axle load  : 2 x 100 kN wheels, v=30 km/h
#  Phases     : 3x static construction + 1x static load + 2x dynamic
