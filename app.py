import os

import pandas as pd
from flask import Flask, jsonify, render_template, request
from sqlalchemy import URL, create_engine, text

app = Flask(__name__)
engine = create_engine(URL.create(
    "mysql+pymysql",
    username=os.getenv("DB_USER", "root"),
    password=os.getenv("DB_PASSWORD", ""),
    host=os.getenv("DB_HOST", "localhost"),
    database=os.getenv("DB_NAME", "ds_salary"),
))

LABELS = {
    "experience_code": {"EN": "Entry", "MI": "Mid", "SE": "Senior", "EX": "Executive"},
    "size_code": {"S": "Small", "M": "Medium", "L": "Large"},
    "remote_ratio": {0: "On-site", 50: "Hybrid", 100: "Remote"},
}

BASE = """
FROM salary_record sr
JOIN salary_amount sa ON sr.amount_id = sa.id
JOIN job_title jt ON sr.job_title_id = jt.id
"""


def load(args):
    where, params = [], {}
    for name, column in [("year", "sa.work_year"), ("level", "sr.experience_code"),
                         ("category", "jt.category")]:
        if args.get(name):
            where.append(f"{column} = :{name}")
            params[name] = args[name]
    if args.get("title"):
        where.append("jt.title LIKE :title")
        params["title"] = f"%{args['title']}%"
    sql = ("SELECT sa.work_year, sa.salary_in_usd AS usd, jt.title, jt.category, "
           "sr.experience_code, sr.size_code, sr.remote_ratio, sr.location_code "
           + BASE + (" WHERE " + " AND ".join(where) if where else ""))
    with engine.connect() as con:
        df = pd.read_sql(text(sql), con, params=params)
    df["usd"] = df.usd.astype(float)
    return df.replace(LABELS)


def summary(df, column, min_count=1, top=None, by_value=True):
    g = df.groupby(column).usd.agg(["count", "mean", "median"])
    g = g[g["count"] >= min_count]
    if by_value:
        g = g.sort_values("median", ascending=False)
    if top:
        g = g.head(top)
    return [{"label": str(k), "count": int(r["count"]), "mean": round(r["mean"]),
             "median": round(r["median"])} for k, r in g.iterrows()]


@app.get("/")
def index():
    with engine.connect() as con:
        years = con.execute(text("SELECT DISTINCT work_year FROM salary_amount ORDER BY 1")).scalars().all()
        cats = con.execute(text("SELECT DISTINCT category FROM job_title ORDER BY 1")).scalars().all()
    return render_template("index.html", years=years, categories=cats,
                           levels=LABELS["experience_code"])


@app.get("/api/analysis")
def analysis():
    df = load(request.args)
    if df.empty:
        return jsonify(count=0)
    return jsonify(
        count=len(df),
        median=round(df.usd.median()),
        mean=round(df.usd.mean()),
        charts={
            "Salary by year": summary(df, "work_year", by_value=False),
            "Salary by experience": summary(df, "experience_code"),
            "Salary by job category": summary(df, "category"),
            "Salary by company size": summary(df, "size_code"),
            "Salary by work arrangement": summary(df, "remote_ratio"),
            "Top job titles (30+ records)": summary(df, "title", 30, 10),
            "Top company countries (30+ records)": summary(df, "location_code", 30, 10),
        },
        records=df.nlargest(50, "usd")[["work_year", "title", "experience_code",
                                        "size_code", "remote_ratio", "location_code",
                                        "usd"]].values.tolist(),
    )


if __name__ == "__main__":
    app.run()
