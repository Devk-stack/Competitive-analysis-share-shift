import re, os, duckdb
HERE=os.path.dirname(os.path.abspath(__file__))
def run():
    raw=os.path.join(HERE,"data_raw","deals.csv")
    sql=open(os.path.join(HERE,"queries.sql")).read().replace("{raw}",raw)
    Q={m.group(1):m.group(2).strip().rstrip(";") for m in re.finditer(r"-- name: (\w+)\n(.*?)(?=\n-- name:|\Z)",sql,re.S)}
    con=duckdb.connect(); con.sql("create table clean as "+Q.pop("clean")); out={n:con.sql(q).df() for n,q in Q.items()}; return out
