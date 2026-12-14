# Ubytovací kapacity v Brně

Stav dat k 14. 12. 2026 · aktualizuje se automaticky jednou měsíčně · [interaktivní mapa](https://opendatabrno.github.io/ubytovaci-kapacity/) · [stáhnout xlsx](https://opendatabrno.github.io/ubytovaci-kapacity/data/ubytovaci_zarizeni_brno.xlsx)

## Účel a rozsah

Na administrativním území statutárního města Brna je evidováno **263 ubytovacích zařízení s odhadem kolem 25 100 lůžek**. Přehled slouží jako podklad pro krizové situace, například přírodní katastrofu nebo migrační vlnu.

Databáze zahrnuje hotely, penziony, hostely, apartmány, ubytovny, vysokoškolské koleje, domovy mládeže a noclehárny ve všech 29 městských částech. Kempy, stání pro karavany a chaty jsou vynechány. Záznamy z devíti zdrojů byly sloučeny, duplicity odstraněny podle adresy z RÚIAN, blízkosti a podobnosti názvu.

## Hlavní výsledky

Vysokoškolské koleje tvoří 52 % odhadovaných lůžek, druhou velkou skupinou jsou hotely. Přesný počet lůžek je znám u 59 zařízení (15 680 lůžek), u 122 jen pásmo ČSÚ a u 82 chybí.

| Druh zařízení | Zařízení | Lůžka (odhad) | Bez údaje o kapacitě |
|---|--:|--:|--:|
| Vysokoškolské koleje | 17 | 13 089 | 0 |
| Hotely a motely | 79 | 6 521 | 23 |
| Ubytovny | 57 | 2 807 | 18 |
| Penziony | 66 | 1 160 | 22 |
| Apartmány, hostely, ostatní | 30 | 775 | 14 |
| Domovy mládeže a internáty | 10 | 620 | 5 |
| Noclehárny | 4 | 176 | 0 |
| **Celkem** | **263** | **25 148** | **82** |

Odhad lůžek je přesná kapacita, jinak střed pásma ČSÚ. Nejvíc lůžek mají městské části Brno-Královo Pole (asi 9 500) a Brno-střed (asi 7 900). Kontakt je k dispozici u 93 zařízení (telefon), 33 (e-mail) a 104 (web).

## Omezení dat

- **Skutečně volná kapacita je nižší.** Na ubytovnách žije podle analýzy ETHOS asi 1 000 osob v bytové nouzi a koleje jsou v semestru obsazené studenty.
- **ČSÚ zveřejňuje kapacity jen v pásmech.** U hotelů a penzionů je proto počet lůžek odhadem.
- **Kapacity kolejí VUT jsou ze stavu 2015.** Součet odpovídá celkovému údaji výroční zprávy 2024 (6 475 lůžek).
- **Krátkodobé pronájmy (Airbnb, Booking) nejsou zahrnuty**, k těm nejsou otevřená data.
- **Statické vstupy se neaktualizují.** Analýza ETHOS, kapacity kolejí a katalog ubytoven jsou ručně přepsané k prosinci 2026; automaticky se obnovují jen ČSÚ, OSM a data.brno.cz.

## Zdroje

| Zdroj | Co poskytl | Aktualizace |
|---|---|---|
| [ČSÚ – Registr hromadných ubytovacích zařízení, mapová služba HUZ](https://geodata.csu.gov.cz/server/rest/services/Hosted/HUZ_WFL1/FeatureServer/0) | 138 HUZ v Brně: kategorie, adresa, souřadnice, pásma lůžek a pokojů (kempy vynechány) | automaticky – staženo 2026-12-14 |
| [OpenStreetMap přes Overpass API (© přispěvatelé OpenStreetMap, ODbL)](https://www.openstreetmap.org/) | Názvy, telefony, e-maily, weby, poloha | automaticky – nepodařilo se stáhnout 2026-12-14, použit snímek z 2026-12-14 |
| [Analýza osob v bytové nouzi na území města Brna dle ETHOS (2025), CC BY 4.0](https://socialnipece.brno.cz/wp-content/uploads/2026/06/Analyza-osob-v-bytove-nouzi-na-uzemi-statutarniho-mesta-Brna-dle-ETHOS-3-1.pdf) | 44 ubytoven s kapacitou (tab. 2), 4 noclehárny (tab. 3) | statický vstup |
| [Správa kolejí a menz MU – stránky kolejí](https://www.skm.muni.cz/ubytovani/koleje-muni) | Adresy, kapacity, kontakty 9 kolejí | statický vstup |
| [Koleje a menzy VUT – tabulka kapacit (stav 2015) a výroční zpráva 2024](https://www.kam.vut.cz/skripty/doc.aspx?id=707) | Kapacity kolejí VUT | statický vstup |
| [Správa kolejí a menz MENDELU – koleje](https://skm.mendelu.cz/en/28366) | Kapacity kolejí JAK, Taufer, Akademie | statický vstup |
| [Katalog firem Živé firmy – Ubytovny, Brno](https://www.zivefirmy.cz/ubytovny_t1548/brno_l30582786) | Ubytovny: adresy, telefony, weby | statický vstup |
| [data.brno.cz – Adresní místa (RÚIAN) a Hranice městských částí](https://data.brno.cz/) | Geokódování adres, vymezení území Brna, přiřazení MČ | automaticky – staženo 2026-12-14 |
| [data.brno.cz – Katastrální území](https://services6.arcgis.com/fUWVlHWZNxUvTUh8/arcgis/rest/services/katastralni_uzemi/FeatureServer) | Podklad mapy (katastrální území) | automaticky – staženo 2026-12-14 |
