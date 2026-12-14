# Ubytovací kapacity v Brně

Přehled hromadných ubytovacích zařízení a ubytoven na administrativním území statutárního města Brna: hotely, penziony, hostely, apartmány, ubytovny, vysokoškolské koleje, domovy mládeže a noclehárny. U každého zařízení je adresa, druh, kapacita lůžek (přesná, nebo pásmo ČSÚ), kontakty a poloha. Přehled slouží jako podklad pro krizové situace, například přírodní katastrofu nebo migrační vlnu, kdy je potřeba rychle vědět, kde a kolik lůžek ve městě je.

Kempy, stání pro karavany, chaty a chatové osady jsou vynechány.

## Výstupy

| | Odkaz |
|---|---|
| **Interaktivní mapa** (kartogram lůžek po katastrálních územích + body zařízení s kontakty) | <https://opendatabrno.github.io/ubytovaci-kapacity/> |
| **Souhrnná zpráva** (hlavní čísla, omezení dat, zdroje) | [na webu](https://opendatabrno.github.io/ubytovaci-kapacity/zprava.html) · [ZPRAVA.md](ZPRAVA.md) |
| **Data – Excel (xlsx)** se záložkami Zařízení, Souhrn podle druhu, Souhrn podle MČ, Zdroje, Metodika | [stáhnout xlsx](https://opendatabrno.github.io/ubytovaci-kapacity/data/ubytovaci_zarizeni_brno.xlsx) · [v repozitáři](data/ubytovaci_zarizeni_brno.xlsx) |
| **Data – CSV** (oddělovač středník, UTF-8 s BOM) | [stáhnout csv](https://opendatabrno.github.io/ubytovaci-kapacity/data/ubytovaci_zarizeni_brno.csv) · [v repozitáři](data/ubytovaci_zarizeni_brno.csv) |
| **Data – GeoJSON** (body, WGS 84) | [stáhnout geojson](https://opendatabrno.github.io/ubytovaci-kapacity/data/ubytovaci_zarizeni_brno.geojson) · [v repozitáři](data/ubytovaci_zarizeni_brno.geojson) |
| Souhrnná čísla ve strojově čitelné podobě | [data/meta.json](data/meta.json) |

## Pravidelná aktualizace

Data, mapa i souhrnná zpráva se obnovují **automaticky jednou měsíčně** (1. den v měsíci ráno) workflow [Aktualizace dat a mapy](.github/workflows/aktualizace.yml) v GitHub Actions. Ručně ho lze spustit na záložce **Actions → Aktualizace dat a mapy → Run workflow**.

Při každém běhu se:

1. znovu stáhnou automaticky dostupné zdroje (ČSÚ, OpenStreetMap přes Overpass API, data.brno.cz),
2. zdroje sloučí, adresy se ověří podle RÚIAN a odstraní se duplicity,
3. vytvoří nové xlsx, csv a GeoJSON, souhrnná zpráva a data pro mapu,
4. změněná data se uloží do repozitáře a web se znovu nasadí na GitHub Pages.

Data z OpenStreetMap se stahují dotazy ze složky [osm/](osm/) (připravené v [overpass-turbo.eu](https://overpass-turbo.eu/)); dotaz lze upravit přímo tam a při uložení se data přepočítají. Makro `{{geocodeArea:Brno, Czech Republic}}` se při stahování nahradí hranicí Brna a výstup se zkrátí na tagy a střed objektu. Kempy, karavanová stání a chaty se vyřazují až při sestavení.

Když některý zdroj zrovna nejde stáhnout, použije se jeho poslední uložený snímek ze složky `data/zdroje/` a ve zprávě i v [data/zdroje/stav.json](data/zdroje/stav.json) je to poznamenáno.

## Zdroje

| Zdroj | Co poskytuje | Aktualizace |
|---|---|---|
| [ČSÚ – Registr hromadných ubytovacích zařízení](https://geodata.csu.gov.cz/server/rest/services/Hosted/HUZ_WFL1/FeatureServer/0) | kategorie, adresa, poloha, pásma lůžek a pokojů | automaticky |
| [OpenStreetMap](https://www.openstreetmap.org/) přes Overpass API (© přispěvatelé OpenStreetMap, ODbL) | názvy, telefony, e-maily, weby, poloha | automaticky |
| [data.brno.cz](https://data.brno.cz/) – adresní místa (RÚIAN), hranice městských částí, katastrální území | geokódování, území Brna, přiřazení MČ, podklad mapy | automaticky |
| [Analýza osob v bytové nouzi dle ETHOS (2025)](https://socialnipece.brno.cz/wp-content/uploads/2026/06/Analyza-osob-v-bytove-nouzi-na-uzemi-statutarniho-mesta-Brna-dle-ETHOS-3-1.pdf), tab. 2 a 3 | 44 ubytoven a 4 noclehárny s kapacitou | statický vstup |
| Weby kolejí [MU](https://www.skm.muni.cz/ubytovani/koleje-muni), [VUT](https://www.kam.vut.cz/skripty/doc.aspx?id=707) (stav 2015), [MENDELU](https://skm.mendelu.cz/en/28366) | kapacity a kontakty kolejí | statický vstup |
| [Katalog Živé firmy – Ubytovny, Brno](https://www.zivefirmy.cz/ubytovny_t1548/brno_l30582786) | ubytovny, adresy, telefony | statický vstup |

Statické vstupy jsou ručně přepsané (stav prosinec 2026) ve složce [data/vstupy/](data/vstupy/). Automaticky se nemění; když vyjde nová analýza nebo se změní kapacity kolejí, stačí upravit příslušné CSV a workflow při uložení změny data přepočítá.

## Metodika v kostce

- **Kapacita lůžek (přesná):** číslo ze zdroje (analýza ETHOS, weby kolejí, OSM). ČSÚ zveřejňuje jen pásma (např. 51 až 100).
- **Kapacita pro součty (odhad):** přesná kapacita, jinak střed pásma ČSÚ (≤20 → 12, 21–50 → 35, 51–100 → 75, 101–200 → 150, 201+ → 250). U pásma 201+ jde o spodní odhad. Při rozporu přesného čísla s pásmem ČSÚ se použije pásmo.
- **Duplicity:** záznamy se slučují podle shodné adresy (číslo popisné dle RÚIAN) a podobnosti názvu, nebo podle blízkosti a velmi podobného názvu. Ostatní nalezené názvy jsou ve sloupci *Další názvy*.
- **Území:** jen administrativní území Brna (29 městských částí).
- **Omezení:** skutečně volná kapacita je nižší (ubytovny a koleje jsou běžně obsazené), krátkodobé pronájmy (Airbnb, Booking) nejsou zahrnuty.

## Struktura repozitáře

```
data/                     výstupní data (xlsx, csv, geojson, meta.json)
data/vstupy/              statické vstupy (ETHOS, koleje, katalog ubytoven)
data/zdroje/              poslední stažené snímky automatických zdrojů + stav.json
osm/*.overpassql          dotazy Overpass pro OpenStreetMap
scripts/stahni.py         stažení zdrojů
scripts/sestav.py         sloučení, geokódování, deduplikace
scripts/export.py         export xlsx / csv / geojson / meta.json
scripts/web.py            data pro mapu a souhrnná zpráva (ZPRAVA.md, site/zprava.html)
web/index.html            stránka s mapou (Leaflet)
```

Lokální spuštění (Python 3.11+):

```bash
pip install -r requirements.txt
python scripts/stahni.py && python scripts/sestav.py && python scripts/export.py && python scripts/web.py
python -m http.server -d site   # mapa na http://localhost:8000
```

## Licence

Data z OpenStreetMap jsou © přispěvatelé OpenStreetMap a šíří se pod licencí [ODbL](https://opendatacommons.org/licenses/odbl/); odvozená databáze proto podléhá stejné licenci. Analýza ETHOS je zveřejněna pod CC BY 4.0. Ostatní zdroje viz odkazy výše.
