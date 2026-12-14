"""Sestaví web (mapa + souhrnná zpráva) do site/ a zprávu ZPRAVA.md do kořene repozitáře."""
import json, os, shutil, math, html
import pandas as pd
from shapely.geometry import shape, Point, mapping

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
SITE = os.path.join(ROOT, 'site')
REPO = 'https://github.com/opendatabrno/ubytovaci-kapacity'
PAGES = 'https://opendatabrno.github.io/ubytovaci-kapacity/'

df = pd.read_pickle(os.path.join(ROOT, 'cache', 'df.pkl'))
meta = json.load(open(os.path.join(DATA, 'meta.json'), encoding='utf-8'))
ku = json.load(open(os.path.join(DATA, 'zdroje', 'katastralni_uzemi.geojson'), encoding='utf-8'))['features']
mcf = json.load(open(os.path.join(DATA, 'zdroje', 'hranice_mc.geojson'), encoding='utf-8'))['features']

CATS = ['Vysokoškolské koleje', 'Hotely a motely', 'Ubytovny', 'Penziony', 'Apartmány, hostely, ostatní',
        'Domovy mládeže a internáty', 'Noclehárny']


def cat(d):
    if d.startswith('vysoko'): return 'Vysokoškolské koleje'
    if d.startswith('hotel') or d == 'motel': return 'Hotely a motely'
    if d == 'penzion': return 'Penziony'
    if 'ubytovna' in d: return 'Ubytovny'
    if d.startswith('kolej /'): return 'Domovy mládeže a internáty'
    if d.startswith('nocle'): return 'Noclehárny'
    return 'Apartmány, hostely, ostatní'


def nz(v):
    return '' if v is None or (isinstance(v, float) and math.isnan(v)) else v


def fmt(n):
    return f'{int(round(n)):,}'.replace(',', ' ')


# ---------------- mapa: ku.json + mc.json + pts.json
os.makedirs(SITE, exist_ok=True)
shp = [(shape(f['geometry']), f['properties']['nazev']) for f in ku]
mshp = [(shape(f['geometry']), f['properties']['nazev']) for f in mcf]
pts = []; agg = {n: [0, 0] for _, n in shp}
for _, r in df.iterrows():
    lat, lon = r['Zeměpisná šířka'], r['Zeměpisná délka']
    if pd.isna(lat): continue
    k = next((n for g, n in shp if g.contains(Point(lon, lat))), '')
    mc_ = next((n for g, n in mshp if g.contains(Point(lon, lat))), '')
    odh = nz(r['Kapacita pro součty (odhad)']); ex = nz(r['Kapacita lůžek (přesná)'])
    if k: agg[k][0] += 1; agg[k][1] += odh or 0
    pts.append({'n': r['Název'], 'd': r['Druh zařízení'], 'c': cat(r['Druh zařízení']), 'a': r['Adresa'],
                'x': int(ex) if ex != '' else None, 'r': r['Kapacita lůžek – pásmo ČSÚ'] or '',
                'o': int(odh) if odh != '' else None, 't': r['Telefon'], 'e': r['E-mail'], 'w': r['Web'],
                'z': r['Zdroje'], 'la': round(lat, 5), 'lo': round(lon, 5), 'k': k, 'm': mc_})


def rnd(c):
    return [rnd(x) for x in c] if isinstance(c[0], (list, tuple)) else [round(c[0], 5), round(c[1], 5)]


def polys(shapes):
    out = []
    for g, n in shapes:
        gj = mapping(g.simplify(0.00015, preserve_topology=True))
        out.append({'type': 'Feature', 'properties': {'n': n}, 'geometry': {'type': gj['type'], 'coordinates': rnd(gj['coordinates'])}})
    return {'type': 'FeatureCollection', 'features': out}


json.dump(polys(mshp), open(os.path.join(SITE, 'mc.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
feats = []
for g, n in shp:
    gj = mapping(g.simplify(0.00015, preserve_topology=True))
    feats.append({'type': 'Feature', 'properties': {'n': n, 'f': agg[n][0], 'b': round(agg[n][1])},
                  'geometry': {'type': gj['type'], 'coordinates': rnd(gj['coordinates'])}})
json.dump({'type': 'FeatureCollection', 'features': feats}, open(os.path.join(SITE, 'ku.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, separators=(',', ':'))
json.dump(pts, open(os.path.join(SITE, 'pts.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
shutil.copy(os.path.join(ROOT, 'web', 'index.html'), SITE)
os.makedirs(os.path.join(SITE, 'data'), exist_ok=True)
for f in ['ubytovaci_zarizeni_brno.xlsx', 'ubytovaci_zarizeni_brno.csv', 'ubytovaci_zarizeni_brno.geojson', 'meta.json']:
    shutil.copy(os.path.join(DATA, f), os.path.join(SITE, 'data', f))
open(os.path.join(SITE, '.nojekyll'), 'w').close()

# ---------------- souhrnná zpráva
df['kat'] = df['Druh zařízení'].map(cat)
odh = df['Kapacita pro součty (odhad)']
rows = []
for c in CATS:
    s = df[df.kat == c]
    rows.append((c, len(s), s['Kapacita pro součty (odhad)'].sum(), int(s['Kapacita pro součty (odhad)'].isna().sum())))
rows.sort(key=lambda r: -r[2])
tot = (len(df), odh.sum(), int(odh.isna().sum()))
share_vs = rows[0][2] / tot[1] * 100 if tot[1] else 0
mc = df.groupby('Městská část')['Kapacita pro součty (odhad)'].sum().sort_values(ascending=False)
top = [(n, v) for n, v in mc.items() if not n.startswith('neověřeno')][:2]
m = meta
datum = '. '.join(str(int(x)) for x in reversed(m['datum'].split('-')))
st = m['zdroje']


def stav(k):
    s = st.get(k, {})
    if s.get('stav') == 'aktuální':
        return f"staženo {s.get('stazeno')}"
    return s.get('stav', '?')


SOURCES = [
    ('ČSÚ – Registr hromadných ubytovacích zařízení, mapová služba HUZ', 'https://geodata.csu.gov.cz/server/rest/services/Hosted/HUZ_WFL1/FeatureServer/0',
     f"{st.get('csu_huz', {}).get('zaznamu', '?')} HUZ v Brně: kategorie, adresa, souřadnice, pásma lůžek a pokojů (kempy vynechány)", 'automaticky – ' + stav('csu_huz')),
    ('OpenStreetMap přes Overpass API (© přispěvatelé OpenStreetMap, ODbL)', 'https://www.openstreetmap.org/',
     'Názvy, telefony, e-maily, weby, poloha', 'automaticky – ' + stav('osm')),
    ('Analýza osob v bytové nouzi na území města Brna dle ETHOS (2025), CC BY 4.0',
     'https://socialnipece.brno.cz/wp-content/uploads/2026/06/Analyza-osob-v-bytove-nouzi-na-uzemi-statutarniho-mesta-Brna-dle-ETHOS-3-1.pdf',
     '44 ubytoven s kapacitou (tab. 2), 4 noclehárny (tab. 3)', 'statický vstup'),
    ('Správa kolejí a menz MU – stránky kolejí', 'https://www.skm.muni.cz/ubytovani/koleje-muni', 'Adresy, kapacity, kontakty 9 kolejí', 'statický vstup'),
    ('Koleje a menzy VUT – tabulka kapacit (stav 2015) a výroční zpráva 2024', 'https://www.kam.vut.cz/skripty/doc.aspx?id=707', 'Kapacity kolejí VUT', 'statický vstup'),
    ('Správa kolejí a menz MENDELU – koleje', 'https://skm.mendelu.cz/en/28366', 'Kapacity kolejí JAK, Taufer, Akademie', 'statický vstup'),
    ('Katalog firem Živé firmy – Ubytovny, Brno', 'https://www.zivefirmy.cz/ubytovny_t1548/brno_l30582786', 'Ubytovny: adresy, telefony, weby', 'statický vstup'),
    ('data.brno.cz – Adresní místa (RÚIAN) a Hranice městských částí', 'https://data.brno.cz/',
     'Geokódování adres, vymezení území Brna, přiřazení MČ', 'automaticky – ' + stav('adresni_mista')),
    ('data.brno.cz – Katastrální území', 'https://services6.arcgis.com/fUWVlHWZNxUvTUh8/arcgis/rest/services/katastralni_uzemi/FeatureServer',
     'Podklad mapy (katastrální území)', 'automaticky – ' + stav('katastralni_uzemi')),
]
P_UCEL = [
    f"Na administrativním území statutárního města Brna je evidováno **{fmt(tot[0])} ubytovacích zařízení s odhadem kolem {fmt(round(tot[1], -2))} lůžek**. "
    "Přehled slouží jako podklad pro krizové situace, například přírodní katastrofu nebo migrační vlnu.",
    "Databáze zahrnuje hotely, penziony, hostely, apartmány, ubytovny, vysokoškolské koleje, domovy mládeže a noclehárny ve všech 29 městských částech. "
    "Kempy, stání pro karavany a chaty jsou vynechány. Záznamy z devíti zdrojů byly sloučeny, duplicity odstraněny podle adresy z RÚIAN, blízkosti a podobnosti názvu.",
]
P_VYS = (f"Vysokoškolské koleje tvoří {share_vs:.0f} % odhadovaných lůžek, druhou velkou skupinou jsou hotely. "
         f"Přesný počet lůžek je znám u {m['presna_kapacita_zarizeni']} zařízení ({fmt(m['presna_kapacita_luzka'])} lůžek), "
         f"u {m['pasmo_csu_zarizeni']} jen pásmo ČSÚ a u {m['bez_kapacity']} chybí.")
P_VYS2 = (f"Odhad lůžek je přesná kapacita, jinak střed pásma ČSÚ. Nejvíc lůžek mají městské části {top[0][0]} (asi {fmt(round(top[0][1], -2))}) "
          f"a {top[1][0]} (asi {fmt(round(top[1][1], -2))}). Kontakt je k dispozici u {m['telefon']} zařízení (telefon), {m['email']} (e-mail) a {m['web']} (web).")
OMEZ = [('Skutečně volná kapacita je nižší.', ' Na ubytovnách žije podle analýzy ETHOS asi 1 000 osob v bytové nouzi a koleje jsou v semestru obsazené studenty.'),
        ('ČSÚ zveřejňuje kapacity jen v pásmech.', ' U hotelů a penzionů je proto počet lůžek odhadem.'),
        ('Kapacity kolejí VUT jsou ze stavu 2015.', ' Součet odpovídá celkovému údaji výroční zprávy 2024 (6 475 lůžek).'),
        ('Krátkodobé pronájmy (Airbnb, Booking) nejsou zahrnuty', ', k těm nejsou otevřená data.'),
        ('Statické vstupy se neaktualizují.', ' Analýza ETHOS, kapacity kolejí a katalog ubytoven jsou ručně přepsané k prosinci 2026; automaticky se obnovují jen ČSÚ, OSM a data.brno.cz.')]

# Markdown
md = [f'# Ubytovací kapacity v Brně', '', f'Stav dat k {datum} · aktualizuje se automaticky jednou měsíčně · [interaktivní mapa]({PAGES}) · '
      f'[stáhnout xlsx]({PAGES}data/ubytovaci_zarizeni_brno.xlsx)', '', '## Účel a rozsah', '', *sum(([p, ''] for p in P_UCEL), []),
      '## Hlavní výsledky', '', P_VYS, '', '| Druh zařízení | Zařízení | Lůžka (odhad) | Bez údaje o kapacitě |', '|---|--:|--:|--:|']
md += [f'| {c} | {n} | {fmt(b)} | {z} |' for c, n, b, z in rows]
md += [f'| **Celkem** | **{tot[0]}** | **{fmt(tot[1])}** | **{tot[2]}** |', '', P_VYS2, '', '## Omezení dat', '']
md += [f'- **{a}**{b}' for a, b in OMEZ]
md += ['', '## Zdroje', '', '| Zdroj | Co poskytl | Aktualizace |', '|---|---|---|']
md += [f'| [{n}]({u}) | {c} | {s} |' for n, u, c, s in SOURCES]
md += ['']
open(os.path.join(ROOT, 'ZPRAVA.md'), 'w', encoding='utf-8').write('\n'.join(md))

# HTML
e = html.escape
def b2h(t):
    import re
    return re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', e(t))
H = [f'''<!DOCTYPE html><html lang="cs"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ubytovací kapacity v Brně – souhrnná zpráva</title>
<style>:root{{color-scheme:light dark;--ink:light-dark(#111,#eef0f3);--mute:light-dark(#5b6270,#9aa3b2);--line:light-dark(#e4e6ea,#2c323d);--a:light-dark(#0a5cff,#7aa7ff)}}
body{{margin:0;font:16px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:light-dark(#fff,#0e1116)}}
main{{max-width:820px;margin:auto;padding:32px 20px 48px}}h1{{font-size:34px;line-height:1.1;margin:0 0 6px}}h2{{font-size:21px;margin:30px 0 8px}}
.m{{color:var(--mute);font-size:14px}}a{{color:var(--a)}}table{{border-collapse:collapse;width:100%;font-size:15px;margin:10px 0}}
th,td{{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}}th{{font-weight:600}}td.n,th.n{{text-align:right;font-variant-numeric:tabular-nums}}
tr.t td{{font-weight:700}}li{{margin:4px 0}}@media print{{.np{{display:none}}}}</style></head><body><main>
<h1>Ubytovací kapacity v Brně</h1><p class="m">Stav dat k {datum} · aktualizuje se automaticky jednou měsíčně</p>
<p class="m np"><a href="./">Interaktivní mapa</a> · <a href="data/ubytovaci_zarizeni_brno.xlsx">Stáhnout xlsx</a> · <a href="data/ubytovaci_zarizeni_brno.csv">csv</a> · <a href="data/ubytovaci_zarizeni_brno.geojson">GeoJSON</a> · <a href="{REPO}">GitHub</a></p>
<h2>Účel a rozsah</h2>''']
H += [f'<p>{b2h(p)}</p>' for p in P_UCEL]
H += ['<h2>Hlavní výsledky</h2>', f'<p>{e(P_VYS)}</p>', '<table><tr><th>Druh zařízení</th><th class="n">Zařízení</th><th class="n">Lůžka (odhad)</th><th class="n">Bez údaje o kapacitě</th></tr>']
H += [f'<tr><td>{e(c)}</td><td class="n">{n}</td><td class="n">{fmt(b)}</td><td class="n">{z}</td></tr>' for c, n, b, z in rows]
H += [f'<tr class="t"><td>Celkem</td><td class="n">{tot[0]}</td><td class="n">{fmt(tot[1])}</td><td class="n">{tot[2]}</td></tr></table>', f'<p>{e(P_VYS2)}</p>', '<h2>Omezení dat</h2><ul>']
H += [f'<li><b>{e(a)}</b>{e(b)}</li>' for a, b in OMEZ]
H += ['</ul><h2>Zdroje</h2><table><tr><th>Zdroj</th><th>Co poskytl</th><th>Aktualizace</th></tr>']
H += [f'<tr><td><a href="{e(u)}">{e(n)}</a></td><td>{e(c)}</td><td>{e(s)}</td></tr>' for n, u, c, s in SOURCES]
H += ['</table></main></body></html>']
open(os.path.join(SITE, 'zprava.html'), 'w', encoding='utf-8').write('\n'.join(H))
print('web hotov:', len(pts), 'bodů,', fmt(tot[1]), 'lůžek')
