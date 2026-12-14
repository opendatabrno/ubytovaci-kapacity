"""Export databáze do data/ (xlsx, csv, geojson) + data/meta.json"""
import pandas as pd, os, json, datetime, math
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
df=pd.read_pickle(os.path.join(ROOT,'cache','df.pkl'))
STAV=json.load(open(os.path.join(ROOT,'data','zdroje','stav.json'),encoding='utf-8'))
DNES=datetime.date.today().isoformat()
df.insert(0,'ID',range(1,len(df)+1))
OUT=os.path.join(ROOT,'data')+os.sep; os.makedirs(OUT,exist_ok=True)
df.to_csv(OUT+'ubytovaci_zarizeni_brno.csv',index=False,encoding='utf-8-sig',sep=';')
def grp(col):
    g=df.groupby(col).agg(**{'Počet zařízení':('ID','count'),'Se známou přesnou kapacitou':('Kapacita lůžek (přesná)','count'),
        'Lůžka – přesně známá':('Kapacita lůžek (přesná)','sum'),'Lůžka – odhad vč. pásem ČSÚ':('Kapacita pro součty (odhad)','sum'),
        'Bez údaje o kapacitě':('Kapacita pro součty (odhad)',lambda s:s.isna().sum())}).reset_index().sort_values('Lůžka – odhad vč. pásem ČSÚ',ascending=False)
    tot=g.sum(numeric_only=True); tot[col]='CELKEM'
    return pd.concat([g,pd.DataFrame([tot])],ignore_index=True)
by_druh=grp('Druh zařízení'); by_mc=grp('Městská část')
src=pd.DataFrame([
 ['ČSÚ – Registr hromadných ubytovacích zařízení (mapová služba HUZ_WFL1, geodata.csu.gov.cz)','Kategorie, adresa, souřadnice, pásma lůžek a pokojů. Kempy vynechány.','https://geodata.csu.gov.cz/server/rest/services/Hosted/HUZ_WFL1/FeatureServer/0'],
 ['OpenStreetMap (© přispěvatelé OSM, ODbL) – dotaz přes Overpass API','Názvy, kontakty, weby. Bez kempů, restaurací, zastávek a nepojmenovaných budov; části kolejí (bloky A01, B04…) sloučeny do areálů.','https://overpass-api.de/'],
 ['Analýza osob v bytové nouzi dle ETHOS (2025), Tabulka 2 a 3','44 ubytoven s kapacitou a 4 noclehárny s kapacitou lůžek','https://socialnipece.brno.cz/wp-content/uploads/2026/06/Analyza-osob-v-bytove-nouzi-na-uzemi-statutarniho-mesta-Brna-dle-ETHOS-3-1.pdf'],
 ['Správa kolejí a menz MU – stránky jednotlivých kolejí','Adresa, kapacita lůžek, telefon, e-mail (9 kolejí, 4 034 lůžek)','https://www.skm.muni.cz/ubytovani/koleje-muni'],
 ['Koleje a menzy VUT – výroční zpráva (tab. kapacit, stav 31. 12. 2015)','Kapacity po kolejích; VZ 2024 uvádí celkem 6 475 lůžek (bez rozpadu)','https://www.kam.vut.cz/skripty/doc.aspx?id=707'],
 ['Správa kolejí a menz MENDELU','Kapacity kolejí JAK, Taufer, Akademie','https://skm.mendelu.cz/en/28366'],
 ['Katalog firem zivefirmy.cz – kategorie Ubytovny, Brno','Názvy, adresy a telefony ubytoven','https://www.zivefirmy.cz/ubytovny_t1548/brno_l30582786'],
 ['data.brno.cz – Adresní místa (RÚIAN) a Hranice městských částí','Geokódování adres, ověření území Brna a přiřazení MČ','https://services6.arcgis.com/fUWVlHWZNxUvTUh8/arcgis/rest/services/adresni_mista/FeatureServer'],
 ['data.brno.cz – Katastrální území','Podklad mapy a souhrn po katastrálních územích','https://services6.arcgis.com/fUWVlHWZNxUvTUh8/arcgis/rest/services/katastralni_uzemi/FeatureServer'],
],columns=['Zdroj','Co poskytl','Odkaz'])
AUTO={0:'csu_huz',1:'osm',7:'adresni_mista',8:'katastralni_uzemi'}
src['Stav / staženo']=['automaticky měsíčně, '+STAV.get(AUTO[i],{}).get('stav','')+' ('+STAV.get(AUTO[i],{}).get('stazeno','')+')' if i in AUTO else 'statický vstup (ručně přepsáno, data/vstupy/)' for i in range(len(src))]
notes=pd.DataFrame({'Poznámka':[
 'Kapacita lůžek (přesná): číslo ze zdroje (ETHOS, weby kolejí, OSM). ČSÚ publikuje jen pásma (např. 51 až 100).',
 'Kapacita pro součty (odhad): přesná kapacita, jinak střed pásma ČSÚ (≤20→12, 21–50→35, 51–100→75, 101–200→150, 201+→250). Pro 201+ jde o spodní odhad.',
 'Duplicity: sloučeno podle shodné adresy (č. popisné dle RÚIAN) a/nebo blízkosti + podobnosti názvu. Ostatní nalezené názvy jsou ve sloupci Další názvy.',
 'Ubytovny z analýzy ETHOS jsou z velké části obsazené dlouhodobě ubytovanými osobami; volná kapacita je menší než uvedená.',
 'Kapacity kolejí VUT jsou ze stavu 2015 (novější rozpad po kolejích není veřejně k dispozici); koleje jsou v semestru obsazené studenty, volné spíše v létě.',
 'Území: jen administrativní území statutárního města Brna (29 MČ, hranice z data.brno.cz).',
 'Vynechány kempy, stání pro karavany, chaty a chatové osady.',
 f'Datum sestavení: {DNES}. Data se aktualizují automaticky jednou měsíčně (ČSÚ, OSM, data.brno.cz); statické vstupy se nemění.',
]})
with pd.ExcelWriter(OUT+'ubytovaci_zarizeni_brno.xlsx',engine='openpyxl') as w:
    df.to_excel(w,sheet_name='Zařízení',index=False)
    by_druh.to_excel(w,sheet_name='Souhrn podle druhu',index=False)
    by_mc.to_excel(w,sheet_name='Souhrn podle MČ',index=False)
    src.to_excel(w,sheet_name='Zdroje',index=False); notes.to_excel(w,sheet_name='Metodika',index=False)
    for ws in w.book.worksheets:
        for c in ws[1]: c.font=Font(bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='1F4E79'); c.alignment=Alignment(wrap_text=True,vertical='top')
        ws.freeze_panes='A2'
        for i,col in enumerate(ws.columns,1):
            L=max(len(str(c.value or '')) for c in col)
            ws.column_dimensions[get_column_letter(i)].width=min(max(10,L+2),60)
        if ws.title!='Zařízení':
            last=ws.max_row
            if ws.cell(last,1).value=='CELKEM':
                for c in ws[last]: c.font=Font(bold=True)
    w.book['Zařízení'].auto_filter.ref=w.book['Zařízení'].dimensions
print(by_druh.to_string()); print(by_mc.to_string())
n=len(df); ex=df['Kapacita lůžek (přesná)'].notna().sum(); rg=(df['Kapacita lůžek (přesná)'].isna()&(df['Kapacita lůžek – pásmo ČSÚ']!='')).sum()
print(n,ex,rg,n-ex-rg, df['Kapacita lůžek (přesná)'].sum(), df['Kapacita pro součty (odhad)'].sum())
print('telefon',(df['Telefon']!='').sum(),'email',(df['E-mail']!='').sum())

# --- GeoJSON
def nz(v):
    if v is None or (isinstance(v,float) and math.isnan(v)): return None
    return int(v) if isinstance(v,float) and v.is_integer() else v
feats=[]
for r in df.to_dict('records'):
    lat,lon=r['Zeměpisná šířka'],r['Zeměpisná délka']
    props={k:nz(v) for k,v in r.items() if k not in ('Zeměpisná šířka','Zeměpisná délka')}
    feats.append({'type':'Feature','properties':props,'geometry':{'type':'Point','coordinates':[lon,lat]} if nz(lat) is not None else None})
json.dump({'type':'FeatureCollection','features':feats},open(OUT+'ubytovaci_zarizeni_brno.geojson','w',encoding='utf-8'),ensure_ascii=False,indent=0)
# --- metadata pro web a zprávu
def recs(g,col): return [{'nazev':r[col],'zarizeni':int(r['Počet zařízení']),'luzka_presne':int(r['Lůžka – přesně známá']),'luzka_odhad':int(round(r['Lůžka – odhad vč. pásem ČSÚ'])),'bez_kapacity':int(r['Bez údaje o kapacitě'])} for _,r in g.iterrows()]
meta={'datum':DNES,'zarizeni':int(n),'presna_kapacita_zarizeni':int(ex),'presna_kapacita_luzka':int(df['Kapacita lůžek (přesná)'].sum()),
      'pasmo_csu_zarizeni':int(rg),'bez_kapacity':int(n-ex-rg),'luzka_odhad':int(round(df['Kapacita pro součty (odhad)'].sum())),
      'telefon':int((df['Telefon']!='').sum()),'email':int((df['E-mail']!='').sum()),'web':int((df['Web']!='').sum()),
      'podle_druhu':recs(by_druh,'Druh zařízení'),'podle_mc':recs(by_mc,'Městská část'),'zdroje':STAV}
json.dump(meta,open(OUT+'meta.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
