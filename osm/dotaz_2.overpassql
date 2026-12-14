[out:json][timeout:180];

{{geocodeArea:Brno, Czech Republic}}->.searchArea;

(
  nwr["beds"](area.searchArea);
  nwr["capacity:beds"](area.searchArea);
  nwr["capacity:rooms"](area.searchArea);
  nwr["rooms"](area.searchArea);
);

out body geom;