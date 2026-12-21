# -*- coding: utf-8 -*-
"""生成 W2 词单: 中频词 (CET-4 高频批以外的核心词)。

带词形变化动词只保留原形，排除 W1 与低频已用词。
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

TEXT = """
absorb abuse accept acceptance accidental accommodation accompany accusation neutral
acquire adequacy adjoining adjust adolescence adopt advance advertise advice affair
agenda agreement aid alarm alcohol allergy allow almost alternative amateur ambition
ample analyse announce annoy annual anticipate anxiety anyone apartment apologize
appear appliance apply appoint approve arrangement arrest arrive article artificial
ashamed ask asleep assemble assess asset assign assist assistant assume assure asthma
athlete atmosphere attach attack attend attention attract audience author automatic
autumn available awake award aware awareness awful
badly balance ban bandage bank bargain basic battery battle bear beat beautiful beauty
become behave belief belong bend benefit besides beyond bike birth blame blank
blossom board boil bold border bore borrow boss bottom bounce brave bread breakfast
breathe breed bridge bright brilliant broad broadcast broken brother brown brush
build bullet bunch burden burn burst bury bush business busy button
calm cancel candidate capital captain capture care career careful careless carry case
cash casual catch cause central century ceremony certain chain chair chance change
channel chapter cheap cheat check cheer chemical choose cheese chief child childish
choice circle circuit citizen city claim clean clear clever climb clinic close cloth
cloud coach coast coat code coffee coin cold collect college colour comfortable
command comment commercial common communicate community commute companion company
compare compete complain complaint complete complicated compose comprehensive
compromise computer concern condition conduct confidence confident confuse connect
connection conscious consider comfortable construct consult contact
contain contemporary content continent continue contract contrary control
conversation convert copy corner correct cost cough count country couple courage
course court cover crash crazy cream create creative credit crime criminal crisis
criticize crop crowd cruel culture cure custom customer cut cycle
daily damage dance danger dangerous dark darling data date dead deal dear death
debate debt decade decide decision decorate deep defeat defend defense degree delight
deliver democracy democratic demonstrate dense depend deposit depth design
desire desk despair dessert destination detail detect detective devote dialogue
difficulty dig digital dinner direct direction dirty disability disagree disappear
disappoint disaster discipline discount discover discuss disease disguise disgust
dislike dismiss display dispute distance distant divide doctor document dog
domestic doubt dozen drag drama draw dream dress drink drive drop drug dry due
dull dumb duty
eager ear early earn earthquake easily east easy eat economic education effect
effort either elderly elect electric electricity electronic element elsewhere
emergency emotional empty end enemy energy engineer enjoy enormous enough
ensure entertain enthusiasm entrance environment envy equal equipment era error
escape especially essay essential establish esteem evening event eventually evidence
everyday everything exact examine example excellent except exception excited exciting
excuse execute exercise exhibition exist exit expense expensive expert explain
explode export express expression extra extraordinary extreme
face fact factory fail fair faith fall false familiar famous fancy far farm fashion
fast fat fault favour fear feel fellow female fence festival fetch fever few field
fight figure file fill film final finally find fine finger finish fire firm fit fix
flag flash flat flight float flood floor flower fly fog fold follow food fool foolish
foot force foreign forest forget forgive form former fortune forward found freedom
freeze frequent fresh friend friendly frighten front fruit fuel fully fun funny
furniture further future
gain game garage garbage garden gather general generation generous gentle
geography gesture get giant gift girl give glad glance glass global go goal
gold golden good goodbye goods govern government gradually graduate grain
grand grandfather grandmother grass grateful great greed greet grey ground group
grow guard guess guest guide guilty gun
habit hair half hall hammer hand handle hang happen happy harbour hard hardly harm
hate head health hear heart heat heavy height hello help herb hero hide high hill
hire history hit hobby hold hole holiday home honest honour hope horizon horse
hospital hot hotel hour house hold hug huge human humour hundred hunger hungry hurt
husband hurry
ice idea if ill illness image imagine immediate immediately important impress
improvement income increase indeed independent index inform information injure
injury ink inner input inspire install instance instead instruction instrument
insurance intend interest interesting international internet interview introduce
invite iron island
job join joke journey joy judge juice jump jungle junior just justice justify
keen keep key kick kid kill kind king kiss kitchen knock know knowledge
lab labour lack lady lake land language large last late laugh launch law lawyer
lazy lead leader leaf league lean learn least leather leave lecture left leg
legal leisure lend length less lesson let letter level library lie life lift
light like likely limit line link lion lip liquid list listen little live lively
load local locate lock lonely long look loose lose loss loud love lovely low luck
lucky lunch lung
machine mad magazine magic mail main major make male man manage manner manufacture
many map mark market marriage marry mass master match material maths matter maybe
meal mean meaning measure meat medical medicine meet member memory mention menu
mercy mere merit message metal middle might mild mind mine minute mirror miss
mistake mix mobile model modern moment money month mood moon moral more morning
most mother mountain mouse mouth move movie much mud murder muscle museum music
musical must mystery
nail name narrow nation national natural nature near nearly necessary neck need
neighbour neither nervous net network never news next nice night nobody noise
none noon normal north nose note notice novel now number nurse nut
obey object observe possible obvious occasion occur ocean odd offer office officer
official often oil old once one only open operate opinion opportunity oppose
order organize origin other otherwise ought out outdoor outside over overcome
owe own owner
pack page pain paint pair pale panel paper part participant partly partner party
pass passage passenger past path patience pattern pay peace peak pen pencil people
perfect perhaps period person personal pet phone photo phrase pick picture piece
pig pile pilot pink pipe pity place plain plan plane plant plastic plate play
pleasant pleasure plenty pocket poem poet point poison police polite political
politics pool poor popular population port position positive possess possible
post potato pound pour power powerful practice praise pray precious precise
prepare presence present preserve press pretend pretty prevent price pride primary
prince prison private prize probably problem procedure produce product profession
professional professor progress project promise proof proper property pull punish
purchase pure purple purpose push put
quality quantity quarrel quarter queen question quick quiet quite quote race radio
rail railway rain raise rapid rare rate rather reach read ready real reality really
reason receive recent reception recipe record recover recycle red reduce refer
reflect refuse regret regular relation relationship relative relax religious remain
remark remember remind rent repair repeat reply report represent republic
reputation request rescue reserve residence resign resist respect responsible
rest restaurant result retire return rich ride right ring rise river road rock
role roll roof room root rough round route row royal rubber rude ruin rule run
rush sad safe safety sail salad salary sale salt same sand save say scene school
science scientific scientist score sea search season seat second secret secretary
section secure security see seed seem sell send senior separate serious serve
service set settle several shade shadow shake shall shame shape share sharp
shelter shift shine ship shirt shock shoe shoot shop short shortage shot should
shoulder shout show shower shut sick side sight sign signal silence silent silly
silver simple simply since sing single sink sister sit situation size skill
skin sleep slight slow small smart smash smell smile smoke smooth snow soft soil
soldier solid some somehow someone something sometimes song soon sorry sort sound
soup south space spare speak special speech speed spell spend spirit spite split
spoke sport spot state station statistics stay steal step stick still stomach
stone stop store storm story straight strange stranger street strength stretch
strike string strong structure student study stupid subject succeed success
such sudden sugar suit summer sun supply surely surprise surround switch symbol
system
table tail take talent talk tall taste tax teach team tear technology telephone
television tell temperature temple temporary tennis term terrible test text than
thank theatre themselves theory thick thin thing think third though thought thousand
ticket tidy tie tight till time tiny tired title together tomorrow tonight too
tool tooth top total touch tough tour towards tower town toy track trade traffic
train translate treat tree trip trouble true trust truth try turn twice type
ugly unable uncle under understand unfair unfortunately uniform union unit universe
unless until unusual upset upstairs useful usual usually
vacation valley value various vegetable vehicle speed very village visit visitor
voice wait wake walk wall want war warm warn wash waste watch water wave way weak
wear weather wedding week weight welcome well west wet wheel while whisper wide
wife wild will win wind window wine winter wire wish woman wonder wood wool word
work world worry worth wound wrap write wrong
yard year yellow yes yesterday yet young youth zero zone
"""
words = [w.strip() for w in TEXT.split() if w.strip()]
seen = set()
uniq = []
for w in words:
    if w not in seen:
        seen.add(w)
        uniq.append(w)
with open(os.path.join(ROOT, "w2_mid.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(uniq))
print("W2 count:", len(uniq))
