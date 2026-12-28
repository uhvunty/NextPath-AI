"""NextPath AI local API: SQLite visit management and two evaluated sequence models."""
from __future__ import annotations
import json, math, os, sqlite3, uuid
from datetime import datetime, timezone
from pathlib import Path
from flask import Flask, jsonify, request

try:
    from sklearn.ensemble import RandomForestClassifier
except ImportError:
    RandomForestClassifier = None

ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv('NEXTPATH_DB', ROOT / 'nextpath.sqlite3'))
HOST, PORT = os.getenv('HOST', '127.0.0.1'), int(os.getenv('PORT', '5000'))
DESTINATIONS = [
 {"name":"BMS College of Engineering","category":"Education","lat":12.94152,"lng":77.56591},
 {"name":"Nescafe Canteen – BMSCE","category":"Food & dining","lat":12.940432,"lng":77.565635},
 {"name":"BMS College of Architecture Library","category":"Library","lat":12.94220,"lng":77.56649},
 {"name":"Platinum Jubilee Academic Block","category":"Education","lat":12.94094,"lng":77.56536},
 {"name":"BMS Hostel Auditorium","category":"Education","lat":12.94019,"lng":77.56561},
 {"name":"Mini Punjabi Dhaba","category":"Food & dining","lat":12.94085,"lng":77.56385},
 {"name":"Halli Thindi","category":"Food & dining","lat":12.94035,"lng":77.56390},
 {"name":"Kamat Bugle Rock","category":"Food & dining","lat":12.93963,"lng":77.56679},
 {"name":"Vidyarthi Bhavan","category":"Food & dining","lat":12.94501,"lng":77.57147},
 {"name":"Bugle Rock Park","category":"Park & recreation","lat":12.94214,"lng":77.56925},
 {"name":"Dodda Basavana Gudi (Bull Temple)","category":"Culture & landmark","lat":12.94288,"lng":77.56822},
 {"name":"Gavi Gangadhareshwara Temple","category":"Culture & landmark","lat":12.93950,"lng":77.56810},
 {"name":"Gokhale Institute of Public Affairs","category":"Library & community","lat":12.94020,"lng":77.56800},
 {"name":"BMS College of Architecture","category":"Education","lat":12.94205,"lng":77.56605},
 {"name":"Bull Temple Road Juice Junction","category":"Cafe & snacks","lat":12.94325,"lng":77.56680},
 {"name":"Prasad Ice Cream Parlour","category":"Cafe & snacks","lat":12.93890,"lng":77.57300},
 {"name":"Board 4 Bored Cafe","category":"Cafe & snacks","lat":12.93650,"lng":77.56890},
 {"name":"NR Colony Public Library","category":"Library","lat":12.93690,"lng":77.56580},
 {"name":"M.N. Krishna Rao Park","category":"Park & recreation","lat":12.94380,"lng":77.57510},
 {"name":"Lalbagh Botanical Garden","category":"Park & recreation","lat":12.95070,"lng":77.58480},
 {"name":"Kempambudhi Lake Park","category":"Park & recreation","lat":12.94620,"lng":77.55970},
 {"name":"Vishwabharathi Hospital Cafe Area","category":"Cafe & snacks","lat":12.93990,"lng":77.56470},
 {"name":"Basavanagudi Food Street","category":"Food & dining","lat":12.94390,"lng":77.57020},
]

def now_local(): return datetime.now().astimezone()
def parse_dt(value):
    if not value: return now_local()
    try:
        d=datetime.fromisoformat(str(value).replace('Z','+00:00'))
        return d.astimezone() if d.tzinfo else d.astimezone()
    except (ValueError, TypeError): raise ValueError('Invalid date/time. Use an ISO-8601 timestamp.')
def connect():
    DB_PATH.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(DB_PATH); db.row_factory=sqlite3.Row
    db.execute('''CREATE TABLE IF NOT EXISTS visits (
      id TEXT PRIMARY KEY, place TEXT NOT NULL, category TEXT NOT NULL DEFAULT 'Personal',
      lat REAL, lng REAL, at TEXT NOT NULL, duration REAL, notes TEXT NOT NULL DEFAULT '')''')
    # Upgrade databases created by earlier project versions.
    cols={r['name'] for r in db.execute('PRAGMA table_info(visits)')}
    for name,ddl in [('duration','REAL'),('notes',"TEXT NOT NULL DEFAULT ''")]:
        if name not in cols: db.execute(f'ALTER TABLE visits ADD COLUMN {name} {ddl}')
    db.commit(); return db

def all_visits():
    db=connect(); rows=[dict(r) for r in db.execute('SELECT * FROM visits ORDER BY at ASC,id ASC')]; db.close(); return rows

def haversine(a,b):
    r=6371; p=math.pi/180; dlat=(b[0]-a[0])*p; dlon=(b[1]-a[1])*p
    x=math.sin(dlat/2)**2+math.cos(a[0]*p)*math.cos(b[0]*p)*math.sin(dlon/2)**2
    return 2*r*math.asin(math.sqrt(x))
def feature(candidate, dt, history, origin):
    counts={v['place'].casefold():0 for v in history}
    for v in history: counts[v['place'].casefold()]=counts.get(v['place'].casefold(),0)+1
    distance=haversine(origin,(candidate['lat'],candidate['lng'])) if origin else 0
    return [math.sin(2*math.pi*dt.hour/24),math.cos(2*math.pi*dt.hour/24),dt.weekday()/6,
      int(dt.weekday()>=5),min(counts.get(candidate['name'].casefold(),0),20)/20,
      candidate['lat']/90,candidate['lng']/180,min(distance,100)/100]

def build_rf(history):
    if RandomForestClassifier is None: return None
    known=[v for v in history if any(d['name'].casefold()==v['place'].casefold() for d in DESTINATIONS)]
    labels={d['name'] for d in DESTINATIONS}
    if len(known)<5 or len({v['place'].casefold() for v in known})<2: return None
    X=[]; y=[]
    for i,v in enumerate(known):
        dt=parse_dt(v['at']); prior=known[:i]
        prev=prior[-1] if prior else None
        origin=(prev['lat'],prev['lng']) if prev and prev.get('lat') is not None and prev.get('lng') is not None else None
        for d in DESTINATIONS:
            X.append(feature(d,dt,prior,origin)); y.append(1 if d['name'].casefold()==v['place'].casefold() else 0)
    model=RandomForestClassifier(n_estimators=160,max_depth=8,min_samples_leaf=1,class_weight='balanced',random_state=42)
    model.fit(X,y); return model

def rf_scores(model, history, dt, origin):
    if model is None: return {}
    prior=[v for v in history if parse_dt(v['at']) < dt]
    out={}
    for d in DESTINATIONS:
        probs=model.predict_proba([feature(d,dt,prior,origin)])[0]
        out[d['name']]=float(probs[list(model.classes_).index(1)]) if 1 in model.classes_ else 0.0
    return out

def markov_scores(history):
    """First-order Markov transition probabilities from observed consecutive visits."""
    counts={}; totals={}
    for a,b in zip(history,history[1:]):
        src=a['place'].casefold(); dst=b['place']
        counts.setdefault(src,{})[dst]=counts.setdefault(src,{}).get(dst,0)+1
        totals[src]=totals.get(src,0)+1
    if not history: return {}
    last=history[-1]['place'].casefold(); row=counts.get(last,{})
    if not row:
        # Unconditional empirical next-location distribution is still Markov cold-start
        # smoothing: transitions observed anywhere, not fabricated scores.
        row={}
        for group in counts.values():
            for name,n in group.items(): row[name]=row.get(name,0)+n
    total=sum(row.values())
    return {name:n/total for name,n in row.items()} if total else {}

def chronological_evaluation(history):
    """Evaluate both models on the same fixed chronological holdout.

    RF and Markov parameters are fitted only on the earliest 80%. The last
    observed visit's coordinates may be used as the next-step origin because
    that visit precedes the target and would be known at prediction time.
    """
    known=[v for v in sorted(history,key=lambda v:(v.get('at',''),v.get('id',''))) if any(d['name'].casefold()==v['place'].casefold() for d in DESTINATIONS)]
    n=len(known); split=max(1,int(n*.8)) if n>1 else n
    train,test=known[:split],known[split:]
    empty=lambda: {"top1_accuracy":None,"top3_accuracy":None,"mean_reciprocal_rank":None,"coverage":0.0,"evaluated":0,"status":"insufficient_data"}
    result={"split":{"training":len(train),"testing":len(test),"method":"chronological 80/20; fixed earliest-visit training set and latest-visit holdout"},"random_forest":empty(),"markov_chain":empty()}
    if len(train)<5 or not test: return result
    rf=build_rf(train)
    model_specs=[("random_forest",rf), ("markov_chain",True)]
    for key,available in model_specs:
        if key=='random_forest' and available is None:
            result[key]['status']='requires_scikit_learn_and_more_class_variety'; continue
        top1=[]; top3=[]; reciprocal=[]
        for j,target in enumerate(test):
            preceding=known[:split+j]
            prev=preceding[-1] if preceding else None
            origin=(prev['lat'],prev['lng']) if prev and prev.get('lat') is not None and prev.get('lng') is not None else None
            if key=='random_forest':
                scores=rf_scores(rf,train,parse_dt(target['at']),origin)
            else:
                scores=markov_scores(train)
            ranking=sorted(scores,key=scores.get,reverse=True)
            if not ranking: continue
            target_name=target['place'].casefold()
            rank=next((i+1 for i,name in enumerate(ranking) if name.casefold()==target_name),None)
            top1.append(rank==1); top3.append(rank is not None and rank<=3); reciprocal.append(1/rank if rank else 0.0)
        evaluated=len(top1)
        if evaluated:
            result[key].update(top1_accuracy=round(sum(top1)/evaluated,4),top3_accuracy=round(sum(top3)/evaluated,4),mean_reciprocal_rank=round(sum(reciprocal)/evaluated,4),coverage=round(evaluated/len(test),4),evaluated=evaluated,status='evaluated')
        else:
            result[key]['status']='no_observed_transitions' if key=='markov_chain' else 'no_valid_predictions'
    return result

def recommendations(history, top_k=3, origin=None, when=None):
    history=sorted(history,key=lambda v:(v.get('at',''),v.get('id','')))
    dt=parse_dt(when); rf=build_rf(history); rf_raw=rf_scores(rf,history,dt,origin)
    mk_raw=markov_scores(history)
    counts={}
    for v in history: counts[v['place'].casefold()]=counts.get(v['place'].casefold(),0)+1
    output={}
    for key,raw in [('random_forest',rf_raw),('markov_chain',mk_raw)]:
        ranked=[]
        for d in DESTINATIONS:
            score=raw.get(d['name'],0.0)
            dist=round(haversine(origin,(d['lat'],d['lng'])),2) if origin else None
            ranked.append({**d,'score':round(score,5),'confidence':round(score*100,1),'distance_km':dist,'visits':counts.get(d['name'].casefold(),0)})
        ranked.sort(key=lambda x:(x['score'],-(x['distance_km'] if x['distance_km'] is not None else 0)),reverse=True)
        output[key]={"trained":bool(rf) if key=='random_forest' else bool(mk_raw),"method":"Random Forest classifier" if key=='random_forest' else "First-order Markov transition model","recommendations":ranked[:max(1,min(int(top_k),10))]}
    return output

app = Flask(__name__)

@app.after_request
def cors(response):
    response.headers["Access-Control-Allow-Origin"] = os.getenv("CORS_ORIGIN", "*")
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
    return response

@app.get('/api/health')
def health():
    db=connect(); db.execute('SELECT 1'); db.close()
    return jsonify({"status":"ok","database":"SQLite","database_path":str(DB_PATH),"ml":{"random_forest":RandomForestClassifier is not None,"markov_chain":True}})

@app.get('/api/history')
def history(): return jsonify({"history":list(reversed(all_visits()))})

@app.get('/api/models')
def models():
    h=all_visits(); return jsonify({"evaluation":chronological_evaluation(h),"models":recommendations(h,5),"visit_count":len(h)})

@app.get('/api/analytics')
def analytics():
    h=all_visits(); freq={}
    for v in h: freq[v['place']]=freq.get(v['place'],0)+1
    return jsonify({"total_visits":len(h),"unique_places":len(freq),"frequencies":sorted([{"place":k,"count":v} for k,v in freq.items()],key=lambda x:x['count'],reverse=True),"evaluation":chronological_evaluation(h)})

def payload():
    p=request.get_json(silent=True)
    if not isinstance(p,dict): raise ValueError('Request body must be a JSON object.')
    return p

def coordinates(p):
    lat,lng=p.get('lat'),p.get('lng')
    if (lat is None)!=(lng is None): raise ValueError('Provide both latitude and longitude.')
    if lat is None: return None,None
    lat,lng=float(lat),float(lng)
    if not (-90<=lat<=90 and -180<=lng<=180): raise ValueError('GPS coordinates are out of range.')
    return lat,lng

def origin_coordinates(value):
    if value is None: return None
    if not isinstance(value,(list,tuple)) or len(value)!=2: raise ValueError('location must be [latitude, longitude] or null.')
    lat,lng=float(value[0]),float(value[1])
    if not (-90<=lat<=90 and -180<=lng<=180): raise ValueError('Invalid current GPS coordinates.')
    return (lat,lng)

@app.post('/api/visits')
def create_visit():
    try:
        p=payload(); place=str(p.get('place') or p.get('destination') or '').strip()
        if not place: raise ValueError('Destination name is required.')
        lat,lng=coordinates(p); at=parse_dt(p.get('at') or p.get('datetime') or now_local().isoformat()).isoformat()
        duration=float(p['duration']) if p.get('duration') not in (None,'') else None
        if duration is not None and duration<0: raise ValueError('Duration cannot be negative.')
        vid=str(p.get('id') or f'visit-{uuid.uuid4().hex}')
        db=connect(); db.execute('INSERT INTO visits(id,place,category,lat,lng,at,duration,notes) VALUES(?,?,?,?,?,?,?,?)',(vid,place,str(p.get('category') or 'Personal'),lat,lng,at,duration,str(p.get('notes') or ''))); db.commit(); row=dict(db.execute('SELECT * FROM visits WHERE id=?',(vid,)).fetchone()); db.close()
        return jsonify({"visit":row}),201
    except (ValueError,TypeError,sqlite3.IntegrityError) as e: return jsonify({"error":str(e)}),400

@app.put('/api/visits/<path:vid>')
def update_visit(vid):
    try:
        p=payload(); place=str(p.get('place') or '').strip()
        if not place: raise ValueError('Destination name is required.')
        lat,lng=coordinates(p); at=parse_dt(p.get('at')).isoformat()
        duration=float(p['duration']) if p.get('duration') not in (None,'') else None
        if duration is not None and duration<0: raise ValueError('Duration cannot be negative.')
        db=connect(); cur=db.execute('UPDATE visits SET place=?,category=?,lat=?,lng=?,at=?,duration=?,notes=? WHERE id=?',(place,p.get('category') or 'Personal',lat,lng,at,duration,p.get('notes') or '',vid)); db.commit(); row=db.execute('SELECT * FROM visits WHERE id=?',(vid,)).fetchone(); db.close()
        if not cur.rowcount: return jsonify({"error":"Visit not found"}),404
        return jsonify({"visit":dict(row)})
    except (ValueError,TypeError) as e: return jsonify({"error":str(e)}),400

@app.delete('/api/visits/<path:vid>')
def delete_visit(vid):
    db=connect(); cur=db.execute('DELETE FROM visits WHERE id=?',(vid,)); db.commit(); db.close()
    return (jsonify({"deleted":True}),200) if cur.rowcount else (jsonify({"deleted":False}),404)

@app.delete('/api/history')
def clear_history():
    db=connect(); db.execute('DELETE FROM visits'); db.commit(); db.close(); return jsonify({"status":"cleared"})

@app.post('/api/predict')
def predict():
    try:
        p=payload(); origin=origin_coordinates(p.get('location'))
        dt=parse_dt(p.get('at') or now_local().isoformat()); h=all_visits()
        return jsonify({"models":recommendations(h,p.get('top_k',5),origin,dt.isoformat()),"evaluation":chronological_evaluation(h),"context":{"time":dt.isoformat(),"weekday":dt.strftime('%A'),"location_available":origin is not None},"message":"Predictions use recorded visit history. Markov rankings require observed transitions; Random Forest rankings require sufficient labelled visits."})
    except (ValueError,TypeError) as e: return jsonify({"error":str(e)}),400

@app.post('/api/recommendations')
def recs():
    try:
        p=payload(); h=all_visits(); origin=origin_coordinates(p.get('location'))
        m=recommendations(h,p.get('top_k',3),origin,now_local().isoformat())
        return jsonify({"recommendations":m['random_forest']['recommendations'],"models":m,"trained":m['random_forest']['trained'],"model":"RandomForestClassifier" if m['random_forest']['trained'] else "cold_start"})
    except (ValueError,TypeError) as e: return jsonify({"error":str(e)}),400

@app.post('/api/sync')
def sync():
    try:
        hist=payload().get('history',[])
        if not isinstance(hist,list): raise ValueError('history must be an array')
        db=connect()
        for item in hist:
            if not isinstance(item,dict) or not str(item.get('place','')).strip(): continue
            lat,lng=coordinates(item); vid=str(item.get('id') or f'visit-{uuid.uuid4().hex}')
            db.execute('INSERT OR IGNORE INTO visits(id,place,category,lat,lng,at,duration,notes) VALUES(?,?,?,?,?,?,?,?)',(vid,str(item['place']).strip(),item.get('category') or 'Personal',lat,lng,parse_dt(item.get('at')).isoformat(),item.get('duration'),item.get('notes') or ''))
        db.commit(); count=db.execute('SELECT COUNT(*) FROM visits').fetchone()[0]; db.close()
        return jsonify({"status":"synced","saved":count})
    except (ValueError,TypeError,sqlite3.IntegrityError) as e: return jsonify({"error":str(e)}),400

@app.errorhandler(404)
def not_found(_): return jsonify({"error":"Not found"}),404

if __name__=='__main__':
    connect().close(); print(f'NextPath Flask API running at http://{HOST}:{PORT}')
    print('Random Forest:', 'enabled' if RandomForestClassifier else 'install scikit-learn')
    app.run(host=HOST,port=PORT,threaded=True)
