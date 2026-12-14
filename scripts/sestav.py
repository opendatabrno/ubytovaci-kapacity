"""Sloučení zdrojů, geokódování a deduplikace -> cache/df.pkl"""
import json, re, unicodedata, math, os
import pandas as pd
from shapely.geometry import shape, Point
from shapely.ops import unary_union
from rapidfuzz import fuzz

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Z=os.path.join(ROOT,'data','zdroje'); V=os.path.join(ROOT,'data','vstupy'); CACHE=os.path.join(ROOT,'cache')
def rcsv(n): return pd.read_csv(os.path.join(V,n),dtype=str,keep_default_na=False).to_dict('records')
def toint(v): return int(v) if str(v).strip() else None
def strip(s): return ''.join(c for c in unicodedata.normalize('NFKD',s) if not unicodedata.combining(c))
def nstreet(s):
    s=strip(s or '').lower().strip()
    s=re.sub(r'\b(trida|tr\.)\b','tr',s); s=s.replace('namesti','nam').replace('nam.','nam')
    s=s.replace('bri ','bratri ').replace('generala','gen').replace('gen.','gen')
    return re.sub(r'[^a-z0-9]','',s)
def nname(s):
    s=strip(s or '').lower()
    for w in ['hotel','penzion','pension','hostel','ubytovna','ubytovny','ubytovani','s.r.o.','a.s.','brno','garni','apartments','apartmany','koleje','kolej','vysokoskolske','the','&','-','–']:
        s=s.replace(w,' ')
    return re.sub(r'\s+',' ',re.sub(r'[^a-z0-9 ]',' ',s)).strip()

# --- Brno boundary + MČ
mc=json.load(open(os.path.join(Z,'hranice_mc.geojson'),encoding='utf-8'))['features']
mcs=[(shape(f['geometry']),f['properties']['nazev']) for f in mc]
brno=unary_union([g for g,_ in mcs])
def mc_of(lat,lon):
    p=Point(lon,lat)
    for g,n in mcs:
        if g.contains(p): return n
    return None

# --- address points
AP={}; APpts=[]
for f in [os.path.join(CACHE,'adresni_mista.json')]:
    for ft in json.load(open(f,encoding='utf-8'))['features']:
        a=ft['attributes']; g=ft.get('geometry')
        if not g: continue
        st=a['ulice_nazev'] or a['cobce_nazev']; cp=str(a['cislo_domovni']); co=(str(a['cislo_orientacni_hodnota'] or '')+(a['cislo_orientacni_pismeno'] or '')).lower()
        rec=dict(street=st,cp=cp,co=co,psc=a['psc'],cobce=a['cobce_nazev'],lat=g['y'],lon=g['x'])
        k=nstreet(st)
        AP.setdefault((k,cp,co),rec); AP.setdefault((k,'cp',cp),rec)
        if co: AP.setdefault((k,'co',co),rec)
        APpts.append(rec)
print('address points',len(APpts))
def parse_addr(a):
    m=re.match(r'^(.*?)\s+(\d+[a-zA-Z]?)(?:/(\d+[a-zA-Z]?))?$',a.strip())
    if not m: return a,None,None
    st,n1,n2=m.groups()
    if n2: return st,n1,n2.lower()
    return st,None,n1.lower()  # single number: ambiguous
def geocode(a):
    st,cp,co=parse_addr(a); k=nstreet(st)
    if cp and co and (k,cp,co) in AP: return AP[(k,cp,co)]
    if cp and (k,'cp',cp) in AP: return AP[(k,'cp',cp)]
    if co and (k,'co',co) in AP: return AP[(k,'co',co)]
    if co and (k,'cp',co) in AP: return AP[(k,'cp',co)]
    if co and (k,'co',re.sub(r'[a-z]$','',co)) in AP: return AP[(k,'co',re.sub(r'[a-z]$','',co))]
    return None
# grid for reverse geocode
GRID={}
for r in APpts: GRID.setdefault((round(r['lat'],3),round(r['lon'],3)),[]).append(r)
def dist(a,b,c,d): return math.hypot((a-c)*111320,(b-d)*111320*math.cos(math.radians(49.2)))
def revgeo(lat,lon,maxd=40):
    best=None;bd=maxd
    for dy in (-0.001,0,0.001):
        for dx in (-0.001,0,0.001):
            for r in GRID.get((round(lat+dy,3),round(lon+dx,3)),[]):
                d=dist(lat,lon,r['lat'],r['lon'])
                if d<bd: bd=d;best=r
    return best
FIX={'Vš':'VŠ','Cčsh':'CČSH','Nzo':'NZO','Adc':'ADC','Ivu':'IVU','Zkl':'ZKL','Ap':'AP','J.A.':'J. A.','Mariott':'Mariott','N°30':'N°30','Vv':'VV','H+M':'H+M','As':'AS','Efi':'EFI','Grid':'GRID'}
def tc(n):
    return ' '.join(FIX.get(w,w) for w in n.title().split()).replace("'S ","'s ")
def fmt(r): 
    num=f"{r['cp']}/{r['co']}" if r['co'] else r['cp']
    return f"{r['street']} {num}, {r['psc']} Brno"

recs=[]
def add(**k):
    base=dict(nazev='',druh='',adresa='',kap=None,kap_rozsah='',pokoje='',telefon='',email='',web='',zdroj='',lat=None,lon=None,pozn='',akey=None)
    base.update(k); recs.append(base)

# --- ČSÚ
DRUH={'Penzion':'penzion','Hotel garni':'hotel garni','Turistická ubytovna':'turistická ubytovna','Ostatní HUZ':'ostatní HUZ','Chatová osada':'chatová osada'}
for f in json.load(open(os.path.join(Z,'csu_huz.json'),encoding='utf-8'))['features']:
    a=f['attributes']
    if a['kat']=='Kemp': continue
    druh=DRUH.get(a['kat'], 'hotel '+a['kat'].split()[-1] if a['kat'].startswith('Hotel') else a['kat'])
    num=(a['cis_pop_uz'] or '')+('/'+a['cis_or_uz'] if a['cis_or_uz'] else '')
    st=a['ulice_uz'] or a['cast_obce_']
    adr=f"{st} {num}".strip()
    r=geocode(adr) if num else None
    add(nazev=tc(a['nazev_uz']) if a['nazev_uz'].isupper() else a['nazev_uz'],druh=druh,adresa=(f"{adr}, {a['psc_uz']} Brno"),kap_rozsah=a['pocluz'],pokoje=a['pocpok'],
        zdroj='ČSÚ HUZ',lat=f['geometry']['y'],lon=f['geometry']['x'],akey=(nstreet(st),a['cis_pop_uz']) if a['cis_pop_uz'] else None)

# --- OSM
TOUR={'hotel':'hotel','guest_house':'penzion','bed_and_breakfast':'penzion','hostel':'hostel','motel':'motel','apartment':'apartmány','chalet':'chata','alpine_hut':'chata','wilderness_hut':'chata'}
NAMEOK=re.compile(r'hotel|penzion|pension|hostel|ubytov|kolej|domov ml|apartm|internát|accom|guesthouse|dormitory|noclehárn|motel|rekreační středisko|školicí středisko|školící středisko',re.I)
BAD_AM={'restaurant','pub','fast_food','charging_station','parking','animal_boarding','college','love_hotel','bar','cafe'}
seen=set()
for fn in ['osm.geojson']:
    for f in json.load(open(os.path.join(Z,fn),encoding='utf-8'))['features']:
        p=f['properties']; gt=f['geometry']['type']
        if p['@id'] in seen: continue
        seen.add(p['@id'])
        if gt not in ('Point','Polygon','MultiPolygon'): continue
        t=p.get('tourism'); am=p.get('amenity'); nm=p.get('name')
        if t in ('caravan_site','camp_site'): continue
        if any(k in p for k in ('highway','route','railway','shop','leisure','office')): continue
        if am in BAD_AM: continue
        if t in TOUR: druh=TOUR[t]
        elif am in ('dormitory','student_accommodation') or p.get('building')=='dormitory': druh='kolej / domov mládeže / internát'
        elif am=='boarding_house' or p.get('building')=='boarding_house': druh='ubytovna'
        elif nm and NAMEOK.search(nm): druh='noclehárna (sociální služba)' if re.search('noclehárn',nm,re.I) else 'ostatní HUZ' if re.search('středisko',nm,re.I) else 'motel' if re.search('motel',nm,re.I) else 'kolej / domov mládeže / internát' if re.search('kolej|domov ml|internát|dormitory',nm,re.I) else ('ubytovna' if re.search('ubytov|accom',nm,re.I) else 'hotel' if 'otel' in nm else 'penzion' if re.search('penzion|pension',nm,re.I) else 'apartmány' if 'apartm' in nm.lower() else 'hostel')
        elif p.get('building')=='hotel' and nm: druh='hotel'
        elif p.get('building')=='hostel' and nm: druh='hostel'
        elif p.get('building')=='guest_house' and nm: druh='penzion'
        else: continue
        if not nm: continue
        if nm.startswith('Brno, ') or re.search(r'senior|nájemní dům',nm,re.I): continue
        if re.search(r'restaurace|menza',nm,re.I) and not t: continue
        c=shape(f['geometry']).centroid
        if not brno.contains(c): continue
        hn=p.get('addr:housenumber') or ((p.get('addr:conscriptionnumber') or '')+('/'+p['addr:streetnumber'] if p.get('addr:streetnumber') else ''))
        st=p.get('addr:street') or p.get('addr:place')
        r=None
        if st and hn: r=geocode(f"{st} {hn}")
        if not r: r=revgeo(c.y,c.x,40 if p['@id'].startswith('node/') else 80)
        if not r: r=revgeo(c.y,c.x,250)
        adr=fmt(r) if r else (f"{st} {hn}, Brno" if st else '')
        cap=None
        for k in ('beds','capacity:beds'):
            if p.get(k,'').isdigit(): cap=int(p[k])
        pozn=[]
        if p.get('rooms'): pozn.append(f"pokojů (OSM): {p['rooms']}")
        if p.get('stars'): pozn.append(f"hvězdy: {p['stars']}")
        if p.get('capacity'): pozn.append(f"capacity (OSM): {p['capacity']}")
        add(nazev=nm,druh=druh,adresa=adr,kap=cap,telefon=p.get('phone') or p.get('contact:phone') or '',email=p.get('email') or p.get('contact:email') or '',
            web=p.get('website') or p.get('contact:website') or '',zdroj='OSM',lat=c.y,lon=c.x,pozn='; '.join(pozn),akey=(nstreet(r['street']),r['cp']) if r else None,osm=p['@id'])

def add_geo(nazev,adr,druh,zdroj,**k):
    r=geocode(adr)
    if not r: print('NEGEOKÓDOVÁNO',zdroj,nazev,adr)
    add(nazev=nazev,druh=druh,adresa=fmt(r) if r else adr+', Brno',zdroj=zdroj,lat=r['lat'] if r else None,lon=r['lon'] if r else None,akey=(nstreet(r['street']),r['cp']) if r else None,**k)
for x in rcsv('ethos_ubytovny_2025.csv'):
    add_geo(x['nazev'],x['adresa'],'ubytovna (dlouhodobé ubytování)','Analýza ETHOS 2025',kap=toint(x['kapacita']),pozn=x['poznamka'])
for x in rcsv('ethos_nocleharny_2025.csv'):
    add_geo(x['nazev'],x['adresa'],'noclehárna (sociální služba)','Analýza ETHOS 2025',kap=toint(x['kapacita_luzek']))
for x in rcsv('koleje_kapacity.csv'):
    add_geo(x['nazev'],x['adresa'],'vysokoškolská kolej','web '+x['zdroj'],kap=toint(x['kapacita_luzek']),telefon=x['telefon'],email=x['email'])
for x in rcsv('zivefirmy_ubytovny.csv'):
    add_geo(x['nazev'],x['adresa'],'ubytovna','katalog zivefirmy.cz',telefon=x['telefon'],web=x['web'])

# --- odstranit OSM části kolejí (budovy A04, B08 apod.) – kapacita je u celého areálu
DORMS=[r for r in recs if r['zdroj']!='OSM' and ('kolej' in r['druh'] or 'kolej' in r['nazev'].lower())]
dropped=[]
for r in list(recs):
    if r['zdroj']=='OSM' and 'kolej' in r['druh'] and (len(r['nazev'])<=4 or r['nazev']=='Kolejní'):
        if any(dist(r['lat'],r['lon'],x['lat'],x['lon'])<500 for x in DORMS if x['lat']):
            recs.remove(r); dropped.append(r['nazev'])
print('vypuštěné části kolejí:',dropped)
# --- dedup (union-find)
N=len(recs); par=list(range(N))
def find(i):
    while par[i]!=i: par[i]=par[par[i]]; i=par[i]
    return i
HARD=[{'w'} if recs[i]['zdroj'].startswith('web') else {'c'} if recs[i]['zdroj']=='ČSÚ HUZ' else {'e'} if recs[i]['zdroj']=='Analýza ETHOS 2025' else set() for i in range(N)]
def uni(i,j):
    a,b=find(i),find(j)
    if a==b: return
    if HARD[a]&HARD[b]&{'w','c'}: return   # nikdy nespojovat dva různé záznamy ČSÚ ani dvě různé koleje z webů
    if ('w' in HARD[a] and 'e' in HARD[b]) or ('e' in HARD[a] and 'w' in HARD[b]): return   # kolej z webu není ubytovna z ETHOS
    par[a]=b; HARD[b]=HARD[a]|HARD[b]
GENERIC={'Analýza ETHOS 2025','katalog zivefirmy.cz'}
for i in range(N):
    for j in range(i+1,N):
        a,b=recs[i],recs[j]
        sim=fuzz.token_set_ratio(nname(a['nazev']),nname(b['nazev'])) if nname(a['nazev']) and nname(b['nazev']) else 0
        d=dist(a['lat'],a['lon'],b['lat'],b['lon']) if a['lat'] and b['lat'] else 1e9
        same_addr=a['akey'] and a['akey']==b['akey']
        if same_addr and a['zdroj']==b['zdroj']=='ČSÚ HUZ' and sim<70: continue
        ka='kolej' in a['druh'] or 'kolej' in a['nazev'].lower(); kb='kolej' in b['druh'] or 'kolej' in b['nazev'].lower()
        if ka!=kb and a['zdroj']!='OSM' and b['zdroj']!='OSM' and sim<50: continue
        if a['zdroj'].startswith('web') and b['zdroj'].startswith('web'): continue
        if ka and kb and d<250 and sim>=60: uni(i,j); continue
        if same_addr and (sim>=50 or a['zdroj'] in GENERIC or b['zdroj'] in GENERIC or a['zdroj']=='OSM' or b['zdroj']=='OSM' or (ka and kb)):
            uni(i,j)
        elif d<120 and sim>=85: uni(i,j)
        elif d<300 and sim>=95 and len(nname(a['nazev']))>5: uni(i,j)
groups={}
for i in range(N): groups.setdefault(find(i),[]).append(recs[i])

PRI={'ČSÚ HUZ':0,'Analýza ETHOS 2025':2,'OSM':3,'katalog zivefirmy.cz':4}
def pri(r): return PRI.get(r['zdroj'],1)
out=[]
for g in groups.values():
    g=sorted(g,key=pri)
    m=dict(g[0])
    names=[]
    for r in g:
        if r['nazev'] and nname(r['nazev']) not in [nname(x) for x in names]: names.append(r['nazev'])
    # prefer nicer name: koleje web > ČSÚ > OSM
    m['nazev']=names[0]; m['alt']=' | '.join(names[1:])
    for k in ('telefon','email','web','adresa','pozn'):
        vals=[]
        for r in g:
            if r[k] and r[k] not in vals: vals.append(r[k])
        m[k]=(vals[0] if vals else '') if k=='adresa' else '; '.join(vals)
    # address: prefer RÚIAN-formatted (from geocoded sources) if ČSÚ not
    caps=[(r['kap'],r['zdroj']) for r in g if r['kap']]
    m['kap']=caps[0][0] if caps else None; m['kap_zdroj']=caps[0][1] if caps else ''
    m['kap_rozsah']=next((r['kap_rozsah'] for r in g if r['kap_rozsah']),'')
    m['pokoje']=next((r['pokoje'] for r in g if r['pokoje']),'')
    druhy=[r['druh'] for r in g]
    m['druh']=next((d for d in druhy if d.startswith(('vysokoškolská','noclehárna','ubytovna (dl'))), None) or next((r['druh'] for r in g if r['zdroj']=='ČSÚ HUZ'),None) or druhy[0]
    if m['druh'].startswith('ostatní HUZ'):
        alln=' '.join(names).lower()
        m['druh']='kolej / domov mládeže / internát' if re.search('kolej|internát|domov',alln) else 'hostel' if 'hostel' in alln else 'apartmány' if 'apartm' in alln or 'loft' in alln or 'studio' in alln else 'ubytovna' if 'ubytov' in alln else 'motel' if 'motel' in alln else 'hotel' if 'hotel' in alln else m['druh']
    if sum(r['zdroj']=='ČSÚ HUZ' for r in g)>1: print('VÍCE ČSÚ:',[r['nazev'] for r in g])
    m['zdroj']=', '.join(sorted({r['zdroj'] for r in g},key=lambda z:PRI.get(z,1)))
    lat=next((r['lat'] for r in g if r['lat']),None); lon=next((r['lon'] for r in g if r['lon']),None)
    m['lat'],m['lon']=lat,lon
    m['mc']=mc_of(lat,lon) if lat else ''
    out.append(m)

MID={'20 a méně':12,'21 až 50':35,'51 až 100':75,'101 až 200':150,'201 a více':250}
rows=[]
for m in out:
    LOW={'20 a méně':1,'21 až 50':21,'51 až 100':51,'101 až 200':101,'201 a více':201}
    odh=m['kap'] if m['kap'] else MID.get(m['kap_rozsah'])
    if m['kap'] and m['kap_rozsah'] and LOW[m['kap_rozsah']]>m['kap']:
        odh=MID[m['kap_rozsah']]
        m['pozn']=(m['pozn']+'; ' if m['pozn'] else '')+f"rozpor: {m['kap_zdroj']} uvádí {int(m['kap'])} lůžek, ČSÚ pásmo {m['kap_rozsah']} (pro součet použito pásmo ČSÚ)"
        print('ROZPOR',m['nazev'],m['kap'],m['kap_rozsah'])
    rows.append({'Název':m['nazev'],'Druh zařízení':m['druh'],'Adresa':m['adresa'],'Městská část':m['mc'] or 'neověřeno (adresu se nepodařilo dohledat)',
     'Kapacita lůžek (přesná)':m['kap'],'Zdroj kapacity':m['kap_zdroj'],'Kapacita lůžek – pásmo ČSÚ':m['kap_rozsah'],'Počet pokojů – pásmo ČSÚ':m['pokoje'],
     'Kapacita pro součty (odhad)':odh,'Telefon':m['telefon'],'E-mail':m['email'],'Web':m['web'],'Zdroje':m['zdroj'],'Další názvy':m['alt'],'Poznámka':m['pozn'],
     'Zeměpisná šířka':round(m['lat'],6) if m['lat'] else None,'Zeměpisná délka':round(m['lon'],6) if m['lon'] else None})
df=pd.DataFrame(rows)
outside=df[df['Městská část']=='']
print('mimo Brno/bez souřadnic:',len(outside)); print(outside[['Název','Adresa','Zdroje']].to_string())
df=df[~df['Druh zařízení'].isin(['chata','chatová osada'])]
df=df.sort_values(['Městská část','Název']).reset_index(drop=True)
df.to_pickle(os.path.join(CACHE,'df.pkl'))
print(len(df)); print(df['Druh zařízení'].value_counts()); print(df['Zdroje'].value_counts())
