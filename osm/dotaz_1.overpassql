[out:json][timeout:180];

{{geocodeArea:Brno, Czech Republic}}->.searchArea;

(
  // Turistická a komerční ubytovací zařízení
  nwr["tourism"~"^(hotel|hostel|guest_house|motel|apartment|chalet|bed_and_breakfast|alpine_hut|wilderness_hut)$"](area.searchArea);

  // Budovy určené k ubytování
  nwr["building"~"^(hotel|hostel|dormitory|guest_house|boarding_house)$"](area.searchArea);

  // Studentské koleje, internáty a ubytovny
  nwr["amenity"~"^(dormitory|student_accommodation|boarding_house)$"](area.searchArea);

  // Vyhledávání podle názvu zařízení
  nwr["name"~"ubytovn|ubytování|ubytovací|hotel|hostel|penzion|pension|motel|apartmán|koleje|kolej|internát|domov mládeže|rekreační středisko|školicí středisko|školící středisko|noclehárn|accommodation|guesthouse|dormitory",i](area.searchArea);

  // Kempy a karavanová stání
  nwr["tourism"~"^(camp_site|caravan_site)$"](area.searchArea);
);

out body geom;