"""Idempotently seed 24 clearly-labelled synthetic visits near BMSCE.

These are test events, not claims that a person actually visited these places.
Coordinates are map-point coordinates; see README for provenance notes.
"""
from __future__ import annotations
import argparse, sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app

# Coordinates for named map features around Basavanagudi. Campus points are
# cross-checked against BMSCE-published GPS-photo records and OSM/Mapcarta.
PLACES = [
 ("BMS College of Engineering", "Education", 12.94152, 77.56591),
 ("Nescafe Canteen – BMSCE", "Food & dining", 12.940432, 77.565635),
 ("BMS College of Architecture Library", "Library", 12.94220, 77.56649),
 ("Platinum Jubilee Academic Block", "Education", 12.94094, 77.56536),
 ("BMS Hostel Auditorium", "Education", 12.94019, 77.56561),
 ("Mini Punjabi Dhaba", "Restaurant", 12.94085, 77.56385),
 ("Halli Thindi", "Restaurant", 12.94035, 77.56390),
 ("Kamat Bugle Rock", "Restaurant", 12.93963, 77.56679),
 ("Vidyarthi Bhavan", "Restaurant", 12.94501, 77.57147),
 ("Bugle Rock Park", "Park & recreation", 12.94214, 77.56925),
 ("Dodda Basavana Gudi (Bull Temple)", "Landmark", 12.94288, 77.56822),
 ("Gavi Gangadhareshwara Temple", "Landmark", 12.93950, 77.56810),
 ("Gokhale Institute of Public Affairs", "Library & community", 12.94020, 77.56800),
 ("BMS College of Architecture", "Education", 12.94205, 77.56605),
 ("Juice Junction, Sunkenahalli", "Cafe & snacks", 12.94390, 77.56810),
 ("Prasad Ice Cream Parlour", "Cafe & snacks", 12.93890, 77.57300),
 ("M.N. Krishna Rao Park", "Park & recreation", 12.94380, 77.57510),
 ("Lalbagh Botanical Garden", "Park & recreation", 12.95070, 77.58480),
 ("Kempambudhi Lake Park", "Park & recreation", 12.94620, 77.55970),
 ("Basavanagudi Food Street", "Food & dining", 12.94390, 77.57020),
]
PREFIX = "nextpath-demo-"
# Repeated but varied sequences give both models genuine transitions/classes.
SEQUENCE = [0,1,2,5,0,6,9,8,1,12,0,7,10,3,15,9,4,8,16,1,18,5,19,17]

def seed_database(db, reset=False):
    if reset: db.execute('DELETE FROM visits WHERE id LIKE ?', (PREFIX+'%',))
    inserted=0; skipped=0; start=datetime(2026,11,3,8,45,tzinfo=ZoneInfo('Asia/Kolkata'))
    for i,idx in enumerate(SEQUENCE):
        name,category,lat,lng=PLACES[idx]
        at=(start+timedelta(days=i//2,hours=(i%2)*5,minutes=(i*7)%60)).isoformat()
        cur=db.execute('INSERT OR IGNORE INTO visits (id,place,category,lat,lng,at,duration,notes) VALUES(?,?,?,?,?,?,?,?)',
          (f'{PREFIX}{i+1:03d}',name,category,lat,lng,at,25+(i%5)*10,
           'SYNTHETIC DEMO EVENT — generated for model testing; not a real visit'))
        inserted += max(cur.rowcount,0); skipped += 1 if not cur.rowcount else 0
    db.commit()
    return inserted, skipped

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--reset',action='store_true'); args=parser.parse_args()
    db=app.connect()
    try:
        inserted,skipped=seed_database(db,args.reset)
        print(f'SQLite: {app.DB_PATH}\nInserted: {inserted}\nAlready present: {skipped}\nSeeded total: {db.execute("SELECT COUNT(*) FROM visits WHERE id LIKE ?",(PREFIX+"%",)).fetchone()[0]}\nAll records (personal + demo): {db.execute("SELECT COUNT(*) FROM visits").fetchone()[0]}')
    finally: db.close()
if __name__=='__main__': main()
