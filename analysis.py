"""Run with python analysis.py. All paths are relative to this script."""
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
raw = pd.read_csv(ROOT / "googleplaystore.csv")
print(raw.head().to_string(), raw.dtypes, raw.shape, raw.memory_usage(deep=True).sum())
print(raw.isna().sum(), raw.Type.value_counts(dropna=False))

# Audit repeated snapshots and reject a shifted record before parsing.
d = raw.drop_duplicates()
bad = ~d.Rating.between(1, 5) & d.Rating.notna()
print(d[bad].T)
d = d.loc[~bad].copy()
for col in ["Category", "Type", "Content Rating", "Genres"]:
    d[col] = d[col].str.strip()
    print(col, d[col].value_counts(dropna=False))
d["Reviews"] = pd.to_numeric(d.Reviews)
d["Price"] = pd.to_numeric(d.Price.str.removeprefix("$"))
d["Installs"] = pd.to_numeric(d.Installs.str.replace(r"[,⁺+]", "", regex=True))
d["Type"] = d.Type.fillna(d.Price.map(lambda p: "Paid" if p else "Free"))
d["Last Updated"] = pd.to_datetime(d["Last Updated"], format="%B %d, %Y")
assert (d.Type == np.where(d.Price > 0, "Paid", "Free")).all()
assert d[["Reviews", "Price", "Installs"]].ge(0).all().all()
# Latest update first, then greatest review count. Keep source order for ties.
before = len(d)
d = d.sort_values(["Last Updated", "Reviews"], ascending=False).drop_duplicates("App").copy()
assert d.App.is_unique and d.Rating.dropna().between(1, 5).all()
print(d.describe().T, d.describe(include=["str"]).T, d.isna().sum())

# Feature construction. Unknown device-specific values stay null.
size = d.Size.replace("Varies with device", np.nan)
d["size_mb"] = pd.to_numeric(size.str[:-1]) * size.str[-1].map({"M": 1, "k": .001})
d["android_major"] = d["Android Ver"].str.extract(r"^(\d+)", expand=False).astype("Int64")
d["update_age_days"] = (d["Last Updated"].max() - d["Last Updated"]).dt.days
d["genre_count"] = d.Genres.str.count(";") + 1
d["secondary_genre"] = d.Genres.str.split(";").str[1]
d["log_reviews"] = np.log1p(d.Reviews)
d["reach"] = pd.cut(d.Installs, [-1,999,99999,999999,np.inf],
                    labels=["Under 1k","1k–99k","100k–999k","1M+"])
d["price_band"] = pd.cut(d.Price, [-1,0,2,10,np.inf], labels=["Free","Up to $2","Over $2 to $10","Over $10"])
d["review_percentile"] = d.groupby("Category").Reviews.rank(pct=True)
d["rating_gap"] = d.Rating - d.groupby("Category").Rating.transform("median")
d["reviews_per_1k_floor"] = 1000*d.Reviews/d.Installs.replace(0, np.nan)
features = d.iloc[:,13:]
print(features.dtypes, features.isna().sum(), features.describe().T)
assert d.size_mb.isna().equals(size.isna()) and d.size_mb.dropna().gt(0).all()
assert d.android_major.dropna().between(1,8).all()
assert d.android_major.isna().equals(d["Android Ver"].fillna("Varies with device").eq("Varies with device"))
assert d.update_age_days.min()==0 and d.genre_count.between(1,2).all()
assert d.secondary_genre.isna().equals(d.genre_count.eq(1))
assert d.review_percentile.between(0,1).all() and np.allclose(np.expm1(d.log_reviews),d.Reviews)
assert d.rating_gap.isna().equals(d.Rating.isna()) and d.rating_gap.dropna().abs().le(4).all()
assert d.reviews_per_1k_floor.isna().equals(d.Installs.eq(0))
assert np.isfinite(d.reviews_per_1k_floor.dropna()).all()
assert not d[["reach","price_band"]].isna().any().any()
d.to_csv(ROOT/"processed.csv", index=False, float_format="%.10g")

# Descriptive comparisons and outlier screen
g = d.groupby("reach")
missing = g.Rating.apply(lambda x: x.isna().mean()*100)
types = d.groupby("Type").Installs.median()
cats = d.Category.value_counts()
paid = d.loc[d.Price>0,"Price"]
q1,q3 = paid.quantile([.25,.75])
limit = q3+1.5*(q3-q1)
corr = d[["Rating","Reviews","Installs","size_mb","Price","update_age_days"]].corr(method="spearman")
print(g.Rating.agg(["count","mean","median"]), missing, types, corr)
print(d.groupby(["reach","Type"]).Rating.agg(["count","median"]))
plt.rcParams.update({"axes.spines.top":False,"axes.spines.right":False,"axes.titlelocation":"left",
                     "axes.titleweight":"bold","axes.titlepad":12})
fig,ax = plt.subplots(3,2,figsize=(13,12),layout="constrained")
a,b,c,e,f,h = ax.flat
teal,blue="#087f79","#31528c"
cats.head(7).sort_values().plot.barh(ax=a,color=teal)
a.set(title="Largest categories",xlabel="Titles",ylabel="")
b.hist(d.Rating.dropna(),bins=np.arange(.95,5.1,.2),color=blue,edgecolor="white")
b.set(title="Published ratings",xlabel="Stars",ylabel="Titles")
missing.plot.bar(ax=c,color=teal,rot=0)
c.set(title="Missing ratings by install floor",ylabel="Percent of titles",xlabel="")
for t,color in zip(["Free","Paid"],[teal,blue]):
    part=d[d.Type==t]
    e.scatter(np.log10(1+part.Installs),part.log_reviews,s=8,alpha=.32,label=t,color=color)
e.legend()
e.set(title="Reviews and reach by pricing model",xlabel="log10(1 + install floor)",ylabel="ln(1 + reviews)")
f.boxplot([x.Rating.dropna() for _,x in g],tick_labels=missing.index,flierprops={"markersize":2})
f.set(title="Rating spread by install floor",ylabel="Stars")
h.imshow(corr,cmap="RdBu",vmin=-1,vmax=1,aspect="auto")
labels=["Stars","Reviews","Installs","MB","Price","Age"]
h.set(title="Spearman rank correlations",xticks=range(6),xticklabels=labels,yticks=range(6),yticklabels=labels)
for i,j in np.ndindex(corr.shape):
    v=corr.iloc[i,j]
    h.text(j,i,f"{v:.2f}",ha="center",va="center",color="white" if abs(v)>.6 else "black")
fig.savefig(ROOT/"patterns.png",dpi=155)
print(len(d),before,types,missing,cats.head(),paid.median(),limit,(paid>limit).sum(),paid.max(),d.Rating.median(),d.Rating.ge(4).sum()/d.Rating.count(),d.Rating.isna().sum(),d.Type.value_counts(),d["Last Updated"].max(),corr.round(3).to_string(),g.Rating.std(),d.size_mb.isna().sum(),raw.memory_usage(deep=True).sum())
