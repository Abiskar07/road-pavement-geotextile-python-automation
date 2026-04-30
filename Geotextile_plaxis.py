from plxscripting.easy import *
import subprocess, time

PLAXIS_PATH = r'C:\Program Files\Seequent\PLAXIS 3D 2024\Plaxis3DInput.exe'  # Specify PLAXIS path on server.

PORT_i = 10000 
PORT_o = 10001

PASSWORD = 'password123'

try:
    plaxis_proc = subprocess.Popen([PLAXIS_PATH, f'--AppServerPassword={PASSWORD}', f'--AppServerPort={PORT_i}'], shell=False)  # Start the PLAXIS remote scripting service.
except FileNotFoundError:
    print(f"Error: PLAXIS not found at {PLAXIS_PATH}")
    print("Please check the PLAXIS_PATH variable")
    exit(1)

print("Waiting for PLAXIS to initialize...")
time.sleep(10) 

try:
    s_i, g_i = new_server('localhost', PORT_i, password=PASSWORD)
    s_o, g_o = new_server('localhost', PORT_o, password=PASSWORD)
except Exception as e:
    print(f"Error connecting to PLAXIS server: {e}")
    print("Make sure PLAXIS is installed and the path is correct")
    exit(1)

s_i.new()
g_i.setproperties("title","Road_Geogrid_Model")
g_i.soilcontour.initializerectangular(-20,0,20,50)
g_i.borehole(0,0)
g_i.soillayer(1.2)
g_i.soillayer.bottom=-1.2
# Creating soil layers
layers = [
     {
        'name': 'Subgrade',
        'thickness': 1.20,
        'E': 20e6,
        'nu': 0.30,
        'gammaunsat': 17.0,
        'gammasat': 18.0,
        'cohesion': 0.0,
        'friction_angle': 35,
        'dilatation_angle': 5,
        'kx': 1.0,
        'ky': 1.0,
    },
    {
        'name': 'Sub-base',
        'thickness': 0.40,
        'E': 50e6,
        'nu': 0.30,
        'gammaunsat': 18.0,
        'gammasat': 20.0,
        'cohesion': 20.0,
        'friction_angle': 40,
        'dilatation_angle': 14,
        'kx': 1.0,
        'ky': 1.0,
    },
    {
        'name': 'Base',
        'thickness': 0.30,
        'E': 100e6,
        'nu': 0.35,
        'gammaunsat': 20.0,
        'gammasat': 20.0,
        'cohesion': 22.0,
        'friction_angle': 30,
        'dilatation_angle': 20,
        'kx': 1.0,
        'ky': 1.0,
    },
    {
        'name': 'AsphaltConcrete',
        'thickness': 0.10,
        'E': 2100e6,
        'nu': 0.45,
        'gammaunsat': 20.0,
        'gammasat':20
    },
    ]
#material ko parameter haru
for layer in layers:
    if layer['name']!='AsphaltConcrete':
        g_i.soilmat(
        "SoilModel","mohr-coulomb",
        "identification",layer['name'],
        "ERef",layer['E'],
        "nu",layer['nu'],
        "gammaunsat",layer['gammaunsat'],
        "gammasat",layer["gammasat"],
        "CRef",layer['cohesion'],
        "phi",layer['friction_angle'],
        "psi",layer['dilatation_angle'],
        "k0determination",'manual',
        "k0primary",layer['kx']
        )
    else:
        g_i.soilmat(
            "soilmodel","Linearelastic",
            "identification",layer['name'],
            "ERef",layer['E'],
            "gammaunsat",layer['gammaunsat'],
            "gammasat",layer['gammasat'],
            "nu",layer['nu']
        )
g_i.geogridmat("Identification", "Geogrid", "MaterialType", "Elastic", "EA1", 950)
g_i.Soillayers[0].Soil.Material = g_i.Subgrade
g_i.gotostructures()
#structure banaudai
x=0
t=0
z=0
for structure in layers:
    if structure['name']!="Subgrade":
        g_i.surface(-15+x,0,z,15-x,0,z,15-x,0,structure['thickness']+z,-15+x,0,structure['thickness']+z,-15+x,0,z)
        x=x+5
        z=round(z+structure['thickness'],2)
for polygon in g_i.Surfaces[:]:
    g_i.extrude(polygon, 0, 50, 0) 
    g_i.delete(polygon)
g_i.geogrid(-5,0,0,5,0,0,5,50,0,-5,50,0)
g_i.Volumes[0].Soil.Material=g_i.Subbase
g_i.Volumes[1].Soil.Material=g_i.Base
g_i.Volumes[2].Soil.Material=g_i.AsphaltConcrete
g_i.surfaces[0].Geogrid.Material=g_i.Geogrid
g_i.line(-4,0,0.8,-4,50,0.8)
g_i.line(2,0,0.8,2,50,0.8)
g_i.pointload((-4,1,0.8),(-4,3,0.8),(2,1,0.8),(2,3,0.8),"fz",-100)
for i in range(4,8):
    g_i.pointmovement(g_i.points[i])
    if i<6:
        g_i.points[i].PointLoad.Movement.Path=g_i.lines[0]
    else:
        g_i.points[i].PointLoad.Movement.Path=g_i.lines[1]
    g_i.movementfunction()
    g_i.MovementFunctions[i-4].setproperties("Signal","Linear","Initialvelocity",30)
    g_i.points[i].PointLoad.Movement.MovementFunction.set(g_i.MovementFunctions[i-4])

#mesh
g_i.gotomesh()
g_i.mesh()
g_i.viewmesh()
time.sleep(20)
g_o.close()

#stage construction
g_i.gotostages()

#phase add gardai ani continuous volumes activate gardai
for i in range(0,5):
    g_i.phase(g_i.Phases[i])
    if i<3:
        g_i.volumes[i].activate(g_i.phases[i+1])
g_i.pointloads.activate(g_i.phases[4])
g_i.geogrids.activate(g_i.phases[5])

for i in range(4,6):
    g_i.phases[i].DeformCalcType="Dynamic"
    g_i.phases[i].Deform.TimeIntervalSeconds=1
    g_i.phases[i].MaxStepsStored=20
for i in range(1,6):
    g_i.phases[i].Deform.UseUpdatedMesh=True
    g_i.phases[i].Deform.ResetDisplacementsToZero=True
#calcuate gardai
g_i.calculate()
g_i.view(g_i.phases[3])