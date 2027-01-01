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
    # Strip indentation, not a literal space in nested alternatives such as
    # "(?:vertical |surface )?displacement" or "(?:the |two )?earthquakes".
    words=''.join(line.strip() for line in terms.splitlines())
    return re.compile(r'(?<![a-z])(?:'+words+r')(?![a-z])'+(r'|(?:'+asia+r')' if asia else ''))

# An explicit list of unavailable inputs is not evidence for a method.
# Stop at clause boundaries. "No slip was observed in GNSS data" is a
# negative result, not an absence of observations.
_INPUT=r'(?:high[- ]rate |dense |local |near[- ]field |raw |seismic |direct |continuous |recorded |actual |observed |original )*(?:[cg]?gps|gnss|d?insar|sar|geodetic (?:data|observations?|measurements?)|nisar|dart|swot|wave[- ]?forms?|seismograms?|accelerograms?|strong[- ]motion (?:records?|data)|tide[- ]gauge(?:s| observations?)?|(?:event |station )?(?:ids?|identifiers?|coordinates?|timestamps?|labels?|catalogues?|metadata))\b(?: (?:data|observations?|images?|records?|measurements?|series|time series|information|coverage|stations?))?'
_INPUT+=r'(?!\s+(?:anomal(?:y|ies)|variation|offset|signal|displacement|difference|change|trend)s?\b)'
_INPUT_LIST=_INPUT+r'(?:\s*(?:,\s*(?:(?:and|or)\s+)?|\b(?:and|or|nor)\s+)'+_INPUT+r'){0,9}'
_NO_INPUT=re.compile(
    r'\b(?:lack(?:s|ed|ing)?(?: of)?|absence of|in the absence of|without(?: using)?|(?:do|did|does|can) not (?:use|contain|include|provide|have)|'
    r'no(?: available)?|neither) (?:any |the (?:use of )?)?'+_INPUT_LIST+
    r'|\b'+_INPUT_LIST+r' (?:are|is|were|was) (?:not (?:available|used|provided|included|considered)|unavailable|absent|missing)\b',
    re.I)
_CN_INPUT=r'(?:直接|近场|近断层|实测|高频|原始|连续|本地|区域)*(?:地震波形|地震记录|加速度记录|强震记录|测震波形|波形|大地测量|雷达干涉|卫星定位|验潮站|震相|地震台站|[cg]?gps|gnss|d?insar|sar|swot|dart|nisar)(?:数据|资料|观测值|观测|记录|图像|时序)?'
_NO_CN_INPUT=re.compile(r'(?:没有(?:采用|使用|提供|收录|包含)?|未(?:采用|使用|提供|收录|包含|利用|引入)|缺少|缺乏|不(?:含|包含|使用|需要|依赖|借助))\s*'+_CN_INPUT+r'(?:\s*[、和或及]\s*'+_CN_INPUT+r'){0,8}',re.I)
_TRIGGER=re.compile(r'\b(?:lack(?:s|ed|ing)?|without|absence|no|neither|unavailable|absent|missing|not)\b|没有|未|缺|不',re.I)

def positive_methods(value):
    """For method and topic matching only. Never change source or display text."""
    if not value or not _TRIGGER.search(value):return value or ''
    return _NO_CN_INPUT.sub(' ',_NO_INPUT.sub(' ',value))

# The adjective alone often identifies a past event, not the target process.
# Preserve explicit work on tsunamigenic slip, potential and tsunami observations.
_BACKGROUND_TSUNAMI=re.compile(
    r'\btsunamigenic(?=\s+(?:(?:great|large|historic|major|destructive|past|thrust|megathrust|seismic|'
    r'tohoku|east|japan|\d{4})\s+){0,6}(?:earthquakes?|events?|hazards?)\b)'
    r'|\b(?:many|some) of which (?:were|are) tsunamigenic\b',re.I)

def topic_abstract(s):
    return _BACKGROUND_TSUNAMI.sub(' ',positive_methods(s))

CLINICAL=pattern(r"""
pneumoni\w*|pulmonary|hypothermi\w*|enterocolitis|inhalation of|ha?emorrhag\w*|ulcers?|gastroenterolog\w*|digestive (?:disease\w*|disorders?)|endoscop\w*|urolog\w*|
thromb\w*|cerebr\w*|vascular|stroke (?:patients?|incidence)|drowning|forensic (?:protocols?|identification)|
human remains|asphyxia|asthma|immune response|leukemia|coronary|hepat\w+|cholester\w*|ophthalm\w*|pregnan\w*|cureus|cardiology|ha?emodialysis|sepsis|
medic(?:ine|al|ines|ina|o|alization)|biomed\w*|medec\w*|sante|saude|salud|saglik\w*|hastane\w*|hemsire\w*|
saglikci\w*|psik\w*|terapi\w*|sagligi|yaralan\w*|traum\w*|posttraum\w*|health(?:care|y)?|caregiv\w*|health care|
nurs\w*|midwi\w*|psych\w*|psychiatr\w*|neuro(?! fuzzy)\w*|psychosocial|psikososyal|dental|dentist\w*|therap\w*|
psychi\w*|clinical|rehabilitation of survivors|primary care|care prevention|respiratory|postoperative|
traumatolog\w*|care of|diabet\w*|glucose|immuniz\w*|antibiotic\w*|infectious\w*|materni\w*|pathogen\w*|sagligi|
treatment outcome\w*|public sanitation|self reported|opthalm\w*|maternity|healthcare workers?|midwives|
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
adolescen\w*|youths?|elderly|older adults?|aged people|cogniti\w*|emergency room|treatment of patients|symptoms?|
diagnos(?:is|es|tic)|psycho\w*|lancet|j ?med|bmj|pediatrics|psychiatry|orthotics|kinesiology|oncolog\w*|
patholog\w*|hygiene|immunolog\w*|anaesth\w*|anesth\w*|physiotherap\w*|dermatolog\w*|drug\w*|gynecol\w*|gynaecol\w*
""",r'人死亡|人员死亡|震亡|死亡人数|死亡率|致死性|溺亡|疫情防控|死傷者|死者数|医护|医务|临床|心身健康|睡眠质量|心理学|医学|医療|医疗|医药|卫生|衛生|医院|病院|救治|患者|生理健康|心理|疾病|流行病|疫苗|创伤|骨科|护理|伤员|幸存者|看護|精神保健|精神健康|精神障碍|学生|児童|小児|儿童|青少年|患儿|診療|手術|受伤|伤病|妊娠|高齢者|抑郁|焦虑|康复治疗|传染病|慢性病|公共健康')
SOCIETY=pattern(r"""
disaster subcultures?|disaster (?:volunteering|governance|education)|(?:societal|community|household) (?:recovery|resilience)|
(?:measuring|assessing|evaluating) (?:community |urban )?tsunami resilience|individual seismic risk|risk perception among|
catastrophe bond\w*|bond pricing|fire occurrence|poetic responses?|literary|living among the rubble|
embass(?:y|ies)|disablement|institutional (?:change|responses?)|post conflict|planificacion territorial|
centros urbanos|depression symptoms?|natural disasters vulnerability|crisis analysis of an ineffective|
human risks?|risks? to humans?|fiction|reconstruction of tsunami affected areas|communicating aftershock\w*|
information needs?|life safety|relief workers?|social assistance|teaching materials?|affected populations?|
safety planning|self help|mutual assistance|gestion de desastres|perdidas de vidas|cultural heritage|
mobile (?:phone )?signall?ing|mobile phone locat\w*|participatory planning|post earthquake community|
casualt\w*|people (?:loss|trapped|living|affected)|older people|human exposure|exposure population|
population distribution|displaced population\w*|public response|protective action|community response|
(?:community|public) (?:engagement|development|empowerment)|local community|safety of people|
tsunami ready|tsunami (?:preparedness|awareness)|post disaster reconstruction|reconstruction following|
export (?:changes|losses)|emergency (?:responses?|recovery|provisions|supply)|survival strategies|
food (?:production|supply)|access to food|provision of meals|lessons on resilience|resilience (?:society|and sustainability)|
observations on resilience|public engagement|disaster (?:risk communication|preparedness|education)|
communication (?:strategy|of aftershock)|science communication|geoscience communication|appropriate messaging|
civil protection|polit\w+ (?:parties|discourse)|politik\w*|sobrevivencia|comunidad pesquera|penanggulangan bencana|
human security|boundary organization|social(?:ly)?|socio\w+|societal|econom\w*|economic\w*|income\w*|poverty|inequalit\w*(?![a-z]| constrained|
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
""",r'损失评估|经济损失|应急物资|人员被困|信息传播|灾后安置|防災教育|震災関連死|灾情舆论|地方政府|社会|社會|经济|経済|震后重建|灾后重建|灾后恢复|復興|避難|避难|应急管理|应急救援|应急响应|救灾|救援|灾区群众|舆情|輿情|微博|谣言|救助|教育|学校|高校|民族文化|居民|家庭|被災者|灾民|灾后安置|仮設住宅|市民意識|问卷调查|アンケート|人员伤亡|人口流动|保险|旅游|媒体|報道|新闻|防災意識|物资调度')
# Strong evidence that the title concerns observations or a physical Earth process.
PHYSICS=pattern(r"""
shear waves?|shear wave (?:velocit\w*|splitting)|subsurface structure|(?:vs ?30|k(?:ik)? net)|
coda q|seismogeodes\w*|seismo anomal\w*|seismic puls\w*|seismic synthesis|seismic evidence|repeating earthquakes?|
strong shaking warning|directivity (?:effects?|pulses?|evidence)|acceleration response spectra|response spectra of (?:the )?\d{4}|
response spectral ordinates|nonlinear(?:ity| soil behavior) (?:amplification|at)|subsurface ground|
surface displacements?|interferograms?|ground displacements?|gravity signals?|land level changes?|
moment rate|time variable gravity|gravity observations?|geoid changes?|pre p gravity|microplate motion|
(?:borehole )?strain (?:observation\w*|anomal\w*|data|fields?)|fracture zones?|stress tensor\w*|
d[yi]ke (?:propagation|emplacement|intrusions?)|subduction earthquakes?|oceanic transform fault\w*|
(?:seismic |earthquake )?rupture (?:surface model|characteristics)|intermediate depth earthquakes?|
geophysical imaging|soil failure mechanism|soil amplification|aquifer (?:permeability|properties)|
magnetograms?|magnetic (?:basement|anomal\w*|signals?|field variations?)|electromagnetic (?:waves?|emissions?|fields?)|
electric field (?:disturbances?|anomal\w*)|anomalous radio propagation|ulf magnetic fields?|slip (?:rate|deficit)|
quake source|triggering of (?:very )?(?:shallow |deep )?earthquakes?|rock stresses?|deformation due to|earthquake hazard|seismic arrays?|dense array data|earthquake source|earthquake geology|thermal anomal\w*|thermal remote sensing|earthquake anomal\w*|
earthquake magnitude|magnitude prediction|tec data|electron density|tec anomal\w*|thermo mineral springs?|vlf radio waves?|ulf waves?|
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
first arrival|intra plate|tremor\w*|dike intrusion\w*|earthquake (?:clustering|preparatory|sequences?|swarms?|doublets?|physics|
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
""",r'震源|地震波|波形|震相|地震动|強震動|强震动|强震记录|岩脉侵入|断层位错|震级|烈度|发震构造|余震|餘震|前震|震群|地震序列|震中定位|地震定位|地震平静|地震活动|地震学|地震机制|地震成因|地震作用机制|地震预警|地震危险性|地震观测|地震台|地震监测|地震预测|地震前兆|地震参数|地震目录|破裂|断层|断層|断裂|形变|形變|地殻変動|同震|震后变形|地表位移|地表变形|变形场|干涉测量|卫星测高|重力|应力|应变|大地测量|地球物理|地质|地質|构造|地壳|地幔|地磁|地电|滑移|剪切|俯冲|反投影|地下水|流体|波速|滑坡|崩塌|液化|泥石流|海啸|津波|海底|海岸隆起|电离层|场地效应|场地反应|地盘|地盤|地震動|津波高|観測記録|火山')
VENUE=pattern(r"""
geophysic\w*|seismolog\w*|seismica|earthquake science|earthquakes in northern eurasia|tecton\w*|lithosphere|
geologi\w*|geology|geodes\w*|geodetic\w*|geomatics|earth planets and space|solid earth|earth and space science|
earth and planetary science letters|earthquake research advances|earthquake research communications|
earthquake research in china|seismic record|geosci\w*|geosphere|geochemistry|geodynamic\w*|geomorphol\w*|
geotechn\w*|geohazard\w*|earth surface|seismotectonic\w*|seismic exploration|earthquake prediction|geofisica|
sismologia|seismometer|tsunami science|landslides|remote sensing of environment|acta seismologica|
bulletin of volcanology|geophysical journal|geofizika
""",r'地震|地球物理|地质|地質|地球科学|测绘|大地测量|水文地质|大地构造|地壳|地球信息|地理空间|地学前缘|測地学')
OCEAN_WORD=pattern(r'tsunamis?|tsunamigen\w*|meteotsunam\w*',r'海啸|海嘯|津波')
OCEAN_PHYSICS=pattern(r"""
oscillations?|time histories|monitoring|moving image analysis|behavior of .{0,52}tsunami|tsunami obserbed|
tsunami analysis|tsunami disaster survey|coastal survey|gelombang tsunami|flood limit|marine inundation|
landward extent|tsunami field (?:measurement\w*|assessment|campaign)|research on tsunami hazards|boulders?|sloshing|flooding|overtopping|overflows?|scouring|transported by|turbidity|dissipation|
tsunami (?:behavio\w*|events?|intensit\w*|characteristics?|signals?|warning systems?|data|estimates?|surveys?)|
(?:impact|imprints?) (?:of )?.{0,30}(?:tsunami|tsunamis) on coastal (?:geomorphology|morphology)|sedimentary|
flood depths?|flow directions?|coastal (?:flooding|geomorphology|morphology)|field reconnaissance|
magnitude|hydrograph\w*|earthquake induced tsunami|far field tsunami|levels? of inundation|
after the passage|ocean currents?|maremoto|tsunami (?:genesis|magnitudes?)|induced tsunami|
shoreline\w*|beach (?:morphology|recovery)|coastal recovery|time series|comcot|hydrogeology|tidal\w*|flow\w*|
hazard maps?|recurrence|uplift\w*|subsiden\w*|coastal behavio\w*|coastal impacts?|coastal land cover|
retriev\w*|decay|electromagnet\w*|resonance|morfologi|geodinamicas|simulasyon\w*|
oxygen isotope\w*|debritic|stratigrap\w*|along dip|tsunami evidence|tsunami mechanisms?|tsunami distribution|
tsunami (?:alert|warning|scenario)\w*|field survey\w*|field tests?|post (?:event|tsunami) survey\w*|
historical tsunami\w*|numerical calculation|data assimilation|geo environmental|precise computation|
tsunamis? (?:in|along|on) (?:the )?(?:sea|atlantic|pacific|ocean|drake passage)|time delays?|flooded areas?|
time history|evolution of .{0,52}tsunami|seabed|river mouths?|river channels?|hydrostatic pressure|
surges?|source\w*|generation|generated|deposits?|deposit\w*|traces?|sands?|geologic\w*|geochem\w*|
propagat\w*|excitation|excited|observ\w*|wave\w*|amplitudes?|periods?|signal\w*|arrival\w*|
inundat\w*|run ?up\w*|run ?down\w*|flow\w*|bore\w*|water (?:depth|height|level|elevation)|stream\w*|
tidal\w*|tides?|gauge\w*|buoys?|radars?|sensors?|altimet\w*|detection|tide ?gauge\w*|sea levels?|
drawdown|seism\w*|near field|far field|gravity|directivity|satellit\w*|velocit\w*|heights?|depths?|timing|
travel times?|ruptur\w*|fault\w*|trench\w*|reconstruction of (?:the )?(?:[0-9]{4} )?(?:tsunami|flow)|
resonan\w*|current\w*|harmonics?|amplif\w*|hydraulic\w*|hydrodynami\w*|model\w*|simulation\w*|
simulat\w*|numerical\w*|invers\w*|model\w*|tomograph\w*|dispersion|scour|erosion|eroded|retreat|
geohazards?|varia\w*|characteri[sz]\w*|forecast\w*|predic\w*|earthquake magnitude|early warning|loading|
sea ?surface\w*|seabed|underwater|potential\w*|lake\w*|landslide\w*|water pressure|dynamics?|field (?:survey\w*|work|observation\w*|measurement\w*|investigation\w*)|
measurements?|record\w*|spectr\w*|morpholog\w*|topograph\w*|submarine|mechanism\w*|buoy\w*|bottom pressure|
ocean bottom|triggered|source time|friction|refraction|refracted|reflection|reflected|scattering|
bathymetr\w*|palaeo\w*|paleo\w*|probabilistic tsunami hazard|tsunami hazard (?:assessment|mapping|maps?|model\w*|analysis)|
analisis potensi|pemodelan|simulasi|penjalaran|altura|fuente|inundacion|propagacion|origine
""",r'海啸源|反演|波形|海啸波|海啸高度|海啸力|海啸场|爬高|海啸规模|海啸成因|模拟|海啸預警|预警|震源|传播|海啸灾害调查|潮位|震央|地形|波高|海底|沉积|堆積|伝播|浸水|浸没|淹没|分布|観測|观测|実測|調査|再現|波源|痕跡|遡上|伝搬|数値計算|シミュレーション|到達|津波高|波動|流速|流況|浸水|発生|津波調査|波形記録')
BACKGROUND=pattern(r"""
antakya kent kimligi|teaching through|assessment of disaster loss\w*|disaster losses|impact amongst the poor|
land use decision making|community participation|assist communities|justification for recovery|anomalous stock|
campus safety|tarimsal uretim\w*|industrial parks?|industrial losses|recovery of gathering spaces|travel disruptions?|
residential dislocation|population exposure|post traumatic stress|city identity|tsunami (?:relief|awareness|education)|
nuclear accidents?|radioactive substances?|manga style|debr\w* removal|tsunami (?:fire|fragility)|
terremoto y tsunami.{0,55}recuperacion|arts?(?: and culture)? festivals?|poetry|justice in recovery|deit(?:y|ies)|shrines?|human waste|evakuasi|evacuacion|subculture|stock (?:\w+ ){0,3}returns?|bond yields?|perceived restoration|industrial sectors?|creative destruction|
rebuild\w*|restoration (?:activity|project\w*)|residential buyout|real estate|temporary restoration|reconstruction projects?|
resilienc\w* (?:des transports|comunitaria)|dinamicas de resiliencia|reconstrucao|adaptive capacity of communit\w*|
resilient communit\w*|drift of bodies|the dead(?! sea)|mass fatalities|burials?|safety from tsunamis?|economic recovery|
resident\w* (?:responses?|safety|behavior\w*)|disaster risk management|initial recovery follow\w*|rehabilitation planning|
reconstruction of communit\w*|post tsunami reconstruction|relocation of residents|oil price\w*|insurance claims?|
facility (?:placement|allocation)|placement of facilities|institutional capacity|real estate|post crisis|
land use planning|emergency plans?|local communities|community (?:participation|perception|capacity)|religio\w*|
counselling|distribution of emergency|evacuat\w*|income distribution|data protection|disaster reconstruction
""",r'人流分析|手机位置数据|手机信令|人口热力|安居富民|人口.{0,6}房屋数据|动态人口数据|人口密度|灾害损失|灾害经济|网络舆论|受灾人口|伤亡预测|民众疏散|死者|灾区恢复|产业恢复|灾后重建|災害復旧|復旧事業|復興|災害廃棄物|応急対応|地域住民|生活再建|避難者|避難所')

ECOLOGY=pattern(r"""
eelgrass|pine trees?|bacterial communit\w*|sewage|sea urchin\w*|algal blooms?|resting cysts?|kelp beds?|zostera|gillnets?|ghost fishing|snow crabs?|reproductive status|
avicultur\w*|avifauna|genomic\w*|metagenom\w*|soil bacter\w*|microbiome\w*|plankton|chum salmon|microbes?|
macroinvertebrate\w*|invertebrat\w*|phytoplankton|zooplankton|copepods?|macrobenth\w*|mollusc\w*|
seagrass\w*|plant community|fish (?:community|assemblage\w*|abundance|population\w*)|habitat\w*|marine organisms?|
benthic (?:communities|community|fauna|macrofauna|assemblage\w*|organisms?)|biotic resilience|plecoglossus|
phenotypes?|genotypes?|macaques?|polychaeta|gastropod\w*|caenogastropoda|genetic diversity
""",r'浮游生物|底栖生物|物种多样性|鱼类群落')
APPLIED=pattern(r"""
detection of collapsed buildings?|satellite based damage mapping|column flexur\w*|
damage (?:assessment|analysis) (?:in|of) (?:the )?[\w ]{1,35} area due to tsunami|
structures? (?:carried|overturned)|buildings? overturned|fragility assessment of buildings?|building group destruction|
marine vessels?|ship behavio\w*|ignitions?|tsunami induced fire\w*|coal carrier|industrial parks?|
seismically isolated building\w*|electric power systems?|vulnerability (?:assessment )?of buildings?|building damage assessment|
seismic analysis of damaged buildings?|rapid damage assessment|post earthquake damage assessment|
seismic response of (?:frame|concrete)|critical infrastructure impacts?|confucian temple|ship handling|moored (?:vlcc|vessels?|model ship)|earthquake resistant architecture|seismic resilience|debris management|fires following|pipe damage|damage in (?:an |a )?(?:residential|urban)|seismic response of structures|
seismic damage and analysis|various structures|performance of residential|effectiveness of an elevated road|
structural evaluation|bell towers?|earth dams?|high rise residential|fragility functions?|introduction to the special section|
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
retrofitt\w*|building codes?|architectural (?:design|heritage)|cultural heritage|damage detection|road network\w*|
reconstruction of (?:buildings?|the cit\w*)|transportation|traffic(?! light)|air pollution|nuclear (?:power|
accident\w*|disasters?)|radiocesium|radiocaesium|cesium|caesium|radioactiv\w*|radionuclide\w*|fisher\w*|
fish assemblage\w*|biodiversity|ecolog\w*|ecosystem\w*|genetic\w*|microbi\w*|vegetation|forest(?! observatory)\w*|
marine debris|agricultur\w*|cultivated|farmland\w*|tsunami (?:loads?|forces?|risk perception|drills?|memorial\w*|
debris|countermeasures?|preparedness)|(?:tsunami|earthquake) victims?|tourism|reconstruction after|
recovery and reconstruction|disaster risk reduction|socioeconomic|urban recovery|post disaster recovery
""",r'钢筋混凝土|框架结构|房屋震害|建筑物表面损毁|建筑损失|房屋损坏|建筑震害|建筑结构|桥梁抗震|震后重建|抗震设计|生态恢复|森林|农田|农业|放射性|核事故|原子力')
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
    # "Philosophical", "school", "educational" here belong to publication names.
    # Still require a physical topic for journals with broad subject coverage.
    if s.startswith(('philosophical transactions of the royal society a ',
                     'proceedings of the international school of physics ',
                     'bulletin of kamchatka regional association educational scientific')):return ''
    if VENUE.search(s):return 'earth'
    if CLINICAL.search(s) or re.match(r'^jama(?: |$)',s):return 'health'
    if SOCIETY.search(s):return 'social'
    return ''

# A named measurement can be the only cue in a multidisciplinary title.
# Keep early exits for health, society and engineering; never infer an event.
OBSERVABLE=pattern(r"""
(?:stress buil[dt] ?up and drop|stress (?:transfer|redistribution)) .{0,82}earthquakes?|
(?:low|high) velocity layers? .{0,40}mantle transition zone|mantle transition zone .{0,46}(?:low|high) velocity layers?|
seismically induced ground effects?|(?:p|s|seismic) wave\w* .{0,42}(?:permeability|crustal strain)|
scattering attenuation .{0,78}seismic sequences?|(?:high frequency|spectral) earthquake magnitude\w*|
(?:main ?shock|after ?shock|fore ?shock) (?:nucleation|migration|density|triggering|rupture|sequences?|distributions?|decay|productivity|clustering|rates?)|
(?:earthquake|megathrust) (?:nucleation|growth|source process\w*|rupture|stress drops?)|
(?:multi ?fault (?:network|rupture)|seismological evidence) .{0,60}subduction interface|
(?:deep|tectonic|episodic) tremors?|tidal (?:triggering|modulation) of (?:tectonic )?tremor|
(?:faults?|fault zone) (?:stability|strength|gouge|reactivation|friction|rheology|slip|mechanics|motion|locking)|
(?:strain|slip) transients? .{0,60}(?:main ?shock|subduction|megathrust|faults?)|
seismogeodetic (?:unrest|observations?|measurements?|waveforms?|displacements?|inversions?)|
(?:after|following) (?:the )?(?:19|20)\d{2} .{0,36}earthquake.{0,40}(?:afterslip|viscoelastic\w*|transient viscosity)|
(?:transient viscosity|viscoelastic relaxation|postseismic deformation) .{0,68}earthquakes?|
(?:seismolog\w*|seismic) (?:data|sensing|observation\w*|waves?|and water wave sensing) .{0,44}(?:fiber optic\w*|transoceanic cables?|submarine cables?)|
(?:seismic (?:normal modes?|reflectors?)|shear wave splitting) .{0,52}(?:mantle|earth s (?:inner |outer )?core)|
(?:mantle|lithosphere|inner core) .{0,55}(?:seismic (?:normal modes?|reflectors?|data|tomography)|receiver functions?)|
(?:seismic|seismological) (?:evidence|imaging|constraints?) .{0,60}(?:asthenosphere|mantle|subduct\w* slab|plate boundar\w*)|
(?:rayleigh|love) waves? .{0,50}(?:ambient noise|crust\w*|lithospher\w*|upper mantle|dispersion|tomograph\w*)|
(?:crust\w*|lithospher\w*|upper mantle) .{0,42}(?:rayleigh|love) wave (?:dispersion|tomography)
""")

def reason(p):
    why=classify(p.get('title',''),p.get('journal',''),p.get('kind',''),
                 tuple(sorted(TECH.intersection(p.get('terms',())))),
                 tuple(p.get('sources',())) if p.get('kind')=='report' else ())
    if why=='unconfirmed' and p.get('kind')=='article' and 'J-STAGE' in p.get('sources',()):
        # An editor checked the figures or publisher abstract. A disaster title,
        # or a generated gloss, is never sufficient evidence by itself.
        from metadata import FIELD_REPORTS
        audit=FIELD_REPORTS.get(p.get('id'))
        if (audit and p.get('title')==audit['title'] and p.get('journal')==audit['journal']
                and p.get('date')==audit['published'] and audit.get('reference') and audit.get('observation')):
            return ''
    if why=='unconfirmed' and p.get('abstractAvailable'):
        evidence=set(p.get('scopeSignals',()))
        if len(evidence)>=2 and evidence<=ABSTRACT_SIGNALS.keys():return ''
    return why

def verify(records):
    for p in records:
        if why:=reason(p):
            raise ValueError(f'Check Earth-science scope ({why}) for {p["id"]}')

@lru_cache(maxsize=64000)
def classify(title,venue,kind,terms,sources):
    """Empty = positive evidence. A hold does not imply a retraction."""
    return discipline(norm(positive_methods(title)),venue,kind,terms,sources)

# These pairs cannot be classified by one word. ETAS uses epidemic terminology,
# structural geology uses "architecture", and station locations include schools.
AMBIGUOUS=re.compile(
    r'\b(?:structural health monitoring|topographic depression|power depression|epidemic type aftershock\w*|'
    r'stability diagnosis|neuro fuzzy|seismic depression|central business district|inequality constrained|'
    r'logistic regression|weighted voting|logistic model|random forest\w*|isolation forests?|'
    r'mineral (?:system )?fertility|earthquake anatomy|mineral systems?|treatment of (?:site effects|sks)|'
    r'diagnostic (?:tool|test|method) for (?:nonstationary )?(?:etas|seismic\w*)|'
    r'epidemiological (?:spatio temporal )?aftershock\w*|epidemic type|(?:geologic|geological) architecture)\b')

MEASURED=pattern(r"""
correspondence of strong ground motions? and damage|evaluation of (?:strong )?ground motions? and seismic performance|tsunami wave propagation|
(?:deformation analysis|land level changes) .{0,96}(?:gps data|leveling gps)|assess ground displacements?|
rupture characteristics (?:and|of)|
fault slip|slip distributions?|rupture process\w*|ground motion (?:parameters?|records?|characteristics|simulation\w*)|co ?seismic(?: surface)? (?:deformation|displacements?)|seismic intensity|intensity maps?|seismometer\w*|
macroseismic\w*|landslide (?:detection|hazard|mapping|susceptibility|inventory)|ground deformation|
seismicity parameters?|soil liquefaction|seismic array\w*|source inversion\w*|tsunami sources?|mems accelerometer\w*
""",r'烈度调查|烈度分布|烈度反演|地震烈度估计|地震观测台站|反演同震形变|震源反演')
OUTCOMES=pattern(r"""
casualt\w*|fatalit\w*|deaths?|mortality|injur\w*|victims?|survivors?|social vulnerability|
evacuat\w*|public opinion|risk perception|well being|students?|education\w*|socioeconomic\w*|economic\w*|
population displacement|mental health|politic\w*|econom\w*|insurance|markets?|demographic\w*|livelihoods?
""",r'救灾|伤亡|致死|心理|经济|人群|经济损失|保险')

# Methods can overlap with Earth science (GPS phone traces and liquefaction
# maps, for example). A named non-physical outcome wins over the instrument.
EXPOSURE=pattern(r'lethality levels?|(?:drifting|floating) castaways?|impact (?:to|on) the human body|indoor radon|(?:human |public )?health risks?|risks? to humans?|health effects?',r'室内氡|健康风险|致死率|死亡人数')
LAND_USE=pattern(r"""
sewer tracer|anomalous fish catch|evolution of stickleback|demersal fish\w*|
land suitability (?:of|for) agricultur\w*|agricultur\w* land suitability|urban stream communit\w*|
(?:aquatic|microb\w*|freshwater) communit\w*|microbiomes?
""",r'农用地适宜性|农业用地适宜性|种植适宜性|微生物群落')
# A hazard used as a load case is not necessarily the measured response.
# These phrases describe the outcome itself, not a venue or a technique.
BUILT_TARGET=pattern(r"""
(?:research engagement|research coordination) after disasters?|managed retreat and structural protection|
dynamic emergency assessment of earthquake disaster|failure of engineering structures|
(?:measured |kinematic |seismic |structur\w* )?response (?:analysis )?of (?:a |the )?(?:instrumented |gravity retaining |six story |multi story |high rise )?(?:buildings?|walls?)|
(?:dynamic characteristics of|seismic resistance of) (?:tall |residential )?(?:houses?|buildings?)|
(?:seismic )?response of quay walls?|effects of ground failure on bridges?|buried pipeline damage|
(?:building (?:seismic )?damages? (?:detection|based on)|structural height amplification and damages?)|
damage assessment (?:for rapid response|by numerical modeling of .{0,48}sanctuary)|
resilience assessment of .{0,86}\b(?:tunnels?|bridges?)|
(?:damage|failure) mechanisms? (?:of|on) (?:the )?seawalls?|
loading experiments? on .{0,50}\bbreakwaters?|performance of hydraulic structures|
calcite precipitation for liquefaction mitigation|risk assessment for facilities|
archaeological evidence .{0,128}resilience and risk reduction|
seismic performance of (?:rc |reinforced concrete )?buildings? .{0,70}subjected to .{0,82}ground motion records?|
(?:residential |railway |building )fragility (?:curves?|functions?)(?: for (?:the )?structures?)?|
fragility (?:curves?|functions?) for (?:non residential|residential|masonry|commercial) buildings?|
characteristics of buildings? damage due to|building seismic design parameters?|
(?:post earthquake |construction and demolition )?(?:cdw|demolition waste) into .{0,48}(?:roads?|concrete)|
(?:tsunami )?vulnerability models? for (?:roads?|buildings?|infrastructure)|
vulnerability (?:assessment |analysis )?of (?:physical infrastructure|urban pipeline|(?:regional |rectorate )?buildings?)|
(?:network |pipeline |reservoir )vulnerability (?:assessment|based on)|
(?:macroseismic )?vulnerability classes for (?:retrofitted |strengthened )?(?:masonry )?buildings?|
vulnerability classes to (?:strengthened |ordinary |retrofitted |unreinforced )*masonry buildings?|
damage mechanism of (?:the )?(?:[a-z]+ ){0,2}bridge|bridge girder action force|
(?:breakwater protection against|recycling of building debris|treatment and effective utilization of debris)|
(?:piso blando|soft stor(?:e)?y failure|empirical vulnerability function development based on (?:the )?damage)|
hydropower infrastructure performance|urban damage level mapping|castle behavior under|
failover infrastructure control
""",r'建筑垃圾再生|供水管道脆弱性|桥梁加固方案|建筑物震害识别|房屋抗震能力评估|地震应急救援调度|建筑物易损性曲线|道路震损分级')
DIRECT_SIGNAL=pattern(r"""
source inversion|(?:tsunami|earthquake) (?:source|waveforms?|inversion|propagation)|fault slip|rupture process|
(?:recorded|measured|inverted) (?:ground motion|ground deformation|run up|inundation depth|landslide volume)|
co ?seismic (?:surface )?(?:displacement|deformation)|site response measurements|
pulse characterization|(?:near fault|long period|observed) ground motions?
""",r'震源反演|海啸反演|实测海啸波形|同震形变|场地反应实测')
STRUCTURE_ONLY=pattern(r"""
building archetypes? risks?|(?:risk|fragility) of (?:residential )?building archetypes?|
inelastic responses? of buildings?|water supply pipeline damage|loss analys(?:es|is) associated with the secondary effect|
urban surface disturbance|seismic design regulation and technical transfer|
(?:suitable )?storage areas? for .{0,30}(?:demolished|demolition|earthquake) wastes?|demolition waste management|
(?:levees?|embankments?) reinforced with steel sheet piles?|embankment reinforcement by steel sheet piles?|
chloride ingress into concrete|building rehabilitation|response of damaged buildings?|assessment of (?:post earthquake )?damaged buildings?|
(?:restoration|repair) methods? for (?:the )?houses?|sewer (?:system\w*|pipes?|buried pipes?)|
damage on water supply systems?|strengthening of buildings?|structural resistance of reinforced concrete|
fragility curves? for (?:tuned mass|bridge|building)\w*|yaw controlled nrel|emergency water supply|
damage and recovery function of thermal power plants?|backscattering characteristics of sar images in damaged buildings?|
damages? (?:to|of) houses and buildings|regional building damage assessment|
damage mechanism of (?:water|gas|sewer|oil) (?:buried )?pipes?
""",r'建筑原型(?:地震)?风险|非住宅建筑易损性|铁路(?:结构物)?(?:海啸)?易损性曲线|震后建筑垃圾|建筑废弃物堆放|受损房屋加固|住宅加固|桥梁加固|建筑加固|房屋修复|供水管网震害|砌体建筑性能')
# An instrument is not an outcome. Mapping damaged buildings with a radar
# image is different from deriving co-seismic displacement from interferograms.
DAMAGE_PRODUCT=pattern(r"""
seismic performance (?:assessment |evaluation )?of (?:the |an? )?(?:rc |reinforced concrete |steel |unreinforced |masonry |existing )*(?:buildings?|structures?)(?! affected by (?:moderate |severe )?liquefaction)|
(?:damage (?:to|of) (?:[a-z]+ )?water pipe bridges?|damage to road bridges induced by ground motion)|
(?:post earthquake |earthquake )?(?:building|housing stock|structural|infrastructure) (?:damage )?(?:assessment|classification|detection|mapping)|
(?:damaged|collapsed) buildings? (?:detection|assessment|mapping|classification)|
(?:block based |building level |parcel based |post earthquake |seismic )damage (?:assessment|mapping|classification)|
(?:sentinel 1|sar|satellite) (?:images?|data|imagery) for (?:earthquake )?damage assessment|
(?:gis based )?assessment of vulnerability to landslide hazards|
(?:vulnerability and tsunami risk|tsunami risk and vulnerability) .{0,110}(?:gis based|multi criteria) (?:assessment|analysis|mapping)|
(?:gis based|multi criteria) (?:assessment|analysis|mapping) of (?:coastal )?(?:tsunami risk and vulnerability|vulnerability and tsunami risk)|
(?:seismic|probabilistic) (?:analysis|assessment) of (?:a |the )?(?:steam generators?|base isolated npps?)(?: subjected to)?|
pra regarding seismic and tsunami events|protection from structural damage|earthquake resistant technologies|
(?:numerical )?back analysis of structures damaged|
(?:tsunami )?damage to (?:the )?(?:tide walls?|coastal dikes?)|(?:mechanisms? of )?coastal dike failure|
effects of irrigation and drainage|contaminated sludge|remediation project of .{0,80}landslide dammed lake
""",r'海啸风险与脆弱性(?:评估|制图)|建筑(?:物)?(?:震害|破坏|损伤)(?:分类|提取|识别|评估)|(?:钢筋混凝土|砌体|框架)结构抗震性能评估|无人机影像的震害识别|建筑物倒塌识别')
ENDPOINT=pattern(r"""
communication and use of (?:aftershock|earthquake) forecasts?|sismos a l ecole|
ranking (?:the )?seismic risk of (?:earthquake prone )?(?:communit\w*|settlements?|municipalities)|
vulnerability of (?:local )?(?:communities|residents|households)|settlement vulnerability|
(?:analysis of |earthquake )?daily staying patterns?|law enforcement|ethical challenges?|
post disaster inspections?|broadcasting tsunami warnings?|disaster subculture|public earthquake information|
(?:public|risk) judgments? of danger|response to (?:the )?(?:first )?public tsunami alert|
time series land use data|tata guna lahan|viirs nightlights to estimate (?:the )?impact|
night time lights and recovery assessment|relocation of (?:urban |rural )?settlements?|
observations of recovery \d+ months after|haitian literature|earthquake fiction|
(?:household|disaster|community|economic) recovery|disaster statistics database
""",r'震后安置|灾后安置|安置居民|社区脆弱性|社区易损性|灾后舆情|居民出行|社会脆弱性|重建政策')

# These are often perspectives on rebuilding, even in a geology journal.
# Retain them only when the source provides independent physical evidence.
MIXED=pattern(r"""
science for (?:earthquake|seismic|tsunami) risk reduction|
causes? and consequences? of (?:the |two |a |devastating |great |destructive |large |major |strong |[0-9]+ ){0,5}earthquakes?|
effects? and consequences? of (?:the )?earthquakes?
""",r'地震成因与社会影响|大地震的起因和后果')

# The presence of words like "aftershock", "near fault", "earthquake"
# or "tsunami" alone does not turn a structural or social outcome into a
# geophysical observation. Keep papers that measure the driving process.
ENGINEERING_OBJECT=pattern(r"""
damage prediction|(?:code based |3d )structural analysis|structural (?:response|damage|demand\w*|performanc\w*|dynamic\w*|vulnerabilit\w*|capacity|reliability|fragilit\w*)|
functional recovery|seismic (?:isolation|force resisting|control and|performance of|fragility|resistance of)|
fragility (?:curves?|analys\w*|assess\w*|estimat\w*|model\w*|functions?)|soil structure interaction|
(?:bridges?|tunnels?|buildings?|steel|railway|residential|structural|piping|seismic|masonry|concrete|infrastructure) (?:damage\w*|isolation|retrofit\w*|lifespan\w*|fragilit\w*|resilien\w*|demands?|loss(?:es)?|protection|safety|vulnerabilit\w*)|
(?:reinforced|precast|prestressed|steel|rc|isolated|multistory|braced|high rise|tall|wooden|masonry|concrete) (?:frame\w*|buildings?|structur\w*|bridges?|piers?|walls?|beams?|slabs?|concrete|connections?|moment resisting)|
(?:pile supported |pile |floating |container )?(?:wharves|wharf)|seismic isolat\w* (?:design|structure\w*)|
(?:story|storey) (?:steel|braced|rc|reinforced|building|timber)|(?:levees?|embankments?|pile foundations?) (?:body|reinforcement|failure|safety)|
drainage layers?|(?:mitigation|reduction) of liquefaction of|liquefaction in a river levee|
(?:bore|tsunami|tsunamis|wave|current) (?:loads?|loading|forces?|impact) (?:on|against) (?:the |an? )?(?:elastic |vertical |coastal |shoreline |elevated |slender |emerged |submerged )*(?:plates?|structures?|buildings?|tanks?|bridges?|walls?|cylinders?|girders?)
""",r'抗震设计|结构易损性|结构抗震|桥梁抗震|建筑物及诱因|房屋建筑和震害|生命线及重大工程震害|植被覆盖度动态变化|地震灾害快速评估与信息服务系统|震害应急专题图|防波堤の設計|建物の応答|構造物の耐震')
EARTH_OBSERVATION=pattern(r"""
(?:earthquake|seismic|tsunami) (?:source\w*|moment tensors?|ruptures?|waveforms?|propagation|directivity|origin\w*)|
(?:rupture|fault slip|slip rate) (?:velocity|model\w*|dynamics|distribut\w*|inversion|history|imaging)|
rupture directivity|seismic interferometry|teleseismic|site amplification|source parameters?|
ground motion (?:prediction (?:equation\w*|model\w*)|inversion)|dynamic rupture|fault geometr\w*|coseismic (?:displacement\w*|deformation)|
(?:seismic|tsunami|waveform|source|finite fault|geodetic) inversion|tsunami (?:velocities|travel times?|run ?up measurements?)|
(?:surface|coseismic|co seismic) ruptures?|(?:characterized|kinematic|finite|inverted|dynamic) fault models?|
(?:vertical|horizontal|broadband|strong|near fault|recorded|observed|far field) (?:ground|strong) motions?(?: and (?:buildings?|structural|geotechnical)| characteristics| recorded)|
(?:analys\w*|evaluation|characteristics|inversion|interpretation\w*|modelling|modeling|estimation|observations?) of (?:the )?(?:strong |recorded |observed |simulated |vertical )*ground motions?|
ground motions? (?:characteristics|records?|analysis|simulation|versus|measurements?|model\w*|directivity|parameters?|amplitude\w*|and structural response characteristics)|
ground (?:deformation|displacement)|subsurface displacement|site effects? (?:in|from|during|based)|sediment amplification|
evaluation of response spectra|source properties|strong motion amplitudes?|
tectonic blocks?|seismological factors? to earthquake induced tsunami|tsunami inundation (?:and|based|due|measurement\w*)|post event tsunami inundation|
surface fault ruptures?|site effects?|topographic amplification|geological bedrock variations?|soil behavior on|geological and geomorphological factors|
ground motions? (?:on|and vulnerability|rotations?|duration)|pulse like ground motions?|impulsive signals? produced by earthquakes?|
observations? on ground motions?|observed intensity|intensity assessment|seismic parameters and|strong motion records?|strong motion earthquake observations?|
extreme ground accelerations?|amplified ground motions?|ground failure and|liquefaction (?:and|during|induced (?:ground|building))|
(?:building|buildings|structure) affected by (?:moderate |severe )?liquefaction|finite fault simulation\w*|psinsar|tsunami inundation due
""",r'震源反演|破裂速度|同震位移|地震波形|海啸源|反投影|断层滑动分布')
HUMAN_ENDPOINT=pattern(r"""
population (?:heat map|exposure|and gdp)|exposure of (?:the )?(?:people|population)|(?:loss|losses|disaster risks?) of cities|
(?:people s|public) (?:consciousness|reaction\w*|views?|expectations?)|lethal levels?|disaster (?:literacy|storytelling|education)|
human (?:flow|walking|crowds?|behaviou?r) (?:in|during|states?)|emergency managers?|resilience concentration|
(?:socio technical|social technical) systems?|(?:community centered|community based) earthquake (?:science|preparedness)|
(?:urban|community|earthquake|society s) resilience|resilient societies|bringing science to citizens|
resilience loss|resilience improvement|exposure resilience and capacity|earthquake risk communication|
disaster risk of cities|schoolchildren|(?:tsunami|earthquake) disaster narratives?|humanitarian response
""",r'人口热力图|居民健康|灾民安置|应急救援物资|学生心理|防灾教育')
INTRODUCTION=pattern(r"""
guest editorials?|responses? to (?:the )?(?:discussion|comments?) of|reply of authors|introduction to (?:the )?(?:recently published|thematic collection|(?:\w+ )?special (?:issue|section))|
(?:mini |a )?special issue on|introduction to (?:historical and recent catastrophic tsunamis|global tsunami science|tsunami science|tsunamis in the (?:world|pacific)|(?:sixty|twenty five) years of modern tsunami science)
""",r'发刊词|発刊にあたって|刊行にあたって|号を記念して|特集号.{0,42}発刊')

# Several regional journals publish engineering design, emergency logistics
# and earthquake physics in the same issue. Match the study outcome. Ground
# motion, intensity from field data, and a physical runup or rupture remain in scope.
CN_INFRA=re.compile(r'(?:电力|供水|通信|交通|燃气|给排水|供电)系统(?:震害|抗震|恢复|脆弱性)|'
    r'建筑物.{0,8}(?:损伤|损毁|震害|信息提取|识别|抗震|破坏)|(?:倒塌|受损|损毁|破坏)建筑物|'
    r'民居.{0,15}(?:震害|点云|抗震)|建筑群震害|建筑震害|输电塔|隔震层|抗震加固|抗震设计|'
    r'韧性城市|房屋人口|(?:道路中断|承灾体)风险|震后应急避险|避险安置点|应急物资|乡村聚落|'
    r'地震灾情数据|群灾耦合关系及对策|交通系统震害|抗震韧性评估|灾害特征$|地震震害特征$|典型震害调查|地震预警信息发布|端口级业务|'
    r'预警数据处理系统现状|预警信息传播|预警信息接收|地震灾区建筑|数据处理系统的(?:设计|开发)|'
    r'基础设施|恢复重建|应急安置|伤亡人数|交通可达性|救援路径|应急指挥|应急演练|灾情评估|经济损失|民房震害')
CN_OTHER=re.compile(r'人员震害|人口公里|压埋人员|灾情|应急快速评估|应急处置|建筑物受灾|房屋建筑|'
    r'房屋震害|房屋抗震|震害差异|震后房屋|灾害区域等级|灾害中学到|深层搅拌法|供电系统|'
    r'斜拉桥|隧道结构|框剪结构|桥梁|桥墩|砌体|通信塔|通信模式|隔震结构|混凝土构件|'
    r'巷道结构|车站结构|减震性能|结构延性|地铁车站|煤矿采动建筑|结构消能|消能减震|控制策略|'
    r'设计地震动参数|基于抗震分析|水坝|拱坝|结构抗震|框架柱|隔震支座|塔线体系|'
    r'抗震能力|震后恢复|后台服务|预警信息发布平台|信息对象级分类|救援|地震谣言|应急救助|灾后救助')
CN_OBS=re.compile(r'同震位移|同震形变|震源(?:参数|机制|反演)|破裂过程|地震波传播|地震动记录|'
                  r'地震烈度|烈度(?:评定|调查|与震害|分布|反演)|地表破裂|加速度记录|断层滑动|海啸波形')
# These titles report an impact metric or the proceedings of a meeting.
# An earthquake date in them identifies the trigger, not a physical analysis.
IMPACT_ONLY=pattern(r"""
    (?:liquefaction induced |differential )?building settlements?|
    (?:shallow )?founded buildings?|settlement of (?:shallow |residential )?buildings?|
    (?:suspended sediment concentrations?|river sediment transport|river water turbidity)|
    spatial development of .{1,50} cit(?:y|ies)|
    earthquake (?:safety education|emergency communications?|relief distribution)
""")
MEETING_ONLY=pattern(r"""
    (?:speech|remarks|welcome address) (?:from|by|at|of)|
    (?:report on|summary of|highlights of) (?:the |a )?(?:\d{4} |annual |inaugural |international |national |second |first |third )*
    (?:academic (?:meeting|conference|forum)|convention|symposium|congress|annual meeting|establishment meeting)|
    opening (?:address|speech)|annual meeting of .{0,70} held on|(?:presidential|acceptance) speech
""",r'^(?:訂正[: ]|正誤表|会議報告|会议纪要|会议报道)')

# A radar image-formation kernel and stacking teleseismic waveforms can
# both be called back-projection. Require evidence of the physical target.
PROJECTION=pattern(r'back ?project(?:ions?|ing|ed)?',r'反投影|反向投影')
PROJECTION_SEISMIC=pattern(r"""
    \w*seism\w*|\w*quakes?|aftershocks?|foreshocks?|mainshocks?|tsunamis?|tremors?|
    ground motion\w*|fault\w*|(?:dynamic |surface |fast )?rupture\w*|(?:slow |fault )?slip|
    infrasound|infrasonic|mantle|lithosphere|p waves?|s waves?|ambient noise|epicent\w*|hypocent\w*|source time functions?
""",r'断层|地震|波形|震源|破裂|同震|余震|海啸|津波|断層')
PROJECTION_IMAGING=pattern(r"""
    \w*sar|gpr|synthetic aperture|radars?|sonars?|lidar|electromagnetic imaging|em inverse scattering|
    hyperspectral|multispectral|camera\w*|autofocus\w*|squint\w*|remote sensing images?|
    ionospheric radio tomography|pan ?sharpen\w*|orthorectification|satellite images?|ray tracing radar
""")
PROJECTION_SERIALS=frozenset((
    'IEEE Transactions on Geoscience and Remote Sensing','IEEE Geoscience and Remote Sensing Letters',
    'IEEE Journal of Selected Topics in Applied Earth Observations and Remote Sensing',
    'International Journal of Remote Sensing','Remote Sensing','GIScience & Remote Sensing',
))

def unrelated_projection(t,venue):
    if not PROJECTION.search(t) or PROJECTION_SEISMIC.search(t):return False
    return bool(PROJECTION_IMAGING.search(t) or venue in PROJECTION_SERIALS)

def discipline(text,venue,kind,terms,sources):
    if re.search(r'\b(?:bearing displacements?.{0,70}(?:highway )?bridges?|'
                 r'(?:seismic response|seismic analysis|dislocations?) of .{0,70}(?:concrete face(?:d)? rockfill dam|face slabs of the zipingpu)|'
                 r'face slabs of zipingpu concrete|earthquake damage on a reinforced concrete building)\b',text):
        return 'application'
    # A named earthquake can motivate a storage design without being studied.
    # Preserve observations of induced seismicity and fault mechanics.
    if (kind in ('article','conference','preprint') and
            re.search(r'\b(?:injection (?:schedule\w*|optimiza\w*|strateg\w*|scenario\w*)|optimi[sz]\w* (?:co ?2 |carbon dioxide )?injection)\b',text)
            and re.search(r'\b(?:co ?2|carbon dioxide|carbon sequestration)\b',text)
            and not re.search(r'\b(?:earthquakes?|seismicity|microseismic\w*|fault (?:slip|reactivation|rupture)|ground deformation|focal mechanisms?)\b',text)):
        return 'application'
    if kind=='article' and unrelated_projection(text,venue):return 'application'
    if kind=='article' and MEETING_ONLY.search(text):return 'editorial'
    if kind=='article' and IMPACT_ONLY.search(text) and not re.search(
            r'\b(?:fault rupture|coseismic displacement|ground deformation|residual strength|seismic source|paleoseismic|tsunami source)\w*\b',text):
        return 'application'
    if kind=='article' and not CN_OBS.search(text):
        if venue in ('地震研究','地球物理学进展','测绘学报') and (CN_INFRA.search(text) or CN_OTHER.search(text.replace(' ',''))):return 'application'
        if re.search(r'房屋人口|震后应急避险|避险安置点|乡村聚落|道路中断风险|救援路径|应急物资',text):return 'social'
    journal=venue_class(venue)
    tested=AMBIGUOUS.sub(' ',text)
    # 'law and' can mean a constitutive law, or traffic can provide the
    # seismic illumination. Keep any other social or engineering endpoint.
    tested=re.sub(r'\b(?:friction|frictional|constitutive|rate and state|power|scaling|attenuation|gutenberg richter|omori s?) laws?\b','physical relation',tested)
    if re.search(r'\b(?:seismic interferometry|ambient noise tomography|seismic velocity changes?)\b',text):
        tested=re.sub(r'\b(?:train|railway|road|vehicular) traffic\b','ambient noise',tested)
    # Earthquake modelling vocabulary and school names at instrument sites.
    tested=re.sub(r'\bfamilies of (?:dynamic |rupture |fault |slip |earthquake )?models\b','models',tested)
    if 'geophysical imaging' in text and 'liquefaction' in text:
        tested=re.sub(r'\b(?:boys|girls) high school\b','site',tested)
    if re.search(r'\b(?:rapid determination of (?:earthquake )?source parameters|seismic source inversion)\b|震源特征',text):
        tested=re.sub(r'\bemergency response\b|应急响应',' ',tested)
    if re.match(r'^(?:iag newsletter|ssa news and notes|conference announcements?|news and notes|'
                r'call for papers|issue information|special issue|introduction to (?:the )?(?:special|focus) (?:issue|section)|'
                r'introduction to .{1,80} special issue)\b|^(?:征稿启事|特刊征稿|新书介绍|编者按|编后记|征文通知)',text):return 'application'
    if ('alert level classification' in text and 'benchmark dataset' in text
            and not (CORE.search(text) or MEASURED.search(text))):return 'application'
    # A field survey conducted during lockdown can still document a tsunami.
    if 'field survey during covid' in text and journal=='earth':
        tested=re.sub(r'\bcovid\b|\bpandemic\b',' ',tested)
    # Qualified research on the rupture can discuss implications for services.
    if re.search(r'\b(?:earthquake rupture process|rupture propagation|source inversion)\b',text):
        tested=re.sub(r'\b(?:implications for public health|exposure of trauma systems)\b',' ',tested)
    # A survivor video may be the instrument for a flow measurement.
    if re.search(r'\btsunami (?:current |flow )?(?:velocity|speed|height|depth) measurements?\b',tested):
        tested=re.sub(r'\bsurvivor videos?\b','recordings',tested)
    # Evacuation of sediment describes a flux, unlike evacuation of people.
    tested=re.sub(r'\b(?:fluvial )?sediment evacuation\b','sediment transport',tested)
    if CLINICAL.search(tested) or EXPOSURE.search(tested):return 'health'
    if LAND_USE.search(tested):return 'application'
    if INTRODUCTION.search(tested) or re.search(
            r'\b(?:fragility curves of (?:masonry|concrete|rc|reinforced)|summary of the discussions during|earthquake emergency thematic map)\b',tested):
        return 'application'
    if HUMAN_ENDPOINT.search(tested) and not EARTH_OBSERVATION.search(tested):return 'social'
    if ENGINEERING_OBJECT.search(tested) and not (EARTH_OBSERVATION.search(tested) or MEASURED.search(tested)):return 'application'
    if ENDPOINT.search(tested):return 'social'
    if DAMAGE_PRODUCT.search(tested) and not (DIRECT_SIGNAL.search(text) or MEASURED.search(text)):
        # Revisit a mixed study if its abstract supplies independent evidence.
        return 'unconfirmed'
    if BUILT_TARGET.search(tested) and not DIRECT_SIGNAL.search(text):return 'application'
    if STRUCTURE_ONLY.search(tested) and not MEASURED.search(text):return 'application'
    if MIXED.search(tested) and not (MEASURED.search(text) or CORE.search(text)):return 'unconfirmed'
    if journal=='health' and not (MEASURED.search(text) and re.search(r'\b(?:d?insar|gnss|gps|nisar|mai)\b',text)):return 'health'
    if SOCIETY.search(tested) or journal=='social':
        if OUTCOMES.search(tested):return 'social'
        observed=MEASURED.search(text) and (
            journal=='social' and not SOCIETY.search(tested) or
            re.search(r'questionnaire|weibo|intensity map|at (?:a |the )?(?:hospital|school)|hospital (?:site|station)|'
                      r'using (?:videos|observations|records) from social media|volunteer hosts|schools?|'
                      r'fault slip|slip distribution|rupture process|烈度调查|烈度分布|烈度反演|地震烈度估计|震源反演',text))
        explicit=CORE.search(text) and re.search(
            r'geological and geotechnical|source\w* of .{0,52}tsunami|at (?:a |the )?(?:hospital|school)|'
            r'hospital (?:site|station)|macroseism|damage statistics to derive|烈度调查',text)
        if not (observed or explicit):return 'social'
    if ECOLOGY.search(tested) and not re.search(r'seafloor sediment|sediment transport|tsunami deposits?',text):return 'application'
    if APPLIED.search(tested) and not (CORE.search(text) or MEASURED.search(text) or
            re.search(r'research on tsunami hazards|aftershock occurrence model|high frequency earthquake magnitude',text)):return 'application'
    if BACKGROUND.search(tested) and not (CORE.search(text) or MEASURED.search(text) or 'aftershock occurrence model' in text):return 'social'
    # A generic tsunami mention is also common in unrelated disaster literature.
    # Look for a study of the wave, source, deposits or other Earth processes.
    if (OCEAN_WORD.search(text) and journal!='earth' and not terms and
        not (PHYSICS.search(OCEAN_WORD.sub(' ',text)) or OCEAN_PHYSICS.search(text))):
        return 'unconfirmed'
    if PHYSICS.search(text) or MEASURED.search(text) or OBSERVABLE.search(text):return ''
    if kind=='data' and re.search(r'\bearthquake(?:s| sequence)?\b',text) and re.search(
            r'\b(?:(?:in)?sar (?:data|observations|products)|gnss (?:position|time series))\b',text):
        return ''
    # Observable earthquake responses in multidisciplinary journals.
    if re.search(r'\b(?:earthquakes?|tohoku oki)\b',text) and re.search(
            r'\b(?:near surface softening|seismic velocity recovery|(?:new )?streams and springs|'
            r'magnitude and nucleation time|seismic nucleation|enhance permeability|'
            r'fluvial sediment (?:transport|evacuation)|hillslope memory|silent (?:and \w+ )?earthquakes?)\b',text):
        return ''
    if re.search(r'\b(?:velocity weakening and strengthening friction|slip pulses? drive frictional motion|'
                 r'frictional motion of dissimilar materials|frictional rupture fronts?)\b',text):return ''
    if re.search(r'\b(?:laboratory earthquakes?|earthquake (?:frequency|activity and injection|recurrence|statistics)|'
                 r'(?:big|great) earthquakes?|earthquakes? organiz\w* stress|rupture of frictional interfaces?|'
                 r'rock friction|(?:frictional slip|slip at frictional interfaces?)|seismic sliding|fault rheology|rock rupture|'
                 r'runaway ruptures? during reservoir operations?|forecasting the epicent\w*|earthquake (?:waveforms?|scaling)|(?:slow|aseismic) slip|'
                 r'seismically induced onshore surge deposit)\b',text):return ''
    if re.search(r'\bearthquakes?\b',text) and re.search(
            r'\b(?:strength profile of the crust|frequency (?:size|magnitude) distribution|magnitude frequency distribution)\b',text):
        return ''
    if journal=='earth' and len(text)>15:return ''
    if BASIC.search(text) and terms:return ''
    # Research briefings are not journal articles. The physics still needs
    # to be explicit in the source title; the publisher alone is not enough.
    if (kind=='report' and venue in ('Eos','Eos, Transactions American Geophysical Union','Temblor')
            and re.search(r'\bearthquakes?\b',text)
            and re.search(r'\b(?:ultra ?deep|deep focus|progressive sequence|rupture directivity|fault reactivation|stress triggering)\b',text)):return ''
    if kind=='report' and set(sources)&{'USGS Publications Warehouse','中国地震局地球物理研究所'}:return ''
    return 'unconfirmed'

# Only required for vague titles. Keep short labels, never a source abstract.
# Two distinct signals are needed. "Earthquake" and a location do not count.
ABSTRACT_SIGNALS={
    'labrock':pattern(r'laboratory rock fractur\w*|rock fracture experiments?|failure in porous rocks?|rock failure experiments?|laboratory earthquakes?'),
    'friction':pattern(r'(?:rate and state|fault|rock|velocity weakening|velocity dependent|rate strengthening|earthquake) friction|friction (?:law\w*|models?)|frictional sliding|stick slip|slip pulses?'),
    'rupture':pattern(r'finite fault|slip distribution\w*|slip deficit|fault slip|rupture (?:propagation|duration|directivity|velocity|speed|process|history|model\w*)|rupture length|surface ruptures?|back ?projection|seismic moment|source time function\w*',r'破裂过程|同震滑动|滑动分布|有限断层|地表破裂|反投影'),
    'fault':pattern(r'seismogenic (?:fault|structure)|fault (?:segments?|planes?|traces?|geometry|zone|system\w*|dips?)|subduction (?:interface|zone)|thrust fault\w*|strike slip faults?|splay fault\w*|megathrusts?|normal fault\w*',r'发震断层|断层几何|断裂带|断层面|俯冲带'),
    'mechanism':pattern(r'focal mechanism\w*|centroid depth|hypocent\w*|seismic source\w*|source parameter\w*|moment tensors?|aftershock (?:distribut\w*|location\w*|sequence\w*|zone)|earthquake relocation|hypodd|source inversion',r'震源机制|震源参数|余震分布|精定位|震源深度|震源反演'),
    'geodesy':pattern(r'[cs]?gps|gnss|[dp]?insar|nisar|differential interferometry|pixel offset\w*|geodetic (?:measurements?|data|inversion)|synthetic aperture radar|interferograms?|radar interferometry',r'雷达干涉|形变反演|大地测量'),
    'motion':pattern(r'ground deformation|co ?seismic (?:horizontal |surface |crustal |vertical )?(?:deformation|uplift|slip|displacement\w*|offset\w*|strain)|surface displacements?|crustal movement|horizontal displacement\w*|vertical displacement\w*|afterslip|post ?seismic deformation',r'地表位移|同震形变|同震位移|震后形变|垂向位移'),
    'wave':pattern(r'teleseismic\w*|waveform\w*|strong motion (?:records?|waveforms?|stations?|network\w*|data)|seismic (?:wave\w*|stations?|arrays?|records?|network\w*)|rayleigh waves?|seismic anisotropy|p waves?|s waves?|seismograms?|accelerograms?|accelerometer\w*',r'地震波|地震记录|强震记录|波形|地震台网'),
    'shaking':pattern(r'site amplification|peak ground (?:velocity|acceleration)|ground motion prediction|ground motion model\w*|macroseismic intensit\w*|basin effects?|spectral ratios?|seismic microzonation|soil liquefaction|microtremor\w*',r'地震动峰值|烈度分布|场地效应|砂土液化'),
    'tsunami':pattern(r'tsunami (?:source\w*|waveform\w*|inversion|run ?up|propagation|generation|height\w*|inundation|arrival\w*)|tsunamigenic|inundation distances?|tsunami current\w*|tsunami simulations?|tsunami amplitudes?|tsunami signal\w*|water elevations?|measured run ?up',r'海啸源|海啸波|海啸传播|海啸反演|海啸高度|津波波形|津波浸水|津波高|津波の伝播|波源域|遡上高|最大波高'),
    'ocean':pattern(r'tide stations?|wave gauge\w*|pressure gauge\w*|tide gauge\w*|dart (?:buoy\w*|station\w*|data)|ocean bottom pressure|swot (?:satellite|observations)|sea surface height\w*|bathymetr\w*|shallow water equations?|seafloor deformation',r'验潮站|潮位計|海面高度|波浪計|検潮所|海底圧力|海底压力|浅水方程|海底地形'),
    'stress':pattern(r'coulomb|stress drop\w*|stress transfer|stress field\w*|shear stress|fault friction|viscoelastic relaxation|effective normal stress|dynamic triggering|pore pressure|stresses driving megathrust earthquakes?',r'应力降|静态应力|库仑|应力场|应力传递'),
    'sequence':pattern(r'etas|gutenberg richter|earthquake clustering|seismicity rate\w*|foreshocks?|aftershock decay|microseismicity|microseismic monitoring|earthquake swarms?|magnitude of completeness|(?:earthquake|seismic|seismicity) catalog\w*|omori',r'地震序列|地震目录|余震衰减|震群|震前活动'),
    'geology':pattern(r'crustal structure|crustal thickness|decollement|fault scarp\w*|trenching|late quaternary|slip rates?|bedrock|rock avalanche\w*|landslide inventories|landslide inventory|seismic reflection\w*|active faults?|landslide susceptibility',r'地壳结构|古地震|活动断层|滑坡编录|地质调查')
}
NON_PHYSICAL=pattern(r"""
population exposure|socio spatial indicators?|building archetypes? risks?|
social vulnerabilities|vulnerability of our civilization|patients?|clinically|mental health|hospitals?|population based|participants?|respondents?|injured|quality of life|
post traumatic|posttraumatic|anxiety|depressive|depression symptoms?|vaccination|nurses?|psycholog\w*|fatalities|
mortality|business interruption|casualties|death toll|human losses|tourism|economic losses|households?|monetary losses|
evacuees?|evacuation|supply chain\w*|social media|housing|reinforced concrete|masonry buildings?|structural fragility|
building damage|bridge (?:damage|response|performance)|damaged buildings?|frame structures?|seismic design|structural response
""",r'心理|医护|调查对象|临床|人员伤亡|钢筋混凝土|建筑震害|社会经济')

def assess_abstract(p):
    """Attach recoverable evidence only on earthquake-linked records.
    A subject never advances the independent date/place proof."""
    if not p.get('_abstract'):return
    p.pop('scopeSignals',None)
    if reason(p)!='unconfirmed':return
    text=norm(positive_methods(p['_abstract'][:7500]))
    # A multidisciplinary study can compare real evacuation records with a
    # seismic catalogue and a wave model. Still require two physical signals.
    if re.search(r'(?:earthquake|seismic) catalog',text) and 'tsunami simulation' in text:
        if not re.search(r'evacuation (?:behavio\w*|choice\w*|decision\w*|planning|route\w*)',text):
            text=re.sub(r'\bevacuation\b',' ',text)
    if len(text)<50 or any(rule.search(text) for rule in
           (NON_PHYSICAL,ENDPOINT,LAND_USE,EXPOSURE,STRUCTURE_ONLY,BUILT_TARGET)):return
    keys=[k for k,matcher in ABSTRACT_SIGNALS.items() if matcher.search(text)]
    if len(keys)<2:return
    p['scopeSignals']=keys
    p['abstractAvailable']=True
