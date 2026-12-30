"""Exact source and topic requirements for manuscripts without a named earthquake.

Never use a manuscript, an archive DOI prefix or an agency name to infer an
origin time. The event classifier and withdrawal checks still run separately.
"""
from __future__ import annotations
import re
from metadata import doi
from scope_filter import pattern

PLATFORMS={
 'EarthArXiv':(r'10\.31223/(?:osf\.io/)?[a-z0-9]{4,12}',{'EarthArXiv','Crossref'}),
 'ESS Open Archive':(r'10\.(?:1002/essoar\.\d+\.\d+|22541/essoar\.\d+\.\d+(?:/v\d+)?)',{'Crossref'}),
 'EGUsphere':(r'10\.5194/egusphere-20\d{2}-\d+',{'Crossref','Copernicus','EGUsphere'}),
 'Copernicus Discussions':(r'10\.5194/(?:(?:nhess|se|tc|essd|gmd|esurf|gi|npg|hess|os|esd)-20\d{2}-\d+|(?:nhessd|sed|tcd|essdd|gmdd|esurfd|gid|npgd|hessd|osd|esdd)-\d+-\d+-20\d{2})',{'Crossref','Copernicus'}),
 'Research Square':(r'10\.21203/rs\.[23]\.rs-\d+(?:/v\d+)?',{'Crossref'}),
 'arXiv':(r'10\.48550/arxiv\.\d{4}\.\d{4,5}',{'arXiv','DataCite'})
}
USGS='USGS Publications Warehouse'
SERIES={'Open-File Report','Scientific Investigations Report','Scientific Investigations Map','Data Series',
        'Data Report','Professional Paper','Techniques and Methods','Bulletin','Circular'}
AGENCIES={
 'GNS Science':'10.21420/',
 'Fisheries and Oceans Canada':'10.60825/',
 'GFZ Data Services':'10.48440/',
 'DFG-Senatskommission für Ozeanographie':'10.2312/cr_',
}
REJECT=pattern(r"""
earthquake lake|seismic activity on other planets|europan?|enceladus|magnetar\w*|gravitational (?:waves?|few body)|milky way|radio (?:pulses?|bursts?)|precursor flares?|stellar|data tsunami|tsunami of (?:information|data)|earthquake like (?:dynamics|statistics) in|seismicity (?:of|from) (?:\w+ ){0,2}glacial|glacial beds?|firn|seismic (?:ice|glaciology)|trains?|radon|total electron content|manholes?|mussels?|mitigat\w* (?:the )?liquefaction|bore induced forces?|flood dynamics|damages? during|reconstruction process|exposure to (?:co ?seismic|debris)|exhibition|human cent(?:red|ered)|catastrophe model\w*|risk (?:management|analysis)|(?:earthquake|seismic) risks?|hazard and risk assessment|portfolio location|pro poor|ecolog\w*|mortality|insurance losses?|medical|patients?|epidemic disease|public opinion|earthquake (?:response|relief) (?:policy|strategies|products)|homeless\w*|economic losses|perceptions?|communication products|business disruption|
earthquake lights?|seismic safety|risk mitigation|earthquake insurance|scenario loss|social media|human mobility|human induced disasters?|human impacts?|health\w*|immun\w*|tumou?rs?|cancer|cardiac\w*|
(?:educational|humanitarian|mental|social|economic|societal|psychological|resilience|livelihood|population|transportation|tourism|residential|agricultural|policy|disaster risk|economic loss|ecosystem|panic|warning response|behavioral|community|communities|victims?|victimization|pandemic|evacuation|awareness|damage assessment|casualties|injuries|mortalit\w*|aid distribution|reconstruction planning|disaster management|disaster relief|recovery planning|people|inequalit\w*)|
vulnerability|fragility|strategic (?:plan|vision)|priorities|planning|memorandum|science plan|program and abstracts|workshop|meeting|proceedings|field trip guide|(?:plan|strategy) (?:to|for)|bibliography|roadmap|survey of perceptions?|cost benefit|news|building codes?|
(?:seismic|earthquake|tsunami) (?:damage|performance|protection|resilience|resistant|isolation|retrofit|design|engineering)|concrete|buildings?|bridges?|foundations?|retaining walls?|highways?|tunnels?|pavements?|housing|residential|embankments?|dams? (?:response|safety|performance)|steel (?:frames?|structures?)|damage to|
avalanche fatalities|ecosystems?|forests?|vegetation|biodiversity|fisheries|mercury|earthlike|astronom\w*|stars?|exoplanets?|supernova\w*|venus\w*|asteroids?|lunar|sun|planet\w*|mars|martian|moon|cosmic\w*|dark matter|solar|interplanetary|space weather|space plasma|bow shock|magnetosph\w*|ionosph\w*|vibrations? of machinery|robot\w*|machinery|stock (?:market|prices?)|data breaches?|quantum|acoustic emission in composites|co ?2|hydrocarbons?|petroleum|prospecting|oil and gas|oilfields?|geothermal reservoirs?|mines?|landslide susceptibility|groundwater level\w*|sediment transport in rivers|
(?:exploration|reflection) seismic processing|seismic exploration|seismic facies|seismic data (?:for|from) (?:oil|gas|petroleum|reservoir)|reservoir characteri[zs]ation|
correction to|comments? on|response to|reviewer\w*|retracted|withdrawn|withdrawal|poster presentation
""")
TARGET=pattern(r"""
earthquakes?|earth quake\w*|seismicit\w*|tsunamis?|(?:mega|paleo|meteo)tsunamis?|main ?shocks?|fore ?shocks?|after ?shocks?|megathrust\w*|(?:co|inter|post|pre|a)seismic\w*|
seismogenic\w*|seismology|seismological|seismometers?|seismograms?|seismogeode\w*|teleseismic\w*|slow slip|slip deficits?|rupture (?:model\w*|fronts?|speeds?|process\w*|dynamics|propagation|velocit\w*)|
finite fault\w*|faults? (?:geometr\w*|planes?|systems?|motions?|strength|slip|creep|mechanics?|rupture\w*|friction|locking|zones?|displacement\w*|stress|traces?|gouge|structures?|segmentation|activation|reactivation|stability|kinematics)|(?:active|seismogenic|strike slip|normal|transform|thrust|quaternary|san andreas|hayward) faults?|
(?:seismic|shear wave|surface wave|rayleigh wave|s wave|p wave) (?:source\w*|arrays?|stations?|records?|catalog\w*|sensing|waves?|waveforms?|fields?|monitoring|observations?|networks?|noise\w*|interferometry|tomography|dispersion|anisotropy|wavefield\w*|velocit\w*|imaging|inversion\w*|radiation|moment\w*|intensit\w*|hazard\w*|attenuation|phases?|signals?|activity|data sets?)|
ground motions?|ground shaking|ground displacements?|crustal (?:structure|velocity|deformation|motion|strain\w*|thickness)|moment tensors?|hypocent\w*|focal mechanisms?|tremors?|(?:geodetic|gnss|gps|insar) (?:inversion|deformation|velocity|strain|observations?|measurements?|displacements?)|(?:subduction|plate) (?:zones?|interfaces?|boundar\w*)|waveform inversion|(?:rayleigh|love) waves?|receiver functions?|ocean bottom seism\w*
""",r'地震波|震源|同震|余震|海啸|发震|形变反演|地震活动|地震目录')
BRIEF=pattern(r'decadal science|selected images|accounts of damage|user producer assessment|executive summary|photographic tour|recovery efforts|disruption to global|reduce losses from|select and scale|riverine floods|earthquake outlook|questions and answers|lessons learned|how to|commemoration|bicentennial|natural resources|ecolog\w*|advisory|preparedness|safeguard\w*|historical photographs?|bibliograph\w*|collection of abstracts|how do|overview of the program|a guide to|education|schools?|impact on|decision making|geothermal development|construction materials?|executive order|engineering demand|nuclear power')
def platform(p):
    key=p.get('id','')
    if not doi(key) or not p.get('authors') or not (p.get('abstractAvailable') or len(p.get('_abstract',''))>=110):return ''
    name=p.get('journal','')
    src=set(p.get('sources',()))
    if p.get('kind')=='preprint':
        spec=PLATFORMS.get(name)
        if spec and src.intersection(spec[1]) and re.fullmatch(spec[0],key):return 'manuscript'
    if p.get('kind')=='report':
        if (USGS in src and name in SERIES and key.startswith('10.3133/')
                and re.fullmatch(r'https://pubs\.usgs\.gov/publication/[A-Za-z0-9_-]{2,65}',p.get('mirror',''))):return 'agency'
        if 'DataCite' in src and name in AGENCIES and key.startswith(AGENCIES[name]):return 'agency'
    return ''

def relevant(p,t):
    if REJECT.search(t) or (p.get('kind')=='report' and BRIEF.search(t)):return False
    if not TARGET.search(t):return False
    if p.get('kind')=='preprint' and re.search(r'\b(?:predicting earthquakes?|earthquake prediction)\b',t):
        if not re.search(r'\b(?:catalog\w*|retrospective|prospective|benchmark\w*|skill|validation|replication|testing|etas|statistic\w*)\b',t):return False
    return True
