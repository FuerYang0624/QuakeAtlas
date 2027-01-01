"""Earthquake literature that does not yet identify a specific catalogue event.

The subject index accepts monitored serials, verified preprint and agency records, and qualified data deposits.
Its records never witness an event. They can graduate to a confirmed event link
when a subsequent deposit supplies the missing evidence.
"""
from __future__ import annotations
from library import (DATA,CONFIG,PNAS,public,read,save,jsonlines,terms,topics,
                     merge,Families,doi,serial_title,asdate,BJ,apply_title,reading_matches,apply_reading)
from notes import audit_public_note
import scope_filter as scope
import observables
import re

FILE=DATA/'subjects.jsonl'
GRL='Geophysical Research Letters'
EPSL='Earth and Planetary Science Letters'
VENUES={
    'grl': (GRL,('0094-8276','1944-8007')),
    'epsl': (EPSL,('0012-821X','1385-013X')),
    'pnas': (PNAS,('0027-8424','1091-6490')),
}
def venue(p):
    name=p.get('journal','')
    if p.get('kind')!='article' or not doi(p.get('id','')):return ''
    name=serial_title(name) or name
    return next((code for code,(title,_) in VENUES.items() if name.casefold()==title.casefold()),'')

def monitored_rows():
    """Resolve the focused live list against the full archive, including both ISSNs."""
    catalog={}
    for row in (CONFIG/'journals.tsv').read_text(encoding='utf-8').splitlines():
        if not row or row.startswith('#'):continue
        title,codes=row.split('\t')
        key=codes.split()[0]
        if key in catalog:raise ValueError('Duplicate ISSN: '+key)
        catalog[key]=row
    active=set()
    for row in (CONFIG/'monitor.tsv').read_text(encoding='utf-8').splitlines():
        if not row or row.startswith('#'):continue
        key,title=row.split('\t')
        if key in active or key not in catalog or catalog[key].split('\t')[0]!=title:
            raise ValueError('Unknown, inconsistent or repeated journal in monitor.tsv: '+row)
        active.add(key)
    # Canonical order keeps the same batch checkpoints when headings change.
    return tuple(row for key,row in catalog.items() if key in active)

# All archived journals remain eligible for topic and event searches.
# A label is eligible for subject search, never evidence for a specific event.
def _serials():
    def norm_title(s):
        return re.sub(r'[\W_]+',' ',s.casefold().replace('&',' and ')).strip()
    index={}
    for row in (CONFIG/'journals.tsv').read_text(encoding='utf-8').splitlines():
        if not row or row.startswith('#'):continue
        title,issns=row.split('\t')
        index[norm_title(title)]=issns.split()[0]
    for name,extra in {
        'Geological Society of America Bulletin':['GSA Bulletin'],
        'North China Earthquake Sciences':['华北地震科学'],
        '地球科学':['Earth Science-Journal of China University of Geosciences'],
        '科学通报':['Chinese Science Bulletin','Chinese Science Bulletin (Chinese Version)'],
        'Science China Earth Sciences':['Science in China Series D: Earth Sciences'],
        'Journal of Japan Association for Earthquake Engineering':['Journal of JAEE'],
        'Earthquakes in Northern Eurasia':['Zemletriaseniia Severnoi Evrazii [Earthquakes in Northern Eurasia]'],
        'Russian Journal of Seismology':['Российский сейсмологический журнал [Russian Journal of Seismology]'],
        'Eos':['Eos, Transactions American Geophysical Union'],
        'Marine Geophysical Research':['Marine Geophysical Researches'],
        '地球物理学报':['Chinese Journal of Geophysics','地球物理学报 · Chinese Journal of Geophysics','Chinese Journal of Geophysics Chinese Edition'],
        '中国科学：地球科学':['SCIENTIA SINICA Terrae'],
        '地震学报':['Acta Seismologica Sinica','地震学报 · Acta Seismologica Sinica'],
        '地震地质':['Seismology and Geology'],
        '地震研究':['Journal of Seismological Research'],
        '地质力学学报':['Journal of Geomechanics'],
        '武汉大学学报（信息科学版）':['Geomatics and Information Science of Wuhan University'],
        'Earth, Planets and Space':['Earth Planets Space'],
        'Geochemistry, Geophysics, Geosystems':['Geochemistry Geophysics Geosystems'],
    }.items():
        if norm_title(name) in index:
            for name2 in extra:index[norm_title(name2)]=index[norm_title(name)]
    return index,norm_title

TRACKED,serial_key=_serials()
def tracked(p):
    if p.get('kind')=='data':
        from deposits import topic
        return 'repository' if topic(p) else ''
    if p.get('kind') in ('preprint','report'):
        from manuscripts import platform
        return platform(p)
    if p.get('kind')!='article':return ''
    key=p.get('id','')
    name=p.get('journal') or ''
    label=name.partition(' · ')[0]
    from china import DD_SHARED,archived_identity
    if key in DD_SHARED:return ''
    if not doi(key):
        # Stable publisher IDs are valid only on their own journal's exact
        # article page. Do not treat arbitrary URLs as scholarly identifiers.
        if archived_identity(p):return TRACKED.get(serial_key(name),'')
        if '期刊官网' in p.get('sources',()):
            if name=='地震研究' and re.fullmatch(r'dzyj-[1-9]\d{0,8}',key):
                from dzyj import LINK
                if p.get('url')==LINK+key[5:]:return TRACKED[serial_key(name)]
            if name=='测绘学报' and re.fullmatch(r'chxb-[\da-z-]{6,24}',key):
                if p.get('url')=='https://html.rhhz.net/CHXB/html/'+key[5:]+'.htm':return TRACKED[serial_key(name)]
        # An OpenAlex-only regional article must have an exact stable public ID
        # and the source selected in metadata.openalex. Prefer a DOI on dedup.
        from metadata import OA_REGIONAL,ssa_identity
        if ssa_identity(p):return TRACKED.get(serial_key(name),'')
        if not (serial_key(label) in {serial_key(v) for v in OA_REGIONAL.values()} and 'OpenAlex' in p.get('sources',())
                and re.fullmatch('oa-w[0-9]{5,14}',key)
                and p.get('url')=='https://openalex.org/'+key[3:].upper()):return ''
    if ' · ' in name and re.search('[\u3400-\u9fff]',label):name=label
    code=venue(p) or TRACKED.get(serial_key(serial_title(name) or name),'')
    # Permit a single reviewed edition outside our regular journal list.
    # Other papers in the same journal must not inherit this exception.
    if not code and key in REVIEWED:
        raw=p.get('_abstract')
        check=dict(p,abstractAvailable=True) if raw else p
        if reviewed_subject(check):return 'reviewed'
    return code

# Broader source families include news, engineering and lab biology. Require
# geophysical evidence and never assume "rupture" means a tectonic fault.
BROAD={'pnas','0028-0836','0036-8075','2041-1723','2375-2548','2752-6542',
       '2045-2322','2095-9273','2052-4463','2352-3409','0023-074X','2666-6758','2169-897X','1865-0473'}
EXTRA_NOISE=scope.pattern(r"""
(?:human centered design|sensing human activity|detection of whale\w*|modern civil engineering|earthquake (?:loss estimation|costs)|acoustic propagation from a large bolide)|
(?:plate motion (?:history|since)|geomagnetic field at|plate motion change at the time of|plate motion in early paleogene)|
(?:geological storage site for co2|velocity measured in buildings?|turbidity currents? overspilling|groundwater change within|seismic response analysis of tunnel)|
revegetation after|seismic interferometry in (?:beam like )?buildings?|
design and implementation of earthquake early warning dissemination|annualized earthquake loss\w*|
earthquake vulnerability disaster|tsunami vulnerability and damage models?|seismic hazard estimation on the risk assessment|
earthquake damage and repair|earthquake design for .{0,30}oil platforms?|ground motions? generated by human crowds?|
(?:earthquake|seismic) (?:hazard|risk) assessments? (?:for|of) nuclear (?:power|facility)|nuclear facility site specific seismic hazard|
news (?:and views|feature)|highlights? from|in memoriam|book review|memorial|introduc(?:tion|ing) (?:to )?(?:the |a )?(?:special|focused)|
foreword|obituar\w*|retraction|retrospective on|bibliometrics?|scientometrics?|letter to the editor|data (?:paper )?correction|
hazards? (?:communication|perception)|(?:collapses?|damage) (?:of|to) (?:the )?(?:buildings?|bridges?|masonry|monuments?|infrastructure)|
building damage|recovery of (?:the )?(?:city|tourism)|children|healthcare|mental health|disease\w*|cancer\w*|survivor\w*|coronavirus|covid|epidemic outbreak|
public perception|psycho\w*|perceived|death toll|anthropolog\w*|medical|epidemiology|fukushima daiichi|water quality|forest recovery|land use change|housing|
inorganic carbon|magnetic reconnection|bow shock|solar corona|seismology of (?:the )?sun|foreshock cavity|suprathermal|lunar seismic|
slope stability of (?:a |the )?(?:designed |reinforced )?(?:embankments?|earth dams?)|soil structure interaction|reinforced concrete|masonry|reinforced buildings?
""",r'专辑序言|编者按|编后记|防震思考|地震预警服务管理|征稿|会议纪要|纪念专辑|楼房震害|伤亡|伤员|医疗|灾后重建|灾后恢复|舆情')
CHINESE_TOPIC=re.compile(r'地震波|发震构造|地震破裂|震源|余震|主震|前震|强震动|地震动|海啸|慢滑|反投影|同震|震后形变|地震序列|地震定位|地震活动|地震震级|震级测定|矩张量|地震目录|断层滑动|断层闭锁|地震预警|破裂过程|震间形变|地震矩|地震断层|震源机制|地震应力|地震形变|古地震|诱发地震|地壳形变|地震成核|断层蠕滑|スロースリップ|すべり分布|地震動|津波伝播|地震発生前')

# Article titles, not free-floating words in the references. In particular,
# “seismic” alone is common in mantle tomography and resource exploration.
PHYSICAL=scope.pattern(r"""
(?:micro|mega|paleo)?earth ?quakes?|tsunami\w*|(?:after|fore|main) ?shocks?|
(?:pre|co|post|inter|a) ?seismic\w*|seismicity|(?:micro|paleo|induced )seismicity|
seismogenic\w*|seismotectonic\w*|paleoseism\w*|afterslip|mega ?thrust\w*|
(?:plate|interplate|fault|slab|subduction|interface) (?:locking|coupling)|
(?:shear|seismic|aseismic|fault|dynamic|frictional|slow|fast|creep|transient|supershear|subevent) (?:slip|rupture\w*)|
(?:seismic|tectonic|non volcanic|nonvolcanic|triggered|deep|episodic|low frequency|subduction) tremor\w*|
rupture (?:fronts?|arrest|dynamics|propagation|process\w*|speed\w*|velocit\w*|directivity|history|nucleation|models?)|
fault (?:creep\w*|sliding|asperit\w*|friction\w*|slips?|healing|strength|mechanics|weakening|reactivation|nucleation|motions?|stresses?)|
slip (?:deficits?|rates?|distribution\w*|transients?|events?|bursts?|inversion\w*)|episodic tremor|
(?:seismic|teleseismic) (?:sources?|triggering|cycles?|moments?|hazards?|moment tensors?|gaps?|swarms?|slip|intensit\w*|catalog\w*)|
ground (?:motions?|shaking)|stress (?:drop\w*|transfer)|seismic (?:rupture\w*|radiation|attenuation)|
focal mechanisms?|hypocent\w*|epicent\w*|moment tensors?|source time functions?|finite faults?|stick slip\w*|
seismograms?|teleseismic\w*|seismic waveforms?|source spectra|back ?projection|supershear|triggered tremor|
rock (?:friction|rupture)|frictional motion of dissimilar materials|velocity weakening and strengthening friction|nucleate slip at frictional interfaces?|rupture fronts? .{0,36}frictional slip|
runaway ruptures? .{0,32}reservoir operations?|seismic sliding|fault rheology|fault .{0,36}friction|tectonic motions?|
(?:earthquake|seismic) early warning|coulomb (?:stress\w*|failure)|fault zone (?:damage|waves?|healing)
""")
CONTEXT=scope.pattern(r"""
faults?|faulting|ruptur\w*|plate boundar\w*|slab interfaces?|seism\w*|epicentr\w*|seismomet\w*|
tectonic\w*|transforms?|plate interface\w*|trench\w*|crustal deformation|ground deformation|
(?:strike|dip) slip|slip|volcanic tremors?|friction\w*|asperit\w*|strain (?:accumulation|rate\w*)|
geodesy|geodetic\w*|subduction\w*|plate motion\w*|tremor\w*|subduct\w*|stress (?:accumulation|loading)|
elastodynamic\w*|foreshock\w*|aftershock\w*|waveform\w*|seismolog\w*|seismometer\w*|fluid injection|liquefaction|
geodynam\w*|san andreas|casca[dn]ia|hayward|tohoku|gorkha|sagaing|nankai|insar|gnss|gps|strong motion
""")
OUTSIDE=scope.pattern(r"""
seismic observations? of .{0,30}thunderstorms?|storm induced seismic noise|(?:insar|ground displacements?|deformation) .{0,54}peatlands?|
astroseism\w*|asteroseism\w*|extrasolar|venus|venusian|mars|martian|marsquakes?|moonquakes?|lunar|helioseism\w*|
(?:ion|electron|terrestrial|bow shock|midtail|upstream|magnetosonic) foreshock|foreshock (?:bubbles?|transients?|turbulence|structures?|waves?)|
ulf waves?|magnetosheath\w*|magnetopause|interplanetary|solar flare\w*|solar wind|coronal mass ejection\w*|magnetotail|magnetospher\w*|plasma sheet|chromosphere|
subglacial|glacial stick slip|icequakes?|glacial earthquakes?|glacier\w*|antarctic ice|ice streams?|ice shelf|sea ice|cosmological|
extinction tsunami|tsunami of (?:data|infection\w*|cases)|oil spill\w*|radionuclide\w*|contamination|radioactiv\w*|
fish\w*|biodivers\w*|ecosystem\w*|flood exposure|community clusters|inundation exposure|tsunami mitigation parks?|
yield estimate\w*|nuclear testing|nuclear explosions? (?:yield|detection)|nuclear explosion\w*|infrasound from explosions|laboratory animals?|soft tissue\w*|
non tectonic meteors?|meteorites?|meteors?|granular foams?|soap bubbles?|space weather|solar energetic particles?|
seismic (?:recordings? of landslides caused by typhoon|signature of debris flows?)|teleseismic\w* microseisms? generated by typhoons?|
single cells?|metal\w*|nanoindentation|lubricant\w*|superlubric\w*|joints? replacement|articular|droplets?|joint cartilage|alloys?|polymer\w*|
^profile of (?!.*(?:faults?|earthquakes?|crust|ground motion|seismic|velocity|strain))|martian mantle|planetary interiors?|
reply to|authors? reply|comment on|commentary on|in this issue|core concept|news feature|erratum|corrigendum|
editorial|correction for|correction to|obituary|withdrawn|expression of concern|retraction
""")
GEODETIC=scope.pattern(r'geodesy|geodetic\w*|[dcsp]?insar|[cs]?gps|gnss|strain (?:rates?|accumulation)|crustal (?:deformation|velocities)|surface (?:displacements?|deformation)|geodetically|seismogeode(?:sy|tic\w*)|radar interferometry')
FAULT=scope.pattern(r'fault\w*|tectonic\w*|(?:strike|dip) slip|subduct\w*|plate boundar\w*|plate motion\w*|plate margins?|microplate\w*|interplate|crustal (?:deformation|shortening|extension)|active deformation|block motion\w*')
# A second evidence path uses a compact list of measurements, never an
# unpublished abstract or machine translation.
PRACTICE=scope.pattern(r"""
structural health monitoring|disaster (?:risk reduction|management|response|prevention|communication|preparedness)|
(?:population|building|human|societal|residential|housing|urban|social) (?:dynamics|exposure|vulnerab\w*|risks?|loss\w*|impact\w*|resilien\w*|damage)|
community (?:preparedness|resilien\w*|recovery|response|planning)|water networks?|urbanization|probable maximum loss|
(?:building|bridge|tunnel|road|demolition|highway|railway|transport|transportation|livelihood|infrastructure) (?:service|loss\w*|damag\w*|performance|retrofit\w*|resilien\w*|failure|maintenance)|
breakwaters?|seawalls?|caissons?|seawall\w*|quay walls?|revetments?|dikes?|levees?|wave (?:pressures?|forces?)|
(?:industrial|railway|residential|reinforced|critical|isolated|high rise|multistorey) (?:sites?|facilities|infrastructure|structure\w*|houses?|roads?|buildings?|bridges?)|
(?:urban|major) roads?|(?:water|electric|power|gas|drainage|communication|railway|transportation) (?:supply|distribution|systems?|networks?|grids?)|
(?:earthquake|tsunami|seismic) (?:load\w*|protection|evacuation|insurance|risk assessment of (?:the )?(?:city|road|buildings?)|loss\w*)|
(?:bridge|building) (?:fragilit\w*|inventory|stocks?|response|typolog\w*|codes?|settlement|capacity|retrofit\w*)|
seismic design|performance based (?:engineering|design)|(?:loss|damage|resilien\w*|vulnerab\w*) (?:of|assessment|analysis|estimat\w*|curves?|in|to|forecast\w*)|
infrastructure failure|resilience of|life cycle costs?|infrastructure recovery|relief (?:supplies|operations?)|risk to the population|future population|population based|
flood exposure|risk reduction strateg\w*|nuclear power plants?|dams? (?:damage|safety|response)|railroad\w*|reinforcement of|disaster reconstruction|
(?:tsunami|earthquake) (?:shelters?|refuge\w*|casualt\w*|awareness|education|perception|preparedness|curriculum|literacy|memorial)|
towers?|houses?|apartment\w*|(?:rc|steel|concrete|nonstructural|wooden|masonry) (?:frames?|columns?|bridges?|houses?|structures?)|
emergency (?:response|evacuation|management|logistics|planning|assessment|decision\w*)|workshop report|postevent reconstruction|public attitudes?|
air pollution|plant growth|habitats?|vegetation growth|protection of critical|built assets|concentrations? of iron|natural heritage|
building exposure|road networks?|flood (?:risk|loss)|sports|tourism|healthcare|mortality|population displacement|waste management
""",r'震后应急|震害统计|破坏率|灾害损失|震后安置|受灾人口|医疗|就诊|脆弱性|避难|人口疏散|灾情评估|应急管理|学校安全|抗震设计|易损性|防潮堤|防波堤|避難|被災者')
PHYSICS=scope.pattern(r"""
(?:magmatic )?(?:dike|dyke) (?:intrusions?|opening|propagation|emplacement) .{0,72}(?:earthquakes?|seismicity|seismic swarms?|faulting|deformation|geodetic\w*)|
(?:triggered seismicity|earthquake swarms?|seismicity|surface deformation|insar|geodetic\w*) .{0,68}(?:dike|dyke) (?:intrusions?|opening|propagation|emplacement)|
(?:high frequency|spectral) earthquake magnitude\w*|
(?:seismic|earthquake|tsunami) (?:source\w*|waveform\w*|moment tensors?|propagation|inversion|initiation|rupture\w*|nucleation|spectra)|finite faults?|
waveform inversion|teleseismic|coseismic deformation|surface ruptures?|site amplification|ground motion prediction (?:equation\w*|model\w*)|
(?:field|coastal) surveys? of (?:the )?(?:\d+ )?tsunami|(?:estimat\w*|inversion|recover\w*|determin\w*) of ground motions?|aftershock relocation|
slip distribution\w*|seismic interferometry|fault geometry|source inversion|rupture (?:directivity|dynamics|propagation|model\w*|process\w*)|
shakemap|geodetic (?:inversion|slip|measurements?)|tsunami (?:run ?up|amplitude|height|inundation|generation|arrival time|travel time|deposit\w*|warning system\w*)|
stress drop\w*|ground displacement\w*|back ?projection|earthquake clustering|geodetic observation\w*|tsunamigenic source\w*
""",r'海啸源|波形反演|海底压力|同震位移|地震破裂|震源反演|反投影|波源域|津波波形')
NEWS_KEY=re.compile(r'^10\.1038/(?:d4\d{4}-|\d{5,7}[a-z]$)|^10\.1126/science\.(?:news|\d+\.\d+\.\d+-[a-z]$)')
OPINION=scope.pattern(r"""
news and views|this week in science|meeting report|(?:foreword|preface|introduction) to the special|
comment(?:ary|s)? on|authors? response to|reply (?:by|from|to)|conference report|book review|new books?|
remembering|research spotlight|conference proceedings|prize|acceptance speech|medal|award\w*|journal issue|
workshop on|call for papers|editorial|obituary|tribute to|memorial lecture|bylaws|seismological society of america annual|
(?:announcement|highlights|overview) of (?:the )?(?:annual|workshop|conference)|errata|publisher correction|peer review
""",r'序言|序文|卷首语|讣告|编者|勘误|专题简介|特集号に')
# A time series or test record may be input to a study of structural damage.
# Only use the broadened shock/sequence vocabulary for Earth-system targets.
STRUCTURAL_SEQUENCE=scope.pattern(r"""(?:steel|ordinary rc) moment frames?|(?:fragility (?:of|curves|analysis of)|collapse capacity|damage spectra|damage potential|cumulative damage|structural straightening|inelastic sdof|inelastic displacement|constant damage|distortion and damage|collapse resistance|seismic collapse|seismic performance (?:investigation|assessment|evaluation)|cantilevered retaining walls?|seismic response of subway stations?|seismic responses? of a diaphragm|tension braces?|performance based plastic design|smrf structures?|reliability of damage|soil foundation embankment|near fault structures?|post mainshock damaged|aftershock risk|velocity pulse .{0,80}subway stations?|through earth dams|deformation of foundation pit|batter pile groups?|casing damage|cement sheath|dynamic response of offshore|railway bridges?|induced damage .{0,20}(?:buildings?|bridges?))|preface$|seismic performance of|residual displacement demand|cyclic shear behaviors of soft clay|response characteristics of soil slope|estimating damage of buildings""")
# Applied geophysics, civil engineering and atmospheric journals supply
# useful ground-motion, GNSS and tsunami papers alongside unrelated targets.
# Filter by the quantity under study, not the name of the journal.
EXPLORATION_VENUES=frozenset((
    'Geophysics','Applied Geophysics','Journal of Applied Geophysics','BUTSURI-TANSA(Geophysical Exploration)',
    'Arabian Journal of Geosciences','Journal of African Earth Sciences','Geosciences Journal',
    'Environmental Earth Sciences','Journal of the Geological Society of India','Geological Journal',
    'Geofísica Internacional','Geoscience Data Journal','Advances in Geosciences','Advances in Geosciences (Hans)',
    'Advances in Geosciences (Copernicus)','Journal of Applied Remote Sensing',
    'Journal of the Geological Society of Korea','Exploration Geophysics','Near Surface Geophysics','The Leading Edge',
    'Geophysics and Geophysical Exploration','Marine and Petroleum Geology','Hydrogeology Journal',
    'Geological Society, London, Special Publications','IEEE Geoscience and Remote Sensing Letters',
    'IEEE Journal of Selected Topics in Applied Earth Observations and Remote Sensing',
))
INDUSTRIAL_TARGET=scope.pattern(r"""
    hydrocarbon\w*|petroleum (?:systems?|prospect\w*|exploration|reservoirs?)|
    (?:gas|oil|shale|coalbed|tight sand|carbonate) (?:and (?:gas|oil) )?(?:exploration|accumulations?|plays?|prospect\w*|reservoirs?|fields?|sweet spots?)|
    oilfields?|reservoir (?:characterization|quality|porosity|facies|properties|heterogeneity|lithology)|
    (?:water|gas|hydrocarbon|fluid) saturation|gas hydrates?|mineral exploration|ore (?:deposits?|prospect\w*)|
    well (?:logging|logs? interpretation)|coal (?:mines?|mining|seams?)|salt domes?|
    urban (?:surface |land |ground )?subsidence|(?:groundwater|aquifer) (?:extraction|overexploitation|withdrawal|recharge)|
    groundwater induced subsidence|landfill\w*|road settlements?|embankment settlements?
""")
SOURCE_PROCESS=scope.pattern(r"""
    (?:earth|microearth|lab)quakes?|tsunamis?|seismicity|seismogenic\w*|fault (?:slip|reactivation|rupture|locking|stress|friction|nucleation)|
    (?:(?:micro )?seismic|earthquake) (?:wave\w*|attenuation|source\w*|anisotropy)|ground motions?|tectonic stress|
    (?:induced|triggered) (?:seismic|microseismic)|(?:co|post|inter)seismic|(?:moment tensor|source mechanism|seismic moment)s?|
    focal mechanisms?|rupture processes|(?:main|after|fore)shocks?|slow slip|crustal deformation|stress drops?|microseismic (?:events?|sources?)
""",r'震源|同震|余震|誘発地震|诱发地震|海啸|津波')

# In applied journals the same words may refer to a meeting, a load on
# a structure or to oil exploration. Preserve actual source analyses.
APPLIED_OUTCOMES=scope.pattern(r"""
    workshop (?:report|preview|review)|(?:injection induced seismicity|tsunami deposits?) workshops?|
    (?:industry|annual|spe|seg) workshops?|(?:wave|bore) (?:loads?|loading|forces?) (?:on|acting)|
    (?:wave|bore) (?:impact|impingement|effects?) on (?:a |the )?(?:rectangular |vertical )?(?:walls?|structures?)|
    (?:tsunami|tsunami waves?) (?:loads?|loading|forces?|induced (?:loads?|forces?)) on |
    induced forces? on (?:the |a )?structure|underwater barriers?|silo structures?|
    stick slip piezoelectric|(?:recovery status and challenges|extrapolation of population|population distributions?)|
    next generation marine seismic sources?|acoustic modelling of low frequency seismic sources
""")
def secondary_noise(p,t):
    if APPLIED_OUTCOMES.search(t) and not re.search(
            r'\b(?:seismic source parameters?|earthquake rupture|slip distribution|inversion of tsunami (?:waveforms?|sources?)|tsunami source inversion)\b',t):return True
    if (p.get('journal') in EXPLORATION_VENUES and INDUSTRIAL_TARGET.search(t)
            and not SOURCE_PROCESS.search(t)):return True
    if OPINION.search(t) or NEWS_KEY.search(p['id']):return True
    if re.search(r'^responses? to (?:the )?comments? of| (?:reply|comment)$',t):return True
    if p['journal'] in ('Nature','Science') and not p.get('abstractAvailable') and not p.get('_abstract'):return True
    if PRACTICE.search(t) and not PHYSICS.search(t):return True
    if re.search(r'\b(?:foundation pit|retaining (?:piles?|walls?)|pile[- ]?raft|tunnel linings?)\b',t):return True
    if re.search(r'\b(?:monitoring storm|hurricane tracking|storm evolution|cyclone evolution)\b',t) and not re.search(
            r'\b(?:tsunami|meteotsunami|earthquake|microseisms?)s?\b',t):return True
    if re.search(r'\b(?:shielding piles?|vibration isolation|structural damping systems?|tunnel linings?|blast loading|model piles?|pile foundation|elastic metamaterials?)\b',t) and not PHYSICS.search(t):return True
    if re.search(r'\b(buildings?|bridges?|tunnels?|dams?|pipeline\w*|infrastructure|offshore structures?|basins? of attraction)\b',t):
        if not (PHYSICS.search(t) or re.search(r'\b(?:catalog\w* building|building (?:a|an|the|earthquake|seism\w*|fault|data)|building blocks?|natural dams?|landslide dams?|reservoir induced|dam induced|research infrastructure|seismic stations?|seismic network\w*)\b',t)):
            return True
    if p['journal'].startswith('Journal of Japan Society of Civil Engineers') and not PHYSICS.search(t):
        return not bool(re.search(r'\b(?:tide gauge\w*|coastal tsunami|seafloor|tsunami deposits?|paleo\w*|ocean bottom|seismic inversion|tsunami forecast\w*|tsunami simulation\w*|offshore tsunami|tsunami modelling|sea level|tsunami hazard|tsunami records?|tsunami measurements?)\b',t))
    return False

# The allow-list is a review of a specific publication and edition. Never
# allow a translated title, a different journal, or a subject-only review
# to serve as evidence of a link to an earthquake.
REVIEWED=read(CONFIG/'subject-evidence.json',{})
def reviewed_subject(p):
    key=p.get('id','')
    r=REVIEWED.get(key)
    if not r or p.get('kind')!='article' or not p.get('abstractAvailable'):return None
    if (p.get('events') or p.get('proof') or p.get('journal')!=r['journal'] or
            p.get('date','')[:4]!=r['year'] or not reading_matches(p,r)):return None
    why=scope.reason(p)
    # “Victims” in this original title refers to archaeological evidence
    # within a dated tsunami layer. It is not a health outcome study.
    if why=='social' and key=='10.1073/pnas.2114213118':return r
    # This review discusses coastal preparedness but explicitly surveys
    # tsunami observations, propagation, inundation and hybrid forecasting.
    if why=='application' and key=='10.1038/s44304-026-00195-7':return r
    return r if why in ('','unconfirmed') else None

# Specific observations and methods whose names often replace "earthquake"
# in a title. Keep the negative discipline and application tests above them.
SIGNAL=scope.pattern(r"""
(?:low|high) velocity layers? .{0,40}mantle transition zone|mantle transition zone .{0,46}(?:low|high) velocity layers?|
seismically induced (?:ground effects?|tension cracks?)|scattering attenuation .{0,78}seismic sequences?|
seismic waves? .{0,42}(?:permeability|crustal strain)|(?:high frequency|spectral) earthquake magnitude\w*|
(?:seismic|teleseismic|seismological) (?:phase|arrival|p wave|s wave)s? (?:detec\w*|picking|picker\w*|associa\w*|classification|identification|picks?)|
(?:seismic|teleseismic) (?:wave (?:propagat\w*|attenuation|polarization|splitting|dispersion|tomography|velocit\w*|scattering)|(?:wavet?rain|coda) waves?)|
(?:shear wave|sks|skks|s wave) splitting|(?:teleseismic|seismic) receiver functions?|
(?:seismological|earthquake|seismic) geodesy|seismic networks? .{0,70}(?:active faults?|seismicity|seismic monitoring|earthquakes?)|
(?:geodetic|seismogeodetic) (?:strain rates?|deformation|strain fields?|displacements?|inversions?)|
(?:crustal|lithospheric) (?:deformation|motion|strain|velocity) (?:fields?|rates?|from|inferred|constrained|observed|measured|across)|
high rate (?:gnss|gps) (?:displacement\w*|waveforms?|seismology|seismogeodesy)|
geodetic (?:locking|coupling)|(?:insar|gnss|gps) (?:coseismic|ground displacement|surface displacement)|seismogeodes\w*
""",r'震相(?:拾取|识别|检测|关联)|震群(?:重定位|精定位)|断层(?:闭锁|滑动|滑移|错动)|剪切波分裂|地壳(?:形变|运动速度场)|同震形变|震后余滑|大地测量反演|断层带围陷波')
# Terrestrial waveform and geodetic methods are often published without
# "earthquake" in the title. Restrict ambiguous wave names to solid-Earth
# settings. A receiver/sensor application by itself is not an earthquake study.
# Keep teleseismic observations even if they constrain the deep Earth.
# A mineral deformation experiment, by itself, is not a waveform study.
DEEP_EARTH=scope.pattern(r'inner core|outer core|lower mantle|core mantle boundary|seismic attenuation of the upper mantle')
DEEP_OBSERVATION=scope.pattern(r"""
earthquakes?|seismograms?|seismometers?|seismic (?:waves?|phases?|arrays?|data|records?|tomography|doublets?)|
(?:body|surface|shear|converted|scattered|p|s) waves?|waveform\w*|pkikp|pkp|pkikp2|scs|sdiff|pdiff|seismic doublets?|
seismic noise|(?:travel|arrival) times?|noise cross correlations?|receiver functions?|(?:adjoint|seismological) tomography
""")
WAVE_METHOD=scope.pattern(r"""
seismogeode(?:sy|tic\w*)|(?:geodetic|gnss|gps) (?:p waves?|s waves?|strong motion|seismology|ground motions?)|
(?:full )?waveform tomography (?:of|using|from) .{0,72}(?:crust\w*|lithospher\w*|seismic data|subduct\w*|earthquakes?)|

(?:p |s |ps |radial |converted |common conversion point )?receiver functions?|
(?:ambient noise|surface wave|body wave|rayleigh wave|love wave|local earthquake|seismic|seismological|teleseismic|seismic noise|seismic ambient noise|p wave|s wave) (?:travel time |adjoint |waveform |phase velocity |velocity |dispersion )?tomograph\w*|
(?:crustal|upper mantle|lithospheric|fault zone|near surface) (?:shear wave |p wave |s wave |seismic )?(?:wave speeds?|seismicity|seismic structure|velocity (?:structure|models?))|
(?:ocean bottom|broadband|borehole|short period|three component|ocean floor) seismometers?|
(?:seismic|seismological) (?:array processing|noise interferometry|noise correlations?|interferometry|wavefields?|velocity (?:structure|models?)|anisotropy|slowness|phase velocities|phas\w* arrivals?)|
(?:seismic|teleseismic|earthquake|strong motion|seismogeodetic) (?:recordings?|wave fields?)|
(?:ambient|seismic) noise (?:cross correlations?|interferometry)|microseisms?|
geodetic (?:slip|strain|velocity|constraints on (?:slip|faulting|strain))|(?:gnss|gps|insar) (?:velocity fields?|ground (?:motion|displacements?)|strain rates?)
""",r'接收函数|面波(?:频散|层析|成像|群速度|相速度)|体波层析|地震层析|地震背景噪声|地震(?:干涉|台阵|波场|各向异性)|(?:地壳|上地幔)(?:速度结构|三维速度|波速结构)|(?:地震|地壳|地幔)各向异性|海底地震仪|(?:gnss|gps).{0,8}(?:速度场|应变场|应变率|形变场|震后)|(?:震源|断层|破裂)(?:成像|反演|滑动速率)|断层位错|震源谱|地震矩张量')
WAVE_AMBIGUOUS=scope.pattern(r"""
(?:surface|love|rayleigh|shear|s|p|coda|guided|scattered|converted) waves?|(?:rupture|slip) (?:imaging|kinematics)|wavefield reconstruction|(?:full )?waveform (?:inversion|tomograph\w*)|
distributed acoustic sensing|wave propagation|phase velocity|seismic noise|s wave velocity|vp vs|surface displacements?|deformation fields?
""",r'瑞利波|勒夫波|横波|纵波|全波形反演|分布式声学传感|波速比|地表形变')
EARTH_CONTEXT=scope.pattern(r"""
crust\w*|lithospher\w*|continental margin\w*|seismolog\w*|seismometers?|seismic (?:arrays?|networks?|stations?|waves?)|
(?:plate|fault) boundar\w*|fault\w*|moho|upper mantle|plate interfaces?|subduct\w*|tecton\w*|earthquakes?|ambient (?:seismic )?noise|subduction zones?|strong motion|seafloor geodesy|interstation|earth s (?:surface|interior)
""",r'地震|地壳|岩石圈|上地幔|俯冲|断层|地震台网|震中|测震|大地测量')
WAVE_OTHER=scope.pattern(r"""
spacecraft|ionosonde|seismic exploration|seismic prospecting|ore deposits?|unconventional reservoirs?|hydraulic fracturing in shale|
hydrocarbons?|petroleum|oil (?:and gas|exploration|fields?)|(?:geothermal|gas|oil|carbonate|coal|shale) reservoirs?|shale gas|oilfield\w*|
exploration seismic|coal exploration|reservoir characterization|(?:co2|co 2|carbon) (?:sequestration|storage)|seismic facies|co 2 2|reservoir monitoring|monitoring of (?:buildings?|bridges?)|(?:wind|solar) (?:farms?|turbines?)|building response|high rise buildings?|structural health monitoring|civil structures?|archaeological|structure prediction|crystallographic preferred orientations?|single crystals?|mineral physics|lowermost mantle|planetary core|oil wells?|steel|concrete|metamaterials?|ultrasonic\w*|acoustic wave (?:sensors?|devices?)|piezoelectri\w*|immunosensors?|biosensors?|tumou?rs?|brain|clinical|acoustic emission of|solar (?:corona|atmosphere)|stars?|galax\w*|planets?
""",r'医疗|临床|肿瘤|石油勘探|油气勘探|地震勘探|煤田勘探|煤矿开采|油藏|油气藏|储层预测|混凝土|超声波|压电传感|月球|火星')
# Papers about geodetic constraints, fault mechanics and array observations
# need not use the word "earthquake". Avoid ice, magma and non-Earth analogues.
CRUST_OBSERVATION=scope.pattern(r"""
borehole (?:strainmeters?|strain observations?)|(?:geodetic|gps|gnss|insar) (?:imaging|measurements?|time series|observations?|models?|modeling|constraints?|inversion\w*)|
earthquake (?:location|waveform|phase) datasets?|creepmeters?|(?:crustal|lithospheric) (?:velocities|motion|strain|deformations?)|
(?:seismic|seismograph|seismological|seismometer|strong motion|accelerometric|seismic monitoring) (?:networks?|arrays?|stations?)|seismometer arrays?|
subduction (?:zone )?interface\w*|subduction earthquake cycles?|megathrust\w*|(?:thrust|normal|strike slip|active|subduction) faults?|
(?:aseismic|episodic|triggered|transient|tectonic|creep|shallow|deep) slip|(?:episodic )?slip and tremor|(?:nonvolcanic|non volcanic|tectonic) tremor|
tremor (?:location|migration|activity|bursts?|sources?|detection)|low frequency events?|seismic (?:tremor|stress|radiation|array|strain|moment|monitoring)|
fault (?:gouge|weakening|friction|locking|activity|strength|instability|models?|rheology|geometry|geometrical structure)|seismogenic\w*|
plate (?:boundaries|boundary|motion\w*|coupling)|rupture (?:fronts?|speeds?|velocities|velocity|directivity)|seismic evidence for slab|
(?:laboratory|slow) quakes?|(?:earthquake|seismic) source\w*
""",r'应变仪|钻孔应变|断层几何|亚失稳|慢地震|非火山震颤|震源物理|震源机制|地震台站|强震动台网|地震动模拟|发震断层|同震位移|地震活动性|震间形变|断层蠕滑')
CRUST_TARGET=scope.pattern(r"""
(?:earthquake|earthquakes|seismicity|faults?|faulting|slip|stick slip|asperit\w*|ruptures?|velocity weakening|friction\w*|tectonic\w*|strain accumulation|
subduct\w*|shear zones?|plate motion|trench migration|postseismic|interseismic|aseismic|coseismic|seismogenic\w*|fault gouge|
seismotectonic\w*|preseismic|normal faulting|crustal deformation\w*|seismic (?:events?|observations?|data|networks?|wave\w*|stress|sequences?)|
laboratory quakes?|tremor|terrestrial deformation|crustal strain|geodetic imaging|borehole strainmeters?|seismic evidence for slab)
""",r'地震|地壳|断裂|断层|板块|断错|应变观测|地应力|余震|形变|同震|震源|震间|震后')
NONTECTONIC=scope.pattern(r"""
ceres|asteroids?|bolide\w*|paleolongitude|pile groups?|nuclear tests?|turbidity currents?|hydrothermal tremor|near seafloor thrust fault|
whales?|fisheries|erosion|crystal preferred orientations?|olivine|petrology|exhumed|isotop\w*|geochemical|rock dating|
magmas?|volcano\w*|volcanic|eruption\w*|calderas?|meteorites?|mars|martian|mercury|martian|lunar|moon|enceladus|europa|titan|venus|
ice sheets?|glacier\w*|meltwater|ice mass|subglacial|glacial|hydrology|geoid\w*|hydrological|snow cover|space weather|
non tectonic|ionospher\w*|tropospher\w*|atmospheric|electrical|paleomagnetic|magnetic fabric|offshore wind|drilling fluid\w*|
wellbore|experimental design|seismic design|soil structure|shear walls?|landslide susceptibility|site response of buildings?|truss\w*|
palaeo\w*|igneous|duplex steels?|brittle metal\w*|x ray|battery|solar|coating\w*|semiconductor\w*|carbon dioxide|gneiss\w*|turbidit\w*|
evolution of the|tectonic evolution|terrane\w*|palaeozoi\w*|mesozoic|triassic|miocene|cretaceous|jurassic|proterozoic|paleozoic|oligocene|permian
""",r'火星|月球|冰川|矿产资源|古生代|中生代|新生代|沉积演化|台站管理')
def geophysical_study(t):
    if re.search(r'\bmeteotsunamis?\b|气象海啸',t):
        return not bool(re.search(r'\b(?:injur\w*|economic\w*|casualties|societ\w*|victims?|policies|policy|social)\b',t))
    if not CRUST_OBSERVATION.search(t) or WAVE_OTHER.search(t) or NONTECTONIC.search(t):return False
    if re.search(r'\b(?:laboratory quakes?|seismic (?:networks?|arrays?)|borehole strainmeters?|seismic (?:radiation|moment)|(?:non volcanic|tectonic) tremor)\b',t):
        return True
    if not CRUST_TARGET.search(t):return False
    if re.search(r'\bplate motion\w*\b',t) and not re.search(r'\b(?:earthquakes?|reference frames?|gnss|gps|geodetic|crustal|tectonic|slip|faults?|locking|deformation|itrf\w*|geodesy|stress|slab geometry|velocit\w*|strain)\b',t):return False
    if re.search(r'\b(?:subduction|normal|strike slip|active) faults?\b|\b(?:subduction (?:zone )?interfaces?|plate boundar\w*|fault models?)\b',t):
        return bool(re.search(r'\b(?:geometry|geometrical structure|crustal (?:motion|deformation|rotation)|stress\w*|fault (?:strength|slip|friction)|geodetic\w*|geodesy|earthquakes?|seismic\w*|gps|gnss|insar|earthquake cycle|stick slip|friction\w*|mechanics?|mechanical|strength|weak|weakening|tremor|velocity|velocity weakening|ruptur\w*|slip (?:along|deficit|rates?|stability)|locking|coupling|shear stress|creep\w*)\b',t))
    return True

def wave_study(t):
    return bool((WAVE_METHOD.search(t) or (WAVE_AMBIGUOUS.search(t) and EARTH_CONTEXT.search(t)))
                and not WAVE_OTHER.search(t))

def qualifies(p):
    code=tracked(p)
    if not code:return False
    if code=='repository':
        return not scope.reason(p)
    if reviewed_subject(p):return True
    t=scope.norm(scope.positive_methods(p.get('title','')))
    # A calving-generated tsunami is a physical source study. Remove only
    # the ice token when checking the non-terrestrial and editorial vetoes.
    ice=observables.ice_source(t) or observables.ice_waveform(t)
    if code in ('manuscript','agency'):
        from manuscripts import relevant
        if not relevant(p,t):return False
    if OUTSIDE.search(observables.ICE.sub(' ',t) if ice else t) or EXTRA_NOISE.search(t):return False
    reason=scope.reason(p)
    interior=observables.interior_method(t,set(p.get('scopeSignals',()))) if p.get('abstractAvailable') else ''
    if reason and not (reason=='unconfirmed' and interior):return False
    if code not in VENUES and secondary_noise(p,t):return False
    if (re.search(r'\b(?:gas explosions?|large gas reservoirs?|reservoir scale subsurface monitoring|bubbles attenuate elastic waves)\b',t)
            and not re.search(r'\b(?:earthquakes?|induced seismicity|tsunamis?)\b',t)):return False
    if STRUCTURAL_SEQUENCE.search(t) and (scope.OBSERVABLE.search(t) or re.search(r'\b(?:main|after|fore) ?shocks?\b',t)):return False
    if (ice or interior or observables.solid_waveform(t) or observables.direct_source(t)
            or observables.motion_method(t)):return True
    if not (WAVE_OTHER.search(t) or NONTECTONIC.search(t) or STRUCTURAL_SEQUENCE.search(t)) and observables.measure(t):
        if not observables.off_target(t,scope.norm(p.get('_abstract','')[:3500])):return True
    if scope.OBSERVABLE.search(t) and not WAVE_OTHER.search(t.replace('lowermost mantle','mantle')) and not re.search(
        r'\b(?:mars|marsquakes?|martian|moon|lunar|mercury|venus|planetary|meteorites?|single crystals?|ab initio|'
        r'coal mining|oil exploration|petroleum|solar wind|bow shock)\b',t):return True
    if DEEP_EARTH.search(t):
        return bool(DEEP_OBSERVATION.search(t) and not WAVE_OTHER.search(t) and
                    not re.search(r'\b(?:mercury|venus|planetary|meteorites?|experimental deformation|lattice preferred|textured hcp|single crystals?|ab initio)\b',t))
    if wave_study(t) or geophysical_study(t):return True
    if (re.search(r'\b(?:fore ?shock|after ?shock|main ?shock)s?\b',t) and
        re.search(r'\b(?:slip|trigger\w*|earthquake\w*|stress transfer|seism\w*|rupture\w*|epicentr\w*|hypocentr\w*)\b',t)
        and not re.search(r'\b(?:interplanetary|solar|bow shock|foreshock transients?)\b',t)):return True
    if CHINESE_TOPIC.search(t):return True
    if SIGNAL.search(t) and not re.search(r'\b(?:co ?2 storage|carbon storage|oil exploration|hydrocarbon|reservoir characterization|petroleum|coal exploration|geologic co ?2)\b',t):return True
    if re.search(r'\bforeshocks?\b',t) and not re.search(r'\b(?:\w*earthquakes?|seismic\w*|main ?shocks?|after ?shocks?|fault\w*|california|sequences?|foreshock activity|damage zone|spatial density)\b',t):
        return False
    if PHYSICAL.search(t):
        if code in BROAD and not re.search(r'\b(?:frictional motion of dissimilar materials|velocity weakening and strengthening friction|\w*earthquakes?|earth quakes?|tsunami\w*|\w*seismic\w*|fault\w*|megathrust\w*|seism\w*|slow slip|geod\w*|tectonic\w*|subduction|paleoseism\w*|frictional (?:interfaces?|slip)|rock (?:friction|rupture)|dynamic rupture|ruptures? during reservoir)\b',t):
            return False
        return True
    if GEODETIC.search(t) and FAULT.search(t):return True
    signals=set(p.get('scopeSignals',()))
    if p.get('abstractAvailable') and signals<=scope.ABSTRACT_SIGNALS.keys():
        if {'labrock','sequence'}<=signals and re.search(r'\b(?:triggering|rock fracture|porous rocks?|clastic materials?|microcracks?)\b',t):return True
        if {'geodesy','wave'}<=signals and re.search(r'\b(?:crust mantle|crustal|lithospheric) (?:mechanical )?coupling\b',t):return True
        if {'fault','stress'}<=signals and re.search(r'\b(?:plate boundary|mantle viscosity)\b',t):return True
    if not CONTEXT.search(t) and 'asperity' not in t:return False
    if 'friction' in signals and 'rupture' in signals and p.get('abstractAvailable'):return True
    if code in BROAD and not re.search(r'\b(?:seismicity|fault\w*|seismogenic\w*|geodetic\w*|friction\w*|rupture\w*|plate boundary|tremor\w*)\b',t):return False
    return bool(p.get('abstractAvailable') and len(signals)>=2 and
                signals<=scope.ABSTRACT_SIGNALS.keys() and
                signals.intersection(('rupture','fault','mechanism','tsunami','motion','sequence','friction')))

def candidate(p):
    if not tracked(p):return
    title=p['title'];ab=p.get('_abstract','')
    candidate=dict(p,events=[],proof=[])
    if ab or not candidate.get('tags'):
        candidate.update(tags=topics(title,ab),terms=terms(title,ab))
    if ab:
        candidate['abstractAvailable']=True
        candidate.pop('scopeSignals',None)
        if not qualifies(candidate):
            # Two different physical observations may supply missing context
            # in a title like “Imaging a locked patch on the San Andreas”.
            text=scope.norm(scope.positive_methods(ab[:7500]))
            allowed=not any(rule.search(text) for rule in (scope.NON_PHYSICAL,scope.ENDPOINT,scope.LAND_USE,
                    scope.EXPOSURE,scope.BUILT_TARGET,scope.STRUCTURE_ONLY))
            if allowed and (evidence:=observables.interior_signals(scope.norm(title),text)):
                candidate['scopeSignals']=list(evidence)
            elif allowed and (PHYSICAL.search(text) or re.search(r'\b(?:fault friction|microseismic monitoring|seismic anisotropy|megathrusts?)\b',text)):
                keys=[k for k,rule in scope.ABSTRACT_SIGNALS.items() if rule.search(text)]
                if len(keys)>=2:candidate['scopeSignals']=keys
    if qualifies(candidate):
        if review:=reviewed_subject(candidate):candidate['tags']=list(review['tags'])
        if method:=observables.interior_method(scope.norm(title),set(candidate.get('scopeSignals',()))):
            candidate['tags']=[method]
        if candidate['tags']==['other'] and (method:=observables.measure(scope.norm(title))):
            candidate['tags']=[method]
        if candidate['tags']==['other'] and geophysical_study(scope.norm(title)):
            t=scope.norm(title)
            candidate['tags']=['tsunami' if 'tsunami' in t or '海啸' in t else
                    'geodesy' if GEODETIC.search(t) or 'strainmeter' in t else
                    'waveform' if re.search(r'seismic (?:networks?|stations?|arrays?)|台网|台站',t) else 'tectonics']
        if candidate['tags']==['other'] and (wave_study(scope.norm(title)) or DEEP_EARTH.search(scope.norm(title))):
            candidate['tags']=['geodesy' if GEODETIC.search(scope.norm(title)) else 'waveform']
        if candidate['tags']==['other'] and 'labrock' in candidate.get('scopeSignals',()):
            candidate['tags']=['rupture']
        if candidate['tags']==['other'] and scope.OBSERVABLE.search(t:=scope.norm(title)):
            candidate['tags']=['waveform' if re.search(r'\bseismic|mantle|(?:love|rayleigh) wave|seismolog',t)
                    else 'geodesy' if re.search(r'viscosity|viscoelastic|geodetic|postseismic',t)
                    else 'rupture' if re.search(r'slip|nucleation|strength|rupture|friction|gouge',t) else 'cycle']
        return candidate

def load(path=FILE):
    return {p['id']:p for p in jsonlines(path)} if path.is_file() else {}

def transfer(previous,works):
    """Keep a checked guide when new evidence links its edition to an event."""
    for key in previous.keys() & works.keys():
        p=works[key]
        old=previous[key]
        if (not p.get('events') or old.get('title')!=p.get('title') or
            old.get('revision',0)!=p.get('revision',0)):continue
        p['sources']=sorted(set(old.get('sources',()))|set(p.get('sources',())))
        if not p.get('translation') and old.get('translation'):
            p['translation']=old['translation']
            if old.get('model'):p.setdefault('model',old['model'])
        if not p.get('zh') and old.get('zh') and old.get('en'):
            p.update(zh=old['zh'],en=old['en'],model=old.get('model','整理'))
        if old.get('abstractAvailable'):p['abstractAvailable']=True
        audit_public_note(p)

def recover_editions(previous,works,remaining,withdrawn):
    """A newly linked journal edition must not erase a searchable preprint."""
    from intake import direct_events
    blocked=set(withdrawn)|set(read(CONFIG/'exclude.json',{}))|set(read(CONFIG/'mirrors.json',{}))|set(read(CONFIG/'subject-only.json',{}))
    missing={k:p for k,p in previous.items() if k not in remaining and k not in works
             and k not in blocked and p['kind']=='preprint' and not scope.reason(p)}
    if not missing:return
    for family in Families({**missing,**works}).groups():
        if not any(p['id'] in missing for p in family):continue
        ids=direct_events(family)
        if not ids:continue
        for p in family:
            if p['id'] in missing:
                works[p['id']]=dict(p,events=ids,proof=['版本关联']*len(ids))

def refresh(previous,rows,works,withdrawn,stamp):
    blocked=set(withdrawn)|set(read(CONFIG/'exclude.json',{}))|set(read(CONFIG/'mirrors.json',{}))
    result={k:v for k,v in previous.items() if k not in works and k not in blocked and qualifies(v)}
    pending={}
    for p in rows:
        if not p or not tracked(p):continue
        k=p['id']
        if k in works or k in blocked:continue
        pending[k]=merge(p,pending.get(k) or result.get(k))
    for k,item in pending.items():
        if k in previous and not item.get('_abstract') and item['title']==previous[k]['title'] and item.get('revision',0)==previous[k].get('revision',0):
            # A title-only re-deposit must not remove stronger evidence.
            for name in ('scopeSignals','abstractAvailable','tags','terms'):
                if name in previous[k]:item[name]=previous[k][name]
        p=candidate(item)
        if not p:
            result.pop(k,None)
            continue
        if k not in previous:p.update(added=asdate(stamp).astimezone(BJ).date().isoformat(),indexedAt=stamp)
        result[k]=p
    # An event-linked preprint or another copy of the same paper wins.
    for family in Families({**works,**result}).groups():
        if len(family)==1:continue
        linked=any(p['id'] in works for p in family)
        # Keep each verified deposit DOI searchable. Group versions at build
        # time, exactly as in the event library, and count the set only once.
        if not linked and (all(p['kind']=='data' for p in family) or
            any(p['kind']=='preprint' for p in family) and all(p['kind']in ('preprint','article') for p in family)):continue
        for p in family if linked else family[1:]:result.pop(p['id'],None)
    return result

def commit(rows,path=FILE):
    titles=read(CONFIG/'titles.json',{})
    notes=read(CONFIG/'readings.json',{})
    data=[]
    for k in sorted(rows):
        p=rows[k]
        note=notes.get(k)
        if note and not note.get('roles'):apply_reading(p,note)
        audit_public_note(p)
        if k in titles:apply_title(p,titles[k])
        if p.get('events') or p.get('proof') or not qualifies(p):raise ValueError('Invalid subject '+k)
        data.append(public(p))
    save(path,data)
