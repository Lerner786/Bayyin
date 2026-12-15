import sys, csv, json, sqlite3, datetime
csv.field_size_limit(10**9)
KEEP_CAT={"en:beverages","en:salts","en:condiments","en:seasonings","en:sauces","en:stocks","en:broths","en:soy-sauces","en:fish-sauces"}
NUT=["fat_100g","saturated-fat_100g","sugars_100g","salt_100g","sodium_100g"]
import os
if os.path.exists(sys.argv[1]): os.remove(sys.argv[1])
db=sqlite3.connect(sys.argv[1]); db.execute("PRAGMA journal_mode=OFF")
db.execute("CREATE TABLE products(code TEXT PRIMARY KEY, json TEXT NOT NULL) WITHOUT ROWID")
db.execute("CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT)")
r=csv.reader(sys.stdin, delimiter='\t', quoting=csv.QUOTE_NONE)
h=next(r); ix={k:i for i,k in enumerate(h)}
total=au=withIng=0
rows=[]
for row in r:
    total+=1
    if len(row)<len(h): continue
    if "en:australia" not in row[ix["countries_tags"]].split(","): continue
    code=row[ix["code"]].strip()
    if not code.isdigit(): continue
    while len(code)>13 and code[0]=="0": code=code[1:]
    if len(code)==12: code="0"+code
    p={}
    for k in ("product_name","generic_name","brands","ingredients_text"):
        v=row[ix[k]].strip()
        if v: p[k]=v
    al=[t for t in row[ix["allergens"]].split(",") if t]
    if al: p["allergens_tags"]=al
    tr=[t for t in row[ix["traces_tags"]].split(",") if t.startswith("en:")]
    if tr: p["traces_tags"]=tr
    lb=[t for t in row[ix["labels_tags"]].split(",") if "halal" in t]
    if lb: p["labels_tags"]=lb
    ct=[t for t in row[ix["categories_tags"]].split(",") if t in KEEP_CAT]
    if ct: p["categories_tags"]=ct
    n={}
    for k in NUT:
        v=row[ix[k]].strip()
        if v:
            try: n[k]=round(float(v),3)
            except: pass
    if n: p["nutriments"]=n
    if not ("product_name" in p or "ingredients_text" in p): continue
    au+=1; withIng+= "ingredients_text" in p
    rows.append((code,json.dumps(p,ensure_ascii=False,separators=(",",":"))))
    if len(rows)>=5000: db.executemany("INSERT OR REPLACE INTO products VALUES(?,?)",rows); rows=[]
db.executemany("INSERT OR REPLACE INTO products VALUES(?,?)",rows)
db.execute("INSERT INTO meta VALUES('snapshot',?)",(sys.argv[2],))
db.execute("INSERT INTO meta VALUES('source','Open Food Facts contributors, ODbL 1.0, https://world.openfoodfacts.org')")
db.commit(); db.execute("VACUUM"); db.close()
print(f"rows scanned {total}, australian kept {au}, with ingredients {withIng}")
