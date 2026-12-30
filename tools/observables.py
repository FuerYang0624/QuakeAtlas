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

# "Seismological" without the words earthquake or tomography is common
# in work on crustal structure. Require a physical target. A general
# science paper mentioning a seismological perspective is not sufficient.
SOLID_TARGET=pattern(r"""
crust\w*|uppermost mantle|mantle|subduct\w*|slabs?|lithospher\w*|asthenospher\w*|magma reservoirs?|
suture zones?|back arc|plate interfaces?|fault zones?|core mantle boundary|inner core|outer core|forearc
""")
SOLID_METHOD=pattern(r"""
seismological (?:data|constraints?|evidence|stud(?:y|ies)|perspective|observations?|detection|images?|imaging|structures?|inferences?|and (?:geodetic|magmatic))|
inferred from seismology|(?:broadband|broad band) seismological (?:records?|data|signals?)
""")
ICE_EVENT=pattern(r'glacial earthquakes?|icequakes?|(?:basal|glacial) micro ?earthquakes?')
ICE_OBSERVATION=pattern(r"""
(?:seismic|broadband|waveform|joint) (?:force )?inversions?|(?:regional )?surface waves?|seismic tremor|
(?:forcing|force|source) (?:mechanisms?|history|inversions?|time functions?)|precursory seismicity|(?:micro ?earthquakes?|icequakes?) and tremor
""")
def ice_waveform(t):
    return bool(ICE_EVENT.search(t) and ICE_OBSERVATION.search(t) or
                ICE.search(t) and re.search(r'\b(?:(?:tidal|thermal|shear) stress\w* .{0,40}(?:micro)?seismicity|'
                                            r'icequakes? .{0,54}(?:relocations?|seismographs?))\b',t))

def solid_waveform(t):
    if BAD.search(re.sub(r'\b(?:velocity|earth|tomography|seismic) model building\b',' ',t)):return False
    return bool((SOLID_TARGET.search(t) and SOLID_METHOD.search(t)) or
                ('broadband seismological data' in t and 'signals' in t) or
                ('full waveform inversion' in t and 'velocity model building' in t))

# Research questions, not place names. These patterns permit a topic
# classification only; neither the year nor a plate boundary identifies an
# individual shock. Keep stress/rupture metaphors and engineering out.
SOURCE_SETTING=pattern(r"""
rock\w*|gouge\w*|fault\w*|subduct\w*|seism\w*|labquakes?|frictional slip|slow slip|pseudotachy\w*|
plate (?:boundary|interface|kinematics)|viscoelastic (?:stress|relaxation|deformation)|tectonic\w*|tremors?|
intraplate|slip partitioning|thrust belt|shear zone|creep along|megathrust\w*|san andreas|volcanic (?:unrest|swarms?|crisis)|
stress (?:regimes?|fields?|changes?|evolution)|crust\w*|mantle|upper plate|lithospher\w*|stick slip|diking
""")
SOURCE_PHYSICS=pattern(r"""
surface rupture (?:length\w*|segmentation|directivity|propagation)|dynamic .{0,40}rupture radiation|
rupture (?:speed|propagation) .{0,45}(?:initial stress|fault friction|stress field|stick slip)|
(?:shear wave|s wave|p wave) coda|seismic (?:scatterers?|amplification|quiescence|wavefield distortion)|
(?:imaging|image|monitor\w*) .{0,38}(?:fault zones?|active faults?) .{0,35}(?:seismic\w*|waveforms?)|
(?:seismic|seismological) .{0,50}(?:fault zone|fault system|fault rupture|fault segmentation|(?:along|within) a fault)|
(?:fault segments?|active faults?|plate boundary fault|fault zone|subduction thrust|megathrusts?) .{0,56}(?:kinematics|bimaterial interface|triggering|seismicity|locked zone|permeability|stress changes?|pore fluid pressures?)|
(?:fault geometr\w*|slipping fault|active faults?|fault heterogeneity|fault segmentation|fault nucleation|fault reactivation) .{0,45}(?:seismicity|rupture\w*|fracture energy|focal mechanisms?|seismic waves?|geodetic\w*)|
(?:tremors?|fault creep|dynamic stress changes?|fault stress changes?|bimaterial interface) .{0,45}(?:faults?|megathrust\w*)|
(?:labquake|laboratory earthquake) (?:prediction|forecasting|nucleation)|(?:seismic|aseismic) (?:shaking|slip transients?|tremors?) .{0,62}(?:faults?|seismicity|megathrusts?)
""")
ELASTIC=pattern(r"""
focal mechanisms?|coulomb stress\w*|moment tensors?|seismic (?:sources?|events?|moment|stations?|waveforms?|networks?|data|waves?|tomograph\w*)|
earthquake\w*|aftershocks?|seismicity|teleseismic\w*|hypocent\w*|dislocation model\w*|earthquake sequences?|tremors?
""")
KINEMATIC=pattern(r"""
geodetic\w*|gnss|(?:[dpcs]|sbas )?insar|geodesy|(?:c|high rate )?gps|strainmeters?|seismogeodetic\w*|
interferometric synthetic aperture radar|radar interferometry
""")
KIN_RESULT=pattern(r"""
(?:coseismic|ground|crustal|interseismic|tectonic|secular|horizontal|surface|vertical|ground surface) (?:motion\w*|deformation|displacement\w*|velocities|velocity|strain|slip|offsets?|uplift|movement\w*)|
(?:fault|long term|interseismic) (?:slip\w*|creep|coupling|locking)|slip (?:distribution|rates?|deficit|partitioning|models?|vectors?)|strain (?:fields?|rates?|partitioning|accumulation)|velocity (?:fields?|vectors?)|
(?:estimate\w*|model\w*|measur\w*|invert\w*) .{0,45}(?:slip|displacements?|coupling|crustal motion)
""")
FAULT_RESULT=pattern(r"""
fault (?:zones?|ruptures?|slip|segments?|planes?|traces?|strength|friction|dips?|geometry|locking|networks?|mechanics)|strike slip|dip slip|plate (?:coupling|motion|interface|boundar\w*)|
slip (?:rates?|deficit|velocit\w*|weakening|distance|along)|stick slip|(?:slow|unstable|dynamic|frictional) slip|rupture (?:history|propagation|process|speed|velocity|directivity|models?|length\w*|area|nucleation)|
(?:pore fluid|pore|fluid) pressure\w*|(?:shear|differential|normal|effective|tectonic|initial|viscoelastic) stress\w*|stress (?:drops?|transfer|regime|changes?|perturbations?)|static friction|rate and state|seismic cycle
""")
WAVE_RESULT=pattern(r"""
waveform (?:seismic )?tomography|seismic tomography|shear wave\w*|surface waves?|coda waves?|phase velocities|travel ?times?|shear velocities|seismic (?:scattering|attenuation|amplification|anisotropy|velocity|velocities|array\w*|interferometry)|velocity structure|
waveform (?:correlation|modeling|inversion|analysis)|receiver functions?|rayleigh waves?|love waves?|s wave\w*|p wave\w*|phase picks?|shear velocities
""")
CROSS_FIELD=pattern(r"""
(?:martian|lunar|mars|marsquake\w*|mercury|venus|planetary|universe|solar wind|asteroseism\w*|space weather|bow shock|spacecraft|heliospher\w*|foreshock transient\w*|interplanetary|magnetospher\w*|supernova\w*|neutron stars?|
natural gas|oil production|oil fields?|gas pipelines?|groundwater depletion|underground mines?|mining areas?|organisms?|biological|pandemic|infections?|biomass|deaths?|casualties|evacuation|refugees|public health|economic loss\w*|concrete|building damage|building response)
""")
METHOD_DISTRACTION=pattern(r"""
oil fields?|gas fields?|hydrocarbon reservoirs?|oil reservoirs?|petroleum (?:industry|exploration)|hydrocarbon exploration|valhall|
seismic oceanography|seismic ocean tomography|ocean sound speed|ocean tomography|tracking groundwater levels?|water reservoirs?|confined aquifers?|
gas explosion\w*|indoor radon|water supply|nuclear tests?|agricultur\w*|farmland|biofilm\w*
""")
# Many solid Earth papers in EPSL and GRL have just a phase name,
# an imaging method, and the tectonic target in the title.
WAVE_TOOL=pattern(r"""
(?:teleseismic|seismic|passive seismic|body wave|sks|skks|pkp\w*|p wave|s wave|shear wave|surface wave|rayleigh wave|love wave|shear velocity|ambient noise) (?:phase |shear wave |reflection |array |depth |velocity |radial |azimuthal |receiver function )?(?:propagation|attenuation|evidence|imaging|images?|wavespeeds?|velocity|velocities|inversions?|tomography|tomographic|anisotrop\w*|scattering|refraction|splitting|constraints?|observation\w*|data|waveforms?|heterogeneit\w*|fields?|receiver functions?|anomal\w*|attenuation|discontinuit\w*|signatures?|travel ?times?|structure\w*)|
(?:seismic|seismological|geophysical) (?:p|s) (?:wave )?velocit\w*|
(?:shear wave|sks|teleseismic) .{0,25}(?:splitting|traveltime\w*|anisotrop\w*)|
(?:seismic evidence|seismic images?|seismic signatures?) (?:of|for|beneath)|seismic wave propagation|seismograms?|seismic interferometry|seismic converted phases?
""")
WAVE_TARGET=pattern(r"""
volcan\w*|plume\w*|craton\w*|(?:upper|lower|middle|mid|deep) mantle|deep earth|moho|earth s core|core mantle boundary|
transition zone|magma (?:chambers?|reservoirs?)|subduct\w*|rift\w*|slabs?|mohorovi\w*|orogen\w*|detachment faults?|subslab|
plate (?:boundar\w*|interface)|seismogenic\w*|earthquake\w*|seismicity|crust mantle|tectonic\w*|fault\w*|usarray|alparray
""")
GEODETIC_SOURCE=pattern(r"""
volcan\w*|dike intrusion\w*|dyke intrusion\w*|magma (?:intrusion\w*|chamber\w*|reservoir\w*|migration|accumulation|supply)|
tectonic\w*|caldera\w*|volcano tectonic|inflation deflation|rift\w*|plate (?:motions?|coupling|boundar\w*|kinematics)|fault\w*|postglacial rebound|glacial isostatic adjustment|glacial isostatic uplift|subduct\w*
""")
GEODETIC_EFFECT=pattern(r"""
surface change\w*|deformation\w*|inflation|deflation|uplift|displacement\w*|subsidence|strain\w*|kinematics|extension|contraction|shortening|(?:fault|aseismic|slow) slip|intru\w*|dislocation\w*|velocit\w*|horizontal motions?|vertical motions?
""")
def motion_method(t):
    if BAD.search(t) or CROSS_FIELD.search(t) or METHOD_DISTRACTION.search(t):return ''
    if re.search(r'\b(?:cubic iron|textured hcp|lattice preferred orientation|atomistic simulation\w*|crystal preferred orientation)\b',t):return ''
    if WAVE_TOOL.search(t) and (SOLID_TARGET.search(t) or WAVE_TARGET.search(t)):return 'waveform'
    if (GEO.search(t) and GEODETIC_SOURCE.search(t) and GEODETIC_EFFECT.search(t)
            and not OTHER_FIELD.search(t) and not DISTRACTION.search(t)):
        return 'geodesy'
    if re.search(r'\b(?:depth dependent geometry|3 d geometry|three dimensional geometry|deep structure) of .{0,40}fault zones?\b',t):
        return 'tectonics'
    return ''

def direct_source(t):
    if CROSS_FIELD.search(t) or BAD.search(t):return False
    return bool(SOURCE_PHYSICS.search(t))

# Some subject papers call the target a dike, a slab tear, or an unfaulted
# ridge. A process and a measurement must still agree in the same edition.
REGION=pattern(r"""
(?:subduct\w*|slab|slabs|tearing|mantle|lithospher\w*|crustal|oceanic|rift\w*|ridge|plate|seismic|volcan\w*|magmatic|magma) .{0,52}(?:tear\w*|slab\w*|ridge|diking|dyking|dikes?|dykes?|strike slip|rifting|seism\w*|crisis|intrusions?|unfaulting|low velocity layer)|
(?:slab|plate boundary|low velocity layer|seismic sequences?|earthquake sequences?|magmatic intrusions?|dike|dyke|diking|dyking|viscoelastic relaxation|scattering attenuation|seismic waves?|rift seismicity)|
(?:laboratory|high frequency|source) earthquake magnitude\w*
""")
IMAGING=pattern(r"""
(?:receiver functions?|distributed acoustic sensing|fiber optic\w*|fibre optic\w*|(?:body|p|s|surface) wave\w*|seismic (?:wavefields?|waveforms?|tomography|arrays?|stations?|attenuation|scattering)|scattering attenuation|attenuation tomography)
""")
RESULT=pattern(r"""
slab\w*|mantle|subduct\w*|lithospher\w*|(?:slab|plate) interface\w*|crustal structure|shear velocities|wave velocities|shear velocity|velocity discontinuities|thrusts?|rupture zone\w*
""")
MAGMATIC=pattern(r"""
(?:dyke|dike) (?:opening|propagation|model\w*|intrusion\w*|inflation|width|geometry|migration|injection)|geodetic moment|faulting|aseismic slip|surface deformation|seafloor displacement\w*|fault slip|magma migration
""")
QUAKE_CLUSTER=pattern(r"""
earthquake\w*|seismicity|seismogeodetic\w*|seismic swarms?|hypocent\w*|focal mechanism\w*|fault slip|aseismic slip|normal faulting
""")

def regional_signals(t,a):
    if not REGION.search(t) or CROSS_FIELD.search(t+' '+a) or BAD.search(t):return ()
    if METHOD_DISTRACTION.search(t+' '+a) or DISTRACTION.search(a):return ()
    if IMAGING.search(a) and RESULT.search(a) and WAVE_TARGET.search(t+' '+a):
        return ('regionalImaging','waveTarget')
    if QUAKE_CLUSTER.search(a) and MAGMATIC.search(a):
        if KINEMATIC.search(a):return ('intrusionMotion','earthquakeSequence')
        if re.search(r'\b(?:diking|dyking|dikes?|dykes?|magmatic intrusions?)\b',t) and re.search(
                r'\b(?:hypocent\w*|relocat\w*|seismicity|focal mechanism\w*|earthquake swarms?)\b',a):
            return ('intrusionSeismicity','earthquakeSequence')
    return ()

def regional_method(t,signals):
    if not REGION.search(t) or CROSS_FIELD.search(t) or BAD.search(t) or METHOD_DISTRACTION.search(t):return ''
    if {'regionalImaging','waveTarget'}<=signals:return 'waveform'
    if {'intrusionMotion','earthquakeSequence'}<=signals:return 'geodesy'
    if {'intrusionSeismicity','earthquakeSequence'}<=signals:return 'aftershock'
    return ''

def process_signals(t,a):
    if not SOURCE_SETTING.search(t) or BAD.search(t) or CROSS_FIELD.search(t+' '+a):return ()
    if METHOD_DISTRACTION.search(t) or (METHOD_DISTRACTION.search(a) and not re.search(r'\b(?:faults?|earthquakes?|rupture|tsunamis?)\b',t)):return ()
    if KINEMATIC.search(a) and KIN_RESULT.search(a) and not DISTRACTION.search(a):
        return ('positionData','deformationField')
    if ELASTIC.search(a):
        if WAVE_RESULT.search(a) and not re.search(r'\b(?:faults?|stress|slip|fracture\w*|rupture\w*)\b',t):
            return ('seismicData','waveAnalysis')
        if FAULT_RESULT.search(a):return ('seismicData','faultProcess')
        if WAVE_RESULT.search(a):return ('seismicData','waveAnalysis')
    return ()

def process_method(t,signals):
    if not SOURCE_SETTING.search(t) or BAD.search(t) or CROSS_FIELD.search(t):return ''
    if {'positionData','deformationField'}<=signals:return 'geodesy'
    if {'seismicData','waveAnalysis'}<=signals:return 'waveform'
    if {'seismicData','faultProcess'}<=signals:
        if re.search(r'\b(?:rupture\w*|fracture energy|labquake\w*|stick slip|rock failure)\b',t):return 'rupture'
        if re.search(r'\b(?:viscoelastic|stress\w*|friction\w*|strain|fault creep|relaxation)\b',t):return 'cycle'
        return 'tectonics'
    return ''

def measure(t):
    # SAR alone is ambiguous (e.g. search and rescue). Require a measured
    # quantity and a remote-sensing method before treating it as geodesy.
    if (re.search(r'\b(?:three dimensional|3 ?d|crustal|surface|co ?seismic|ground) (?:deformation|displacements?)\b',t)
            and re.search(r'\b(?:multiple sar data|sar (?:interferometry|offsets?|imagery)|alos [24] (?:data|sar)|split bandwidth interferometry)\b',t)
            and not OTHER_FIELD.search(t) and not BAD.search(t)):
        return 'geodesy'
    if method:=motion_method(t):return method
    if direct_source(t):
        if re.search(r'\b(?:rupture|fracture energy|labquake\w*)\b',t):return 'rupture'
        if re.search(r'\b(?:stress|creep|locking|coupling)\b',t):return 'cycle'
        return 'waveform'
    if solid_waveform(t) or ice_waveform(t):return 'waveform'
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
    return regional_signals(t,a) or process_signals(t,a)

def interior_method(t,signals):
    if INTERIOR.search(t):
        if {'phaseTime','bodyWave'}<=signals:return 'waveform'
        if {'measuredVelocity','slab'}<=signals and ('subduct' in t or 'oceanic crust' in t):return 'waveform'
    if {'heatFlow','interfaceFriction'}<=signals and INTERFACE.search(t):return 'cycle'
    return regional_method(t,signals) or process_method(t,signals)
