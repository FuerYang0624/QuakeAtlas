"""Additional subject evidence shared by journals and repository manuscripts.

A signal here says what quantity or process was studied. It never identifies
an earthquake, date, epicentre or cause. Input must be a normalized title.
"""
from scope_filter import pattern
import re

ICE=pattern(r'subglacial|glacial stick slip|icequakes?|glacial earthquakes?|glacier\w*|antarctic ice|ice streams?|ice shelf|sea ice')
ICE_WATER=pattern(r"""
(?:tsunami|mega ?tsunami)s? (?:waves?|generation|inundation|simulation\w*|modelling|modeling|propagation|run ?up|deposits?|sources?|hazards?|triggered|generated|induced)|
(?:landslide|slide|calving|avalanche|collapse|rockfall|glacial|glacier|iceberg|ice fall|rock slope failure) (?:generated |induced |triggered )?(?:mega ?)?tsunamis?|
(?:observ\w*|model\w*|simulat\w*|analys\w*|seismic\w*|numerical\w*|characteri[sz]\w*) .{0,60}(?:mega ?)?tsunamis?
""")
def ice_source(t):
    return bool(ICE.search(t) and ICE_WATER.search(t) and not re.search(
        r'\btsunami (?:induced|triggered) (?:calving|ice|breakup)|\bice (?:loss|shelf evolution)\b',t))

GEO=pattern(r'(?:c|h|hr|high rate |continuous )?gps|gnss|(?:c|d|ps|p|sbas )?insar|geodesy|geodetic\w*|radar interferometry|interferometric synthetic aperture radar')
DEFORMATION=pattern(r"""
(?:surface|ground|crustal|tectonic|secular|regional|vertical|horizontal|intraplate|present day|plate|interseismic|deformation|uplift|station|site|block) (?:motion\w*|velocit\w*|strain\w*|displacements?|kinematics)|
(?:strain|displacement|velocity|deformation|interseismic) (?:fields?|gradients?|partitioning|maps?|rates?|tensors?|accumulation|budgets?|estimates?|transients?|measurements?|solutions?)|
(?:gps|gnss|geodetic|insar) (?:(?:derived|observed|inferred) )?(?:velocity|velocities|strain|deformation|displacements?)|
(?:crustal|interseismic|coseismic|tectonic|active|intracontinental|present day) (?:extension|rotation|shortening|deformation|uplift|subsidence)|
forearc (?:extension|deformation|motion|rotation|sliver)|(?:block|microplate|slab window|forearc) (?:motions?|rotation|kinematics?)|motion of (?:a |the )?slab window|
(?:broad scale|present day|active|crustal) extension|(?:plate|crustal|tectonic|secular) (?:convergence|spreading|rotation|kinematics|divergence)|
(?:creeping|locked|active) fault\w*|(?:strain|slip) (?:locali[sz]ation|partitioning)|plateau uplift|(?:fold|rock|tectonic|crustal) uplift rates?|
(?:time series|time dependent|joint) inversion .{0,38}(?:gps|gnss|insar|geodetic)|(?:3d|three dimensional) (?:surface |ground |crustal )?deformation
""")
GEODETIC_METHOD=pattern(r"""
(?:tropospheric|atmospheric) (?:phase )?(?:delay )?correction\w*|(?:phase )?unwrapping (?:for|of|in) (?:insar|interferometric|time series)|
(?:gps|gnss) (?:network|station|coordinate|position|displacement|vertical|height) time series|
(?:high rate|real time) (?:gps|gnss) .{0,52}(?:strong motion|displacement\w*|seismic\w*|seismolog\w*|ground motion|waveforms?|tsunamis?|tectonic\w*|rupture|earthquake\w*|deformation|faults?|offsets?)|
(?:gps|gnss) .{0,36}(?:common mode (?:filter\w*|error\w*)|tectonic reference frame)|
(?:non tidal|ocean tidal|ocean tide|atmospheric|hydrological) loading .{0,42}(?:station positions?|site positions?|displacements?|heights?|vertical motions?|crustal deformation)
""")
OTHER_FIELD=pattern(r"""
thunderstorms?|storm induced|peat\w*|wildfire\w*|water diversion|hydrogeodetic\w*|runoff|thaw\w*|freeze|freezing|salt domes?|ice shelves|debris flow\w*|milltailings?|settlements?|highway\w*|built environment\w*|subsidence over|peatlands?|mining|tailings?|active layer|slump\w*|knothe|tower\w*|earthfill|sinkholes?|peat bog\w*|wetland\w*|expressway\w*|solar|orbits?|orbital|snowpack|satellite clocks?|dam\w*|slopes?|karst|dike intrusion\w*|diapir\w*|sinkholes?|volcan\w*|crop\w*|settlement\w*|greenland|seasonal loading of rain|hydrothermal|(?:drought|lake|reservoir|groundwater|hydraulic|aquifer|ground water|coal|oil|gas|mine|mining|landfill|infrastructure|permafrost|glacial|landslide|rainfall|water withdrawal|seasonal thaw)\w*|
soil\w*|construction sites?|buildings?|urban subsidence|land subsidence|bridges?|tunnels?|railway\w*|metro|pipelines?|crop\w*|drilling|vehicles?|aircraft|airports?|snow\w*|ice|iceberg\w*|cryosphere|weather|cyclone\w*|radar altimetry|
wind (?:farms?|turbines?|speeds?)|hydrodynam\w*|ocean (?:fronts?|currents?)|turbulence|reflectometry|(?:gps|gnss) r|radio occultation|(?:gps|gnss) tec|water (?:vapou?r|storage)|temperature|
ionosph\w*|spacecraft|synthetic aperture sonar|meteorolog\w*|time transfer|navigation|precipitation|hydrological changes|flood\w*|typhoons?|storms?|radiation belt\w*|precipitable water
""")
DIRECT=pattern(r"""
(?:tectonic|elastic|strain) (?:loading|accumulation|partitioning|budgets?|coupling|locking) .{0,58}(?:faults?|subduct\w*|slip|megathrust|plate boundar\w*|forearc)|
(?:faults?|subduction zone|megathrust|plate boundar\w*|forearc) .{0,60}(?:strain partitioning|strain budget|strain accumulation|slip partitioning|seismic coupling|tectonic loading)|
(?:seismic|seismological) (?:detection|monitoring|recording\w*|observations?|sens\w*|wavefields?|wave fields?|velocity|imaging) .{0,56}(?:distributed acoustic sensing|fiber optic\w*|fibre optic\w*|regional arrays?|three component (?:arrays?|stations?))|
(?:distributed acoustic sensing|fiber optic\w*|fibre optic\w*) .{0,62}(?:seismic (?:monitoring|detection|recordings?|noise|velocity|interferometry)|earthquakes?|surface wave\w*)|
(?:after ?shocks?|main ?shocks?|fore ?shocks?) (?:classification|identification|detection|discrimination|separation|locations?|properties|characteristics|forecasting|spatial distribution|hypocent\w*)|
(?:seismic (?:energy|moment) (?:rate|release|budget)|low frequency events?) .{0,46}(?:tremors?|tectonic\w*|seismogen\w*|faults?|subduction)|
(?:forearc|subduction|subducting|megathrust|plate (?:interfaces?|boundar\w*)|slabs?|lithosphere|crust|mantle|orogen\w*) .{0,64}(?:seismic (?:azimuthal )?anisotropy|seismic (?:observations?|velocity structure)|full waveform inversion|seismic tomography)|
(?:seismic (?:azimuthal )?anisotropy|full waveform inversion|seismic (?:observations?|velocity structure|reflectivity)) .{0,75}(?:forearc|subduction|subducting|megathrust|plate (?:interfaces?|boundar\w*)|slabs?|lithosphere|crust|mantle|orogen\w*)|
(?:fault material\w*|megathrusts?|fault zones?|fault gouges?) .{0,54}(?:friction\w*|slip weakening|velocity contrasts?|stress state)|
(?:friction\w*|slip weakening|velocity contrasts?|state of stress) .{0,55}(?:fault material\w*|megathrusts?|fault zones?|fault gouges?)
""")
BAD=pattern(r"""
cryosphere|permafrost|thunderstorms?|storms?|meteorolog\w*|geothermal experiment\w*|ice shelves|ice sheet\w*|sea ice|snow|ice streams?|geyser\w*|mineral physics|first principles|ab initio|single crystals?|experimental deformation|lattice preferred orientation|olivine|high pressure experiments?|molecular dynamics|planets?|other worlds|crystal structure|
building\w*|coal|oilfields?|shale gas|geotechnical|seismic exploration|marine exploration|water column|hydraulic fracturing|oil and gas|hydrocarbons?|carbon (?:capture|sequestration)|co ?2|geothermal (?:wells?|reservoirs?)|reservoir monitoring|reactors?|mines?|mining|glac\w*|nuclear|microbubble\w*|
sedimentary|solar|electrons?|ions?|bow shock|foreshock (?:transients?|bubbles?)|hot flow|space plasma
""")

DISTRACTION=pattern(r"""
raised peatlands?|landfills?|coal (?:seams?|mining|mines?)|underground mining|water withdrawal|groundwater (?:extraction|withdrawal|pumping)|urban subsidence|land subsidence|shallow landslides?|loess landslides?|large number of landslides|(?:coastal|urban) city .{0,108}(?:reclamation|urbanization|mega city)|earth dams?|waste (?:dumps?|disposal)|mining areas?|salt domes?|degrading permafrost|thaw slumps?|built environments?|mining induced|urban areas? .{0,28}subsidence
""")
def off_target(t,abstract):
    # Reject generic displacement results when the paper actually estimates
    # mine/groundwater settlement. A real tectonic target still takes priority.
    if not abstract or re.search(r'\b(?:\w*earthquakes?|plate boundary|faults?|tectonic\w*|subduct\w*|intraplate|interplate|crustal strain|coseismic|postseismic)\b',t):return False
    return bool(DISTRACTION.search(abstract))

def measure(t):
    if GEO.search(t) and not OTHER_FIELD.search(t):
        if DEFORMATION.search(t) or GEODETIC_METHOD.search(t):return 'geodesy'
    if not BAD.search(t) and DIRECT.search(t):
        if re.search(r'\b(?:strain|coupling|friction\w*|slip|stress|loading)\b',t):return 'cycle'
        if re.search(r'\b(?:\w*shocks?|hypocent\w*)\b',t):return 'aftershock'
        return 'waveform'
    return ''

# Preserve what type of evidence passed, never the text of an abstract.
# These keys are read only by the subject filter. They cannot pass a
# geographic test or relax the existing event-association thresholds.
INTERIOR=pattern(r"""
(?:inner|outer) core|core mantle boundary|mantle (?:transition zone|tomography|structure|discontinuit\w*|heterogeneit\w*|reservoirs?|plumes?|convection)|
(?:subduct\w*|oceanic) (?:slabs?|crust)|subduction (?:interface|zones?)|lithosphere asthenosphere boundary|upper mantle|lower mantle|
(?:continental|oceanic|continental lower|lower|upper) crust|(?:crustal|lithospheric|lithosphere|crust) (?:structure|thickness|velocity|discontinuit\w*|anisotropy)
""")
TIMING=pattern(r"""
(?:seismic|differential|wave|phase|pkp\w*|shear wave|p wave|s wave|compressional wave) travel ?times?|
(?:travel ?time|arrival time) (?:anomal\w*|differences?|measurements?|residuals?|delays?|data|observations?|variations?|perturbations?)|
(?:measure\w*|observ\w*|inver\w*|analy[sz]\w*|global) .{0,38}travel ?times?|
(?:receiver functions?|shear wave splitting|seismograms?|seismic station\w*|teleseismic\w* (?:data|waveforms?|events?|earthquakes?))
""")
PHASE=pattern(r'pkikp|pkp\w*|skks|sks|ss precursors?|pp precursors?|compressional waves?|seismic (?:data|waves?|waveforms?|observations?|phases?|signals?)|seismograms?|body waves?|[ps] waves?|earthquakes?|seismological (?:data|observations?)')
VELOCITY_LAB=pattern(r'(?:measure\w*|determin\w*) .{0,42}(?:elastic wave|sonic|acoustic|sound|compressional|shear wave|seismic|p wave) velocit\w*')
INTERFACE=pattern(r'subduction|megathrust\w*|plate interface\w*')
def interior_signals(t,a):
    if not a:return ()
    if INTERIOR.search(t):
        if re.search(r'\b(?:perovskite|pyrolite|first principles|single crystals?|ab initio|molecular dynamics|lattice preferred|metallic iron|atomistic|diffusion of iron)\b',t):return ()
        if TIMING.search(a) and PHASE.search(a) and not re.search(r'\b(?:martian|moonquakes?|lunar|venusian|marsquakes?|mars|extrasolar|seismic exploration)\b',a):
            return ('phaseTime','bodyWave')
        if ('subduct' in t or 'oceanic crust' in t) and VELOCITY_LAB.search(a) and re.search(r'\bseismic velocit\w*\b',a) and 'gpa' in a:
            return ('measuredVelocity','slab')
    if INTERFACE.search(t) and re.search(r'\b(?:shear heating|frictional heating|effective friction)\b',t):
        if 'heat flow' in a and 'friction' in a and INTERFACE.search(a):
            return ('heatFlow','interfaceFriction')
    return ()

def interior_method(t,signals):
    if INTERIOR.search(t):
        if {'phaseTime','bodyWave'}<=signals:return 'waveform'
        if {'measuredVelocity','slab'}<=signals and ('subduct' in t or 'oceanic crust' in t):return 'waveform'
    if {'heatFlow','interfaceFriction'}<=signals and INTERFACE.search(t):return 'cycle'
    return ''
