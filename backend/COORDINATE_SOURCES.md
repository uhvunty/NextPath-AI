# Bengaluru seed coordinate provenance

The demo rows are synthetic. Coordinates identify the named map feature or an intended map pin; they are not GPS traces from a real person.

## Independently documented point coordinates

| Place | Latitude | Longitude | Evidence |
|---|---:|---:|---|
| BMS College of Engineering | 12.94152 | 77.56591 | OpenStreetMap-derived Mapcarta feature page |
| Nescafe Canteen – BMSCE | 12.940432 | 77.565635 | GPS overlay printed in a BMSCE-published report |
| Bugle Rock Park | 12.94214 | 77.56925 | OpenStreetMap-derived Mapcarta feature page |
| Dodda Basavana Gudi (Bull Temple) | 12.94288 | 77.56822 | OpenStreetMap-derived Mapcarta feature page |
| BMS College Parking (context point) | 12.94131 | 77.56649 | OpenStreetMap-derived Mapcarta feature page |

## Other local demonstration pins

The remaining venue/building pins in `seed_test_visits.py` and `app.py` are manually selected map points for the named venues or their immediate mapped vicinity. The public map pages establish the nearby features and context, but do not publish an exact coordinate for every named shop/library in this project. Treat those as approximate display pins, not survey-grade coordinates. Before relying on any one of them for navigation, confirm the exact entrance/venue pin in OpenStreetMap or the venue's current map listing.

## References

- BMSCE GPS Map Camera evidence for Nescafe Canteen: https://bmsce.ac.in/reports/IT/Report_on_prashamsa-2023.pdf
- BMS College of Engineering and nearby BMS College Of Architecture Library: https://mapcarta.com/W172845845
- Bugle Rock: https://mapcarta.com/W299877333
- Dodda Basavana Gudi: https://mapcarta.com/39705960
- BMS College Parking: https://mapcarta.com/W162389318
- Official BMSCE address: https://bmsce.ac.in/home/Contact-us
