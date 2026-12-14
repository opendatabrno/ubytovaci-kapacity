"""Stažení automaticky dostupných zdrojů.

Výstupy:
  data/zdroje/csu_huz.json              ČSÚ – Registr HUZ (ArcGIS FeatureServer), Brno
  data/zdroje/osm.geojson               OpenStreetMap přes Overpass API (body/středy objektů)
  data/zdroje/hranice_mc.geojson        data.brno.cz – hranice městských částí
  data/zdroje/katastralni_uzemi.geojson data.brno.cz – katastrální území
  cache/adresni_mista.json              data.brno.cz – adresní místa RÚIAN (necommituje se)
  data/zdroje/stav.json                 datum a výsledek stažení každého zdroje

Když se zdroj nepodaří stáhnout nebo neprojde kontrolou, ponechá se poslední
uložený snímek (je v repozitáři) a v stav.json se to poznamená. Adresní místa
nejsou v repozitáři, jejich selhání proto ukončí běh chybou.
"""
import json, os, re, sys, time, datetime
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Z = os.path.join(ROOT, 'data', 'zdroje')
CACHE = os.path.join(ROOT, 'cache')
os.makedirs(Z, exist_ok=True); os.makedirs(CACHE, exist_ok=True)

UA = {'User-Agent': 'ubytovaci-kapacity-brno/1.0 (+https://github.com/opendatabrno/ubytovaci-kapacity)'}
CSU = 'https://geodata.csu.gov.cz/server/rest/services/Hosted/HUZ_WFL1/FeatureServer/0/query'
BRNO = 'https://services6.arcgis.com/fUWVlHWZNxUvTUh8/arcgis/rest/services'
OVERPASS = ['https://overpass-api.de/api/interpreter',
            'https://overpass.kumi.systems/api/interpreter',
            'https://overpass.private.coffee/api/interpreter']
OVERPASS_QL = """[out:json][timeout:300];
area["boundary"="administrative"]["admin_level"="8"]["name"="Brno"]->.a;
(
  nwr["tourism"~"^(hotel|guest_house|hostel|motel|apartment|chalet)$"](area.a);
  nwr["building"~"^(hotel|dormitory)$"](area.a);
  nwr["amenity"~"^(dormitory|student_accommodation)$"](area.a);
  nwr["name"~"hotel|penzion|pension|hostel|ubytov|kolej|domov ml|apartm|internát|accom",i](area.a);
);
out tags center;
"""


def get(url, params=None, retries=4):
    for i in range(retries):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=120)
            r.raise_for_status()
            return r
        except Exception as e:  # noqa
            print(f'  pokus {i + 1}/{retries} selhal: {e}', file=sys.stderr)
            time.sleep(10 * (i + 1))
    raise RuntimeError(f'nepodařilo se stáhnout {url}')


def save(name, obj):
    with open(os.path.join(Z, name), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))


def arcgis_all(url, params, page=2000):
    """Stáhne všechny záznamy z ArcGIS FeatureServer s ohledem na stránkování."""
    feats, off = [], 0
    while True:
        p = dict(params, resultOffset=off, resultRecordCount=page)
        d = get(url, params=p).json()
        if 'error' in d:
            raise RuntimeError(d['error'])
        feats += d['features']
        if not d.get('exceededTransferLimit') and len(d['features']) < page:
            return d, feats
        if not d['features']:
            return d, feats
        off += len(d['features'])


def csu():
    d, feats = arcgis_all(CSU, {'where': "cislo_obce='582786'", 'outFields': '*', 'outSR': 4326,
                                'f': 'json', 'orderByFields': 'objectid'})
    if len(feats) < 80:
        raise RuntimeError(f'ČSÚ vrátil jen {len(feats)} záznamů')
    d['features'] = feats
    save('csu_huz.json', d)
    return len(feats)


def brno_layer(layer, name, minimum):
    d, feats = arcgis_all(f'{BRNO}/{layer}/FeatureServer/0/query',
                          {'where': '1=1', 'outFields': '*', 'outSR': 4326, 'f': 'geojson',
                           'geometryPrecision': 6})
    if len(feats) < minimum:
        raise RuntimeError(f'{layer}: jen {len(feats)} prvků')
    save(name, {'type': 'FeatureCollection', 'features': feats})
    return len(feats)


def adresni_mista():
    _, feats = arcgis_all(f'{BRNO}/adresni_mista/FeatureServer/0/query',
                          {'where': '1=1', 'outSR': 4326, 'f': 'json', 'orderByFields': 'ObjectId',
                           'outFields': 'cislo_domovni,cislo_orientacni_hodnota,cislo_orientacni_pismeno,ulice_nazev,cobce_nazev,psc'})
    if len(feats) < 50000:
        raise RuntimeError(f'adresní místa: jen {len(feats)} záznamů')
    with open(os.path.join(CACHE, 'adresni_mista.json'), 'w', encoding='utf-8') as f:
        json.dump({'features': feats}, f, ensure_ascii=False, separators=(',', ':'))
    return len(feats)


def osm():
    last = None
    d = None
    for kolo in range(6):   # Overpass bývá přetížený: zkoušet až ~30 min s rostoucí pauzou
        for url in OVERPASS:
            try:
                r = requests.post(url, data={'data': OVERPASS_QL}, headers=UA, timeout=360)
                if r.status_code != 200 or not r.text.lstrip().startswith('{'):
                    txt = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', r.text.split('<body>')[-1]))
                    raise RuntimeError(f'HTTP {r.status_code}: {txt[:300]}')
                d = r.json()
                break
            except Exception as e:  # noqa
                last = e
                print(f'  Overpass {url} (kolo {kolo + 1}): {e}', file=sys.stderr)
        if d is not None:
            break
        if kolo < 5:
            time.sleep(60 * 2 ** kolo // 2)
    if d is None:
        raise RuntimeError(f'Overpass nedostupný: {last}')
    feats = []
    for e in d['elements']:
        if e['type'] == 'node':
            lat, lon = e['lat'], e['lon']
        elif 'center' in e:
            lat, lon = e['center']['lat'], e['center']['lon']
        else:
            continue
        props = dict(e.get('tags', {}), **{'@id': f"{e['type']}/{e['id']}"})
        feats.append({'type': 'Feature', 'properties': props,
                      'geometry': {'type': 'Point', 'coordinates': [round(lon, 7), round(lat, 7)]}})
    if len(feats) < 200:
        raise RuntimeError(f'Overpass vrátil jen {len(feats)} objektů ({d.get("remark", "")})')
    feats.sort(key=lambda f: f['properties']['@id'])
    with open(os.path.join(Z, 'osm.geojson'), 'w', encoding='utf-8') as f:
        json.dump({'type': 'FeatureCollection', 'osm_base': d.get('osm3s', {}).get('timestamp_osm_base'),
                   'features': feats}, f, ensure_ascii=False, indent=0)
    return len(feats)


def main():
    stav_path = os.path.join(Z, 'stav.json')
    stav = json.load(open(stav_path, encoding='utf-8')) if os.path.exists(stav_path) else {}
    today = datetime.date.today().isoformat()
    jobs = [
        ('csu_huz', csu, 'data/zdroje/csu_huz.json'),
        ('osm', osm, 'data/zdroje/osm.geojson'),
        ('hranice_mc', lambda: brno_layer('hranice_mc', 'hranice_mc.geojson', 29), 'data/zdroje/hranice_mc.geojson'),
        ('katastralni_uzemi', lambda: brno_layer('katastralni_uzemi', 'katastralni_uzemi.geojson', 40), 'data/zdroje/katastralni_uzemi.geojson'),
        ('adresni_mista', adresni_mista, None),
    ]
    fatal = False
    for key, fn, snap in jobs:
        print(f'Stahuji {key}…')
        try:
            n = fn()
            stav[key] = {'stazeno': today, 'zaznamu': n, 'stav': 'aktuální'}
            print(f'  OK, {n} záznamů')
        except Exception as e:  # noqa
            print(f'  CHYBA: {e}', file=sys.stderr)
            if snap and os.path.exists(os.path.join(ROOT, snap)):
                prev = stav.get(key, {})
                stav[key] = dict(prev, stav=f'nepodařilo se stáhnout {today}, použit snímek z {prev.get("stazeno", "?")}')
            else:
                fatal = True
    with open(stav_path, 'w', encoding='utf-8') as f:
        json.dump(stav, f, ensure_ascii=False, indent=2)
    if fatal:
        sys.exit('Chybí nezbytný zdroj, sestavení se neprovede.')


if __name__ == '__main__':
    main()
