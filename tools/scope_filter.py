"""Scope comes before earthquake attribution. Only source metadata is evidence.

An earthquake name is a geographic link, not a subject classification. Evaluate
source titles and venues, never translations or generated text. Published
labels can only supplement a positive Earth-science signal.
"""
from __future__ import annotations
import re
import unicodedata
from functools import lru_cache

def norm(value):
    value=unicodedata.normalize('NFKD',str(value or '').casefold().replace('ı','i').replace('ø','o'))
    return ' '.join(re.sub(r'[\W_]+',' ',''.join(c for c in value if not unicodedata.combining(c))).split())

def pattern(terms,asia=''):
    # Word boundaries for Latin text. Unsegmented scripts need explicit phrases.
    return re.compile(r'(?<![a-z])(?:'+'|'.join(t.strip()for t in terms.split('|'))+r')(?![a-z])'+(r'|(?:'+asia+r')' if asia else ''))

CLINICAL=pattern(r"""
medic(?:ine|al|ines|ina|o|alization)|biomed\w*|medec\w*|sante|saude|salud|saglik\w*|hastane\w*|hemsire\w*|
saglikci\w*|psik\w*|terapi\w*|sagligi|yaralan\w*|traum\w*|posttraum\w*|health(?:care|y)?|caregiv\w*|health care|
nurs\w*|midwi\w*|psych\w*|psychiatr\w*|neuro(?! fuzzy)\w*|psychosocial|psikososyal|dental|dentist\w*|therap\w*|
psychi\w*|clinical|rehabilitation of survivors|primary care|care prevention|respiratory|postoperative|
traumatolog\w*|care of|diabet\w*|glucose|immuniz\w*|antibiotic\w*|infectious\w*|materni\w*|pathogen\w*|sagligi|
treatment outcome\w*|public sanitation|self reported|opthalm\w*|anatomy|maternity|healthcare workers?|midwives|
malaria|covid|disabilities|disability|counsel\w*|bereavement|depresyon\w*|burn injuries|wounds?|youth|oncolog\w*|
dementia|patient care|disaster victim\w*|patient\w*|clin\w*al|orthop(?:aed|ed)\w*|surger\w*|surgic\w*|surgeon\w*|
radiolog\w*|emergency department\w*|triage|prehospital|family practice|paramedic\w*|physician\w*|doctors?|
crush (?:injur\w*|syndrome)|rehabilitation medicine|mental|well ?being|ptsd|ptss|post traumatic|depressive|
depression(?! in the crust)|anxi\w*|distress|resilience among|quality of life|life satisfaction|self efficacy|
self esteem|self harm|bereave\w*|grief|stress disorders?|traumatic stress|post disaster stress|loneliness|lonely|
emotional|emotion regulation|coping|mindful\w*|burnout|substance use|alcohol|smoking|suicid\w*|insomnia|sleep\w*|
fear (?:of|and)|suicidal|epidemic(?! (?:type|model|aftershock))|epidemiolog\w*|diseas\w*|outbreak\w*|cardio\w*|
sudden death|syndrome\w*|mortality|morbidity|life expectancy|pharma\w*|fractured patients|renal|kidney|cancer|
diabetes|hypertension|dialysis|amput\w*|autism|pediatric\w*|paediatric\w*|infect\w*|vaccin\w*|covid\w*|
coronavirus|cholera|tuberculosis|respiratory|nutrition\w*|emergency care|blood pressure|blood donor\w*|pregnan\w*|
childbirth|births?|fertility|infants?|perinatal|neonatal|obstetric\w*|breastfeeding|maternal|childhood|children|
adolescen\w*|youths?|elderly|older adults?|aged people|cogniti\w*|emergency room|treatment of|symptoms?|
diagnos(?:is|es|tic)|psycho\w*|lancet|j ?med|bmj|pediatrics|psychiatry|orthotics|kinesiology|oncolog\w*|
patholog\w*|hygiene|immunolog\w*|anaesth\w*|anesth\w*|physiotherap\w*|psychi\w*|clinical|
rehabilitation of survivors|primary care|care prevention|respiratory|postoperative|traumatolog\w*|care of|
diabet\w*|glucose|immuniz\w*|antibiotic\w*|infectious\w*|materni\w*|pathogen\w*|sagligi|treatment outcome\w*|
public sanitation|self reported|opthalm\w*|anatomy|maternity|healthcare workers?|midwives|malaria|covid|
disabilities|disability|counsel\w*|bereavement|depresyon\w*|burn injuries|wounds?|youth|oncolog\w*|dementia|
patient care|disaster victim\w*|dermatolog\w*|drug\w*|gynecol\w*|gynaecol\w*
""",r'医学|医療|医疗|医药|卫生|衛生|医院|病院|救治|患者|生理健康|心理|疾病|流行病|疫苗|创伤|骨科|护理|伤员|幸存者|看護|精神保健|精神健康|精神障碍|学生|児童|小児|儿童|青少年|患儿|診療|手術|受伤|伤病|妊娠|高齢者|抑郁|焦虑|康复治疗|传染病|慢性病|公共健康')
SOCIETY=pattern(r"""
social(?:ly)?|socio\w+|societal|econom\w*|economic\w*|income\w*|poverty|inequalit\w*(?![a-z]| constrained|
 constraints)|livelihood\w*|gender\w*|ethnic\w*|indigenous people\w*|victims?|survivors?|survival of|trafficking|
refugees?|humanitarian|evacuees?|evacuation\w*|displaced (?:persons?|people|families)|population displacement|
human mobility|migration of (?:people|population)|residents?|parents?|households?|families|
family(?! (?:of (?:aftershocks|faults|earthquakes)|earthquake))|women|girls?|boys|students?|teachers?|
classroom\w*|school\w*|educat\w*|academi[c]\w* perform\w*|universit\w* students?|schooling|pedagog\w*|awareness|
perceptions?|risk communication|communication strategies|lessons (?:in|for) disaster|preparedness|
questionnaire\w*|qualitative (?:study|research|analysis)|interviews?|public opinion|sentiment\w*|narrative\w*|
journalism|mass media|news media|media coverage|newspapers?|facebook|instagram|weibo|twitter|tweets?|tiktok|
digital media|advertis\w*|misinformation|disinformation|rumou?rs?|cultur\w*|religio\w*|theolog\w*|faith|
spiritual\w*|religion|spirituality|touris\w*|anthropolog\w*|politic\w*|electoral|voting|government\w*|governance|
policy|policies|organisational|organizational|public administration|ethics|law and|legal|leadership|human rights|
philosoph\w*|media studies|insurance\w*|financ\w*|stock (?:price|returns|market)|consumption|taxation|
capital market\w*|business\w*|labou?r|employment|unemployment|supply chains?|food (?:safety|security)|logistics?|
donations?|charit\w*|volunteer\w*|fundraising|aid (?:distribution|delivery)|disaster relief|foreign relief|
relief activities|rescue|first responders?|hospital\w*|emergency management|disaster (?:management|response|
relief|recovery|governance|education|preparedness)|recovery of communities|community (?:resilience|recovery|
preparedness)|urban (?:planning|renewal|resilience|reconstruction|recovery)|resettlement|shelters?|housing|
homeless\w*|food insecurity|reconstruction (?:planning|policy|policies|projects?|and recovery)|
disaster reconstruction|post earthquake reconstruction|disaster waste|casualties|fatalit\w*|death toll|injur\w*|
human losses|facilities management|deaths?|ogrenci\w*|ogretmen\w*|egitim\w*|depremzede\w*|cocuk\w*|kadin\w*|
toplum\w*|sosyal\w*|iletisim\w*|ekonomi\w*|turizm\w*|yardim\w*|afet yonetimi|kaygi\w*|hayat\w*|dini|toplumsal|
disaster resilience|equitable society|human (?:survival|safety|vulnerability|resource\w*|population|behavior|
behaviour|drifting|settlement\w*|impacts?)|red cross|in the media|tweet\w*|blog\w*|media coverage|
earthquake culture|outreach|actuarial|industry|industrial facilit\w*|media repository|media studies|
public relations|migration patterns|employment|informal settlements|human survival|authorities|social work|coping|
communication network\w*|decision support|emergency response|mobile phone data|cohesion|flood insurance|
crowd behavior|relief supplies|response system|fire\w* due|outreach|demogra\w*|recovery planning|
infrastructure resilience|road closures|community based recovery|public attitudes|stakeholders?|social network\w*|
indigenous knowledge|human behavio\w*|visitors?|housing reconstruction|public participation|urban resilience|
voluntar\w*|collaboration network|donation\w*|international aid|institutions?|peacebuilding|pandemic|market\w*|
welfare|barinma|dayanis\w*|depres\w*|psico\w*|educacion|reconstruccion|personas|kesehatan|masyarakat|pendidikan
""",r'社会|社會|经济|経済|震后重建|灾后重建|灾后恢复|復興|避難|避难|应急管理|应急救援|应急响应|救灾|救援|灾区群众|舆情|輿情|微博|谣言|救助|教育|学校|高校|民族文化|居民|家庭|被災者|灾民|灾后安置|仮設住宅|市民意識|问卷调查|アンケート|人员伤亡|人口流动|保险|旅游|媒体|報道|新闻|防災意識|物资调度')
# Strong evidence that the title concerns observations or a physical Earth process.
PHYSICS=pattern(r"""
seismic arrays?|dense array data|earthquake source|earthquake geology|thermal anomal\w*|thermal remote sensing|earthquake anomal\w*|
earthquake magnitude|magnitude prediction|tec data|electron density|vlf radio waves?|ulf waves?|
free oscillations?|strainmeters?|seismic analysis|epicentral distances?|satellite geodesy|geodetic network\w*|
geospatial deformation|displacement fields?|radar offset\w*|sar images?|radar images?|seismo ?ionospher\w*|
swarm satellite|geothermal|premonitory anomal\w*|thermal precursor\w*|foreshocks?|geodetic time series|
geodetic measurements?|geodetic strain|inversion of(?: the)? source|plate movement|tectonophysics|
broadband synthetics?|heat flow|regional stress|continental collision|geophysical exploration|coastal erosion|
grace satellite\w*|free vibration of the earth|basin structure|satellite altimetr\w*|observed intensit\w*|
dip angle|gps derived|hydrodynami\w*|geotechnical aspects|paleoseismolog\w*|seismic signal\w*|seismotectonic\w*|
topographic amplification|spectral ratios?|h v spectral|magnitude of|seismo acoustic|seismo magnetic|
induced event\w*|earthquake slip|geological survey|rockslide\w*|mineral springs?|environmental effects?|
intra wedge|earthquake reconnaissance|plate boundary|plate interface|subducting|thrust\w*|geoscien\w*|sinkhole\w*|
inversion of|rupture mode|fore ?arc|desplazamientos sismicos|lateral spreading|supershear|radiated energy|
early warning|attenuation of|macro seismic|phase picking|phase ?net|magnitude (?:estimate\w*|estimation|
determination)|array records?|slip zone|induced (?:event|earthquake\w*)|cmt|etas|das array|geodetic instruments?|
ground failure|land ?subsidence|surface displacement|stress strain|seismic sensor\w*|accelerometer\w*|
first arrival|intra plate|tremor\w*|dike intrusion\w*|earthquake (?:sequences?|swarms?|doublets?|physics|
mechanis\w*|nucleation|ruptures?|triggers?|triggering|source\w*|cycle\w*|catalog\w*|locations?|relocations?|
early warning|prediction|forecast\w*|generation|magnitudes?|occurrence|recurrence|detection|parameters?|
precursors?|hypocent\w*|deformation|scaling|statistics)|foreshock\w*|aftershocks?|mainshocks?|multiplets?|
microearthquake\w*|microseismic\w*|paleoseism\w*|palaeoseism\w*|paleotsunami\w*|palaeotsunami\w*|megathrust\w*|
megathrust earthquakes?|great subduction|earthquake doublet|earthquake swarm|induced seismicity|tectonic\w*|
seismotectonic\w*|geophysic\w*|geodet\w*|geodes\w*|geologi\w*|geology|geodynamic\w*|geotechni\w*|geomorph\w*|
geomechan\w*|neotectonic\w*|lithospher\w*|asthenospher\w*|crustal|subduction|mantle|rift\w*|trench\w*|seamount\w*|
slab\w*|moho|pore pressure|pore fluid\w*|stress (?:drop\w*|trans\w*|change\w*|perturbation\w*|field\w*|evolution|
accumulation|rotation)|coulomb|fault\w*|ruptur\w*|asperit\w*|source (?:slip|imaging|inversion\w*|parameters?|
physics|time|model\w*|properties|process\w*|mechanism\w*|characterization|spectr\w*|characteristics|function\w*|
kinematics|complexity|heterogeneity|directivity|region|study)|dynamic triggering|stress triggering|
slip (?:deficit|distribution|inversion|models?|rates?|history|partitioning)|slow slip|stick slip|strike slip|
supershear|afterslip|interplate|intraslab|earth tide\w*|b value\w*|seismicity|seismolog\w*|seismic (?:imaging|
activities|activity|sequence\w*|hazard\w*|wave\w*|data|source\w*|slip|arrays?|stations?|swarm\w*|velocit\w*|
tomograph\w*|moment\w*|phase\w*|attenuation|record\w*|observation\w*|directivity|radiation|quiescence|noise|
anisotropy|energy|intensity|catalog\w*|signals?|shaking|relocation|deformation|gaps?|network\w*|monitoring|
ambient|site effects?|site response|microzon\w*|parameters?|precursors?|coupling|structure)|seismograph\w*|
seismogram\w*|seismogen\w*|seismomet\w*|teleseism\w*|strong motion|accelerogram\w*|ground (?:shaking|motion\w*|
acceleration\w*|deformation|velocity|displacement\w*|subsidence|surface displacement|rupture|failure\w*)|
site (?:responses?|effect\w*|amplification|characteri\w*|resonance)|soil (?:dynamics|amplification|nonlinearity|
response|liquefaction)|microtremor\w*|intensity distribution|intensity maps?|microzonation|macroseism\w*|
isoseism\w*|focal (?:depth\w*|mechanism\w*|parameters?)|hypocent\w*|epicent\w* location|waveform\w*|p waves?|
s waves?|love waves?|rayleigh waves?|surface waves?|surface deformation|wave propagation|back ?projection\w*|
moment tensor\w*|green s functions?|ambient noise|tomograph\w*|infrasound|anisotropy|distributed acoustic sensing|
geonet|strainmeter\w*|seiche\w*|co ?seismic\w*|post ?seismic\w*|pre ?seismic\w*|inter ?seismic\w*|gnss|[cdh]?gps|
[dp]?insar|nisar|sentinel 1|alos 2|palsar\w*|interferometr\w*|synthetic aperture radar|optical (?:offset|
correlation)\w*|pixel (?:offset|tracking)\w*|deformation (?:field\w*|model\w*|measurement\w*)|
gravity (?:change\w*|anomal\w*|gradient\w*|field\w*|variations?)|grace fo|gradiometr\w*|vertical displacement\w*|
horizontal displacement\w*|subsidence|uplift|transient strain|strain (?:rates?|fields?)|magnetotelluric\w*|
geomagnetic\w*|ionospher\w*|electron content|atmospheric (?:gravity|waves?|disturbances?|anomal\w*)|radon|
seismo ?electr\w*|electromagnetic (?:signal\w*|anomal\w*|precursor\w*)|electrical resistivity|geochem\w*|
tsunamis?|tsunamigen\w*|meteotsunam\w*|coastal inundation|swot|dart buoys?|tide ?gauges?|ocean bottom|sea ?floor|
seabed|bathymetr\w*|submarine (?:canyon\w*|slides?)|coastal deformation|debris flows?|liquefaction|landslides?|
rockfalls?|rock avalanches?|slope failures?|slope stability|landslips?|lateral spreading|soil deformation|
sand blows?|lateral spread|turbidity currents?|geohazard\w*|geomorphic|spring water|hot springs?|ground ?water|
hydrogeolog\w*|hydrolog\w*|streamflow|sediment\w*|seismic reflections?|volcani\w*|volcano\w*|magma\w*|caldera|
fay\w*|artci\w*|zemin|heyelan\w*|kirik\w*|tektonik\w*|jeoloji\w*|jeofizik\w*|ivme\w*|sismik aktivite|sivila\w*|
sismicidad|sismotect\w*|falla\w*|deslizamientos?|replicas|deformacion|mecanismo focal|gempa susulan|sesar|
deformasi|likuefaksi
""",r'震源|地震波|波形|震相|地震动|強震動|强震动|强震记录|震级|烈度|发震构造|余震|餘震|前震|震群|地震序列|震中定位|地震定位|地震活动|地震学|地震机制|地震成因|地震作用机制|地震预警|地震危险性|地震观测|地震台|地震监测|地震预测|地震前兆|地震参数|地震目录|破裂|断层|断層|断裂|形变|形變|地殻変動|同震|震后变形|地表位移|地表变形|变形场|干涉测量|卫星测高|重力|应力|应变|大地测量|地球物理|地质|地質|构造|地壳|地幔|地磁|地电|滑移|剪切|俯冲|反投影|地下水|流体|波速|滑坡|崩塌|液化|泥石流|海啸|津波|海底|海岸隆起|电离层|场地效应|场地反应|地盘|地盤|地震動|津波高|観測記録|火山')
VENUE=pattern(r"""
geophysic\w*|seismolog\w*|seismica|earthquake science|earthquakes in northern eurasia|tecton\w*|lithosphere|
geologi\w*|geology|geodes\w*|geodetic\w*|geomatics|earth planets and space|solid earth|earth and space science|
earth and planetary science letters|earthquake research advances|earthquake research communications|
earthquake research in china|seismic record|geosci\w*|geosphere|geochemistry|geodynamic\w*|geomorphol\w*|
geotechn\w*|geohazard\w*|earth surface|seismotectonic\w*|seismic exploration|earthquake prediction|geofisica|
sismologia|seismometer|tsunami science|landslides|remote sensing of environment|acta seismologica|
bulletin of volcanology|geophysical journal|geofizika
""",r'地震|地球物理|地质|地質|地球科学|测绘|大地测量|水文地质|大地构造|地壳|地球信息|地理空间|地学前缘|測地学')
APPLIED=pattern(r"""
reinforced concrete|aquaculture|industrial plants?|community recovery|tsunami recovery|fire following|
tsunami fires?|coastal communit\w*|mountain trails|urban restoration|evacuat\w*|rebuilding|celebrations?|socially|
destruction of buildings|recovery planning|books?|literary|theology|moral|reconstruction policy|biodiversity|
life cycle|taxonom\w*|oil spill\w*|road traffic|paper waste|forest cover|new species|spoon worm|subtidal|annelida|
ornitholog\w*|oyster\w*|commercial fishing|biota|habitat\w*|mammal\w*|species|wildlife|animal\w*|
disaster response|debris management|heritage buildings?|structural vulnerability|damage to (?:houses|housing|
churches|schools|buildings)|transport systems?|financial damage|social vulnerability|vulnerability index|
damage statistics|structural fragility|cultural properties|monument\w*|church(?:es)?|cathedral\w*|minaret\w*|
historical buildings?|architectural heritage|cultural landscape|reinforced masonry|rc (?:building\w*|frame\w*|
bridge\w*|structure\w*)|unreinforced masonry|construction materials?|masonry|steel (?:frames?|structures?|
buildings?)|structural (?:design|damage|performance|resilience|vulnerabilit\w*|assessment|rehabilitation|behavior|
health)|building (?:damage|vulnerabilit\w*|collapse\w*|performance|stock|loss\w*|fragilit\w*)|damage (?:to|
of) (?:the |existing |reinforced concrete )?(?:buildings?|structures?|bridges?)|seismic performance of|
retrofitt\w*|building codes?|architect\w*|cultural heritage|damage detection|road network\w*|
reconstruction of (?:buildings?|the cit\w*)|transportation|traffic(?! light)|air pollution|nuclear (?:power|
accident\w*|disasters?)|radiocesium|radiocaesium|cesium|caesium|radioactiv\w*|radionuclide\w*|fisher\w*|
fish assemblage\w*|biodiversity|ecolog\w*|ecosystem\w*|genetic\w*|microbi\w*|vegetation|forest(?! observatory)\w*|
marine debris|agricultur\w*|cultivated|farmland\w*|tsunami (?:loads?|forces?|risk perception|drills?|memorial\w*|
debris|countermeasures?|preparedness)|(?:tsunami|earthquake) victims?|tourism|reconstruction after|
recovery and reconstruction|disaster risk reduction|socioeconomic|urban recovery|post disaster recovery
""",r'钢筋混凝土|框架结构|房屋震害|建筑震害|建筑结构|桥梁抗震|震后重建|抗震设计|生态恢复|森林|农田|农业|放射性|核事故|原子力')
CORE=pattern(r"""
observed intensity|macroseismic\w*|seismic parameters?|earthquake intensity|intensity data|tomograph\w*|
seismicity|geological and geotechnical|earthquake source\w*|tsunami sources?|
model\w* (?:of )?(?:the )?sources? of .{0,68}tsunami|tsunami sediment transport|ground (?:shaking|motion\w*|
deformation|acceleration)|site (?:response|amplification|effects?)|strong motion|liquefaction|surface fault\w*|
crustal|source (?:parameters?|model\w*|inversion\w*|process\w*)|fault (?:slip|rupture|geometry|displacement)|
slip distribution|seismic wave\w*|seismogram\w*|seismic intensity|waveform inversion|teleseismic|moment tensor\w*|
focal mechanism\w*|co ?seismic (?:deformation|slip|displacement|uplift)|tsunami (?:source\w*|generation|inversion|
run ?up|waveform\w*|propagation|deposits?|inundation)|landslide inventory|surface rupture|rupture (?:process|
dynamics|propagation|directivity)|back ?projection\w*
""",r'地震动|地震動|地表破裂|地震波|震源机制|震源反演|反投影|场地效应|同震形变|同震位移|海啸源|液化|滑坡编录')
BASIC=pattern(r'earthquakes?|megaquakes?|quakes?|temblors?|seism\w*|earth ?shocks?|depre\w*|terremot\w*|gempa|sism\w*|doublets?|main shocks?|tremors?|volcan\w*',r'地震|强震|主震|震害|巨震|震例|大震|震区|震后|震前|震旦')
TECH={'NISAR','InSAR','GNSS','GPS','SWOT','DART','MAI','POT','OBP','Tide gauge','W-phase','HypoDD','Back-projection','Finite fault','Multi-point source','Tsunami inversion','Waveform inversion','EGF','OBS','DAS'}

@lru_cache(maxsize=8192)
def venue_class(name):
    s=norm(name)
    if VENUE.search(s):return 'earth'
    if CLINICAL.search(s):return 'health'
    if SOCIETY.search(s):return 'social'
    return ''

def reason(p):
    return classify(p.get('title',''),p.get('journal',''),p.get('kind',''),
                    tuple(sorted(TECH.intersection(p.get('terms',())))),
                    tuple(p.get('sources',())) if p.get('kind')=='report' else ())

def verify(records):
    for p in records:
        if why:=reason(p):
            raise ValueError(f'Check Earth-science scope ({why}) for {p["id"]}')

@lru_cache(maxsize=64000)
def classify(title,venue,kind,terms,sources):
    """Empty = positive evidence. A hold does not imply a retraction."""
    text=norm(title)
    journal=venue_class(venue)
    human=re.sub(r'\b(?:structural health monitoring|topographic depression|power depression|epidemic type aftershock\w*|stability diagnosis|neuro fuzzy|seismic depression)\b',' ',text)
    if journal=='health' or CLINICAL.search(human):return 'health'
    if SOCIETY.search(text) or journal=='social':
        if not (CORE.search(text) and re.search(
                r'macroseism|intensit(?:y data|y survey)|at (?:a |the )?(?:hospital|school)|hospital (?:site|station)|'
                r'geological and geotechnical|inequality constrained|source\w* of .{0,52}tsunami|using (?:videos|observations|records) from social media|'
                r'fault slip|slip distribution|rupture process|intensity map|damage statistics to derive|烈度调查|震源反演',text)):
            return 'social'
        # An intensity questionnaire or a seismogram at a hospital measures
        # shaking. Casualty, care, evacuation and perception models do not.
        if re.search(r'casualt|fatalit|death|mortal|psych|victim|survivor|social vulnerability|medical|econom|evacua|risk perception|well being|injur|救灾|伤亡|经济|心理',text):return 'social'
    if APPLIED.search(text) and not CORE.search(text):return 'application'
    if PHYSICS.search(text):return ''
    if journal=='earth' and len(text)>15:return ''
    if BASIC.search(text) and terms:return ''
    if kind=='report' and set(sources)&{'USGS Publications Warehouse','中国地震局地球物理研究所'}:return ''
    return 'unconfirmed'
