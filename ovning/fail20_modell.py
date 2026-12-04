"""
Övning 2b – Förutsäg om en motor havererar inom 20 cykler (CMAPSS FD001).

Steg:
 1. Läs train_FD001.txt och lägg till true_rul och fail_20.
 2. Dela upp per motor: var femte motor (5, 10, 15, ...) blir testmängd.
 3. Välj de sensorer som faktiskt förändras.
 4. Träna logistisk regression.
 5. Jämför med en enkel ålders-regel (cycle >= tröskel).
 6. Visa varför uppdelning per motor är nödvändig (jämför med uppdelning per rad).
 7. Spara grafer som PNG i mappen figurer/.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, roc_curve, confusion_matrix,
)

sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).parent
FIG = HERE / "figurer"
FIG.mkdir(exist_ok=True)
HORISONT = 20


def rubrik(text):
    print("\n" + "=" * 70)
    print(f" {text}")
    print("=" * 70)


# ---------------------------------------------------------------- 1. Data
cols = ["unit", "cycle", "op1", "op2", "op3"] + [f"s{i}" for i in range(1, 22)]
df = pd.read_csv(HERE / "train_FD001.txt", sep=r"\s+", header=None, names=cols)

# true_rul = antal cykler kvar tills motorn havererar (sista cykeln = 0)
df["true_rul"] = df.groupby("unit")["cycle"].transform("max") - df["cycle"]
df["fail_20"] = (df["true_rul"] <= HORISONT).astype(int)
df.to_csv(HERE / "train_FD001_med_rul.csv", index=False)

rubrik("1. DATA")
print(f"Rader: {len(df)}   Motorer: {df.unit.nunique()}")
print(f"Livslängd per motor: min {df.groupby('unit').cycle.max().min()}, "
      f"median {df.groupby('unit').cycle.max().median():.0f}, "
      f"max {df.groupby('unit').cycle.max().max()} cykler")
print(f"Andel rader med fail_20 = 1: {df.fail_20.mean():.1%}")
print("\nExempel (motor 1, sista 3 cyklerna):")
print(df.loc[df.unit == 1, ["unit", "cycle", "true_rul", "fail_20"]].tail(3).to_string(index=False))

# ---------------------------------------------------------------- 2. Split per motor
test_units = [int(u) for u in df.unit.unique() if u % 5 == 0]
train = df[~df.unit.isin(test_units)].copy()
test = df[df.unit.isin(test_units)].copy()

rubrik("2. UPPDELNING PER MOTOR")
print(f"Träning: {train.unit.nunique()} motorer, {len(train)} rader")
print(f"Test:    {test.unit.nunique()} motorer, {len(test)} rader  -> motorer {test_units}")

# ---------------------------------------------------------------- 3. Sensorval
sensorer = [f"s{i}" for i in range(1, 22)]
# En sensor "förändras" om den har fler än 2 olika värden. Konstanta sensorer (1 värde)
# och s6 (bara 2 värden, slumpmässigt hopp) säger inget om slitage.
features = [s for s in sensorer if train[s].nunique() > 2]
borttagna = [s for s in sensorer if s not in features]

rubrik("3. SENSORER SOM FÖRÄNDRAS")
print(f"Används ({len(features)}): {', '.join(features)}")
print(f"Borttagna ({len(borttagna)}): " + ", ".join(f"{s} ({train[s].nunique()} värde{'n' if train[s].nunique() > 1 else ''})" for s in borttagna))

# ---------------------------------------------------------------- 4. Logistisk regression
model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
model.fit(train[features], train.fail_20)
test["p_lr"] = model.predict_proba(test[features])[:, 1]
test["pred_lr"] = (test.p_lr >= 0.5).astype(int)

# ---------------------------------------------------------------- 5. Ålders-regel
# Välj den cykel-tröskel som ger bäst F1 på TRÄNINGSmotorerna (inte på test!)
kandidater = np.arange(50, 360, 1)
f1s = [f1_score(train.fail_20, (train.cycle >= t).astype(int)) for t in kandidater]
alder_trosk = int(kandidater[int(np.argmax(f1s))])
test["pred_alder"] = (test.cycle >= alder_trosk).astype(int)


def matt(y, pred, score):
    tn, fp, fn, tp = confusion_matrix(y, pred).ravel()
    return {
        "Accuracy": accuracy_score(y, pred),
        "Precision": precision_score(y, pred, zero_division=0),
        "Recall": recall_score(y, pred),
        "F1": f1_score(y, pred),
        "ROC AUC": roc_auc_score(y, score),
        "TP": tp, "FP": fp, "FN": fn, "TN": tn,
    }


res = pd.DataFrame({
    "Logistisk regression": matt(test.fail_20, test.pred_lr, test.p_lr),
    f"Ålders-regel (cycle >= {alder_trosk})": matt(test.fail_20, test.pred_alder, test.cycle),
})

rubrik("4-5. RESULTAT PÅ TESTMOTORERNA")
print(f"Ålders-regelns tröskel valdes på träningsmotorerna: cycle >= {alder_trosk}\n")
fmt = res.copy().astype(object)
for r in ["Accuracy", "Precision", "Recall", "F1", "ROC AUC"]:
    fmt.loc[r] = [f"{v:.3f}" for v in res.loc[r]]
for r in ["TP", "FP", "FN", "TN"]:
    fmt.loc[r] = [f"{int(v)}" for v in res.loc[r]]
print(fmt.to_string())
print("\nTP = rätt larm, FP = falskt larm, FN = missat haveri, TN = rätt 'ok'")

# Hur tidigt larmar modellerna per motor? (första cykel med larm, mätt i true_rul)
def forsta_larm(g, kol):
    larm = g[g[kol] == 1]
    return larm.true_rul.iloc[0] if len(larm) else np.nan

per_motor = pd.DataFrame({
    "livslängd": test.groupby("unit").cycle.max(),
    "LR: första larm (RUL)": test.groupby("unit").apply(forsta_larm, "pred_lr", include_groups=False),
    "Ålder: första larm (RUL)": test.groupby("unit").apply(forsta_larm, "pred_alder", include_groups=False),
})
print("\nPer testmotor – hur många cykler före haveri kom första larmet?")
print("(Idealt ~20. Mycket större = för tidigt larm, NaN = inget larm alls)")
print(per_motor.to_string(float_format=lambda v: f"{v:.0f}"))

# ---------------------------------------------------------------- 6. Varför per motor?
# Samma modell, men raderna delas slumpmässigt (motorer hamnar i både train och test).
rad_tr, rad_te = train_test_split(df, test_size=0.2, random_state=0)
m_rad = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
m_rad.fit(rad_tr[features], rad_tr.fail_20)
auc_rad = roc_auc_score(rad_te.fail_20, m_rad.predict_proba(rad_te[features])[:, 1])
delade = len(set(rad_tr.unit) & set(rad_te.unit))

# Samma jämförelse med en "minnesmodell" (1-NN) som är känsligare för läckage
from sklearn.neighbors import KNeighborsClassifier
knn_f = features + ["cycle"]
knn = lambda: make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=1))
f1_knn_motor = f1_score(test.fail_20, knn().fit(train[knn_f], train.fail_20).predict(test[knn_f]))
f1_knn_rad = f1_score(rad_te.fail_20, knn().fit(rad_tr[knn_f], rad_tr.fail_20).predict(rad_te[knn_f]))

rubrik("6. VARFÖR DELA UPP PER MOTOR OCH INTE PER RAD?")
print(f"""\
Varje motor ger 128-362 rader som hänger ihop: cykel 150 och cykel 151 för samma
motor har samma slitagenivå, liknande sensorvärden och nästan samma true_rul.

Om vi delar slumpmässigt per rad hamnar {delade} av 100 motorer i BÅDE träning och test.
Modellen har då redan sett "grannraderna" till varje testrad och kan i princip
känna igen motorn i stället för att lära sig hur slitage ser ut generellt.
Det kallas dataläckage, och det ger för optimistiska resultat.

I verkligheten vill vi förutsäga haveri för en NY motor som modellen aldrig sett.
Det är exakt vad uppdelningen per motor testar: testmotorerna 5, 10, ..., 100 är
helt okända för modellen.

Mätt i den här datan:
                                    per motor (ärlig)   per rad (läckande)
  Logistisk regression, ROC AUC         {res.loc['ROC AUC', 'Logistisk regression']:.3f}              {auc_rad:.3f}
  1-NN (minnesmodell), F1               {f1_knn_motor:.3f}              {f1_knn_rad:.3f}

Skillnaden är liten här eftersom FD001:s råa sensorer är mycket brusiga, så
grannrader liknar inte varandra så mycket. Men den går åt fel håll (läckande
split ser bättre ut), och den kan bli mycket större om man t.ex. glättar
sensorerna med rullande medelvärden, eftersom grannrader då blir nästan identiska. Uppdelning per
motor är därför det enda sättet att få ett resultat man kan lita på.""")

# ---------------------------------------------------------------- 7. Grafer
plt.rcParams.update({"figure.dpi": 120, "axes.spines.top": False, "axes.spines.right": False})
BLA, ORANGE, GRA = "#2a6fdb", "#e07b39", "#888888"

# 7a. ROC-kurvor
fig, ax = plt.subplots(figsize=(6, 5))
for score, namn, färg in [(test.p_lr, "Logistisk regression", BLA), (test.cycle, "Ålder (cycle)", ORANGE)]:
    fpr, tpr, _ = roc_curve(test.fail_20, score)
    ax.plot(fpr, tpr, color=färg, lw=2, label=f"{namn}  AUC={roc_auc_score(test.fail_20, score):.3f}")
ax.plot([0, 1], [0, 1], "--", color=GRA, lw=1)
ax.set(xlabel="Andel falsklarm (FPR)", ylabel="Andel upptäckta haverier (TPR)",
       title="ROC på testmotorerna – fail_20")
ax.legend(loc="lower right", frameon=False)
fig.tight_layout(); fig.savefig(FIG / "1_roc.png"); plt.close(fig)

# 7b. Mått sida vid sida
fig, ax = plt.subplots(figsize=(7, 4))
mått = ["Accuracy", "Precision", "Recall", "F1", "ROC AUC"]
x = np.arange(len(mått)); w = 0.38
for i, (kol, färg) in enumerate(zip(res.columns, [BLA, ORANGE])):
    v = res.loc[mått, kol].astype(float)
    b = ax.bar(x + (i - 0.5) * w, v, w, color=färg, label=kol)
    ax.bar_label(b, fmt="%.2f", fontsize=8)
ax.set_xticks(x, mått); ax.set_ylim(0, 1.25)
ax.set_title("Testmotorer: logistisk regression vs ålders-regel")
ax.legend(frameon=False, loc="upper center", ncol=2, fontsize=8)
fig.tight_layout(); fig.savefig(FIG / "2_matt.png"); plt.close(fig)

# 7c. Förväxlingsmatriser
fig, axes = plt.subplots(1, 2, figsize=(9, 4))
for ax, (pred, namn) in zip(axes, [("pred_lr", "Logistisk regression"),
                                   ("pred_alder", f"Ålder: cycle >= {alder_trosk}")]):
    cm = confusion_matrix(test.fail_20, test[pred])
    ax.imshow(cm, cmap="Blues")
    for (i, j), v in np.ndenumerate(cm):
        ax.text(j, i, f"{v}", ha="center", va="center",
                color="white" if v > cm.max() / 2 else "black", fontsize=12)
    ax.set_xticks([0, 1], ["Pred: ok", "Pred: larm"])
    ax.set_yticks([0, 1], ["Sant: ok", "Sant: ≤20"])
    ax.set_title(namn)
fig.suptitle("Förväxlingsmatriser på testmotorerna")
fig.tight_layout(); fig.savefig(FIG / "3_forvaxling.png"); plt.close(fig)

# 7d. Sannolikhet över tid för några testmotorer
fig, axes = plt.subplots(2, 3, figsize=(12, 6), sharey=True)
for ax, u in zip(axes.flat, test_units[:6]):
    g = test[test.unit == u]
    ax.plot(g.true_rul, g.p_lr, color=BLA, lw=1.5, label="P(fail_20) LR")
    ax.axvline(HORISONT, color="black", ls=":", lw=1, label="true_rul = 20")
    ax.axhline(0.5, color=GRA, ls="--", lw=1, label="Tröskel 0.5")
    alder_rul = g.cycle.max() - alder_trosk
    if alder_rul >= 0:
        ax.axvline(alder_rul, color=ORANGE, lw=1.5, label="Ålders-regeln larmar")
    ax.invert_xaxis()
    ax.set_title(f"Motor {u} (livslängd {g.cycle.max()})", fontsize=10)
    ax.set_xlabel("Cykler kvar (true_rul)")
axes[0, 0].set_ylabel("Sannolikhet"); axes[1, 0].set_ylabel("Sannolikhet")
axes[0, 0].legend(fontsize=7, frameon=False)
fig.suptitle("Modellens sannolikhet för haveri inom 20 cykler – testmotorer")
fig.tight_layout(); fig.savefig(FIG / "4_motorer_over_tid.png"); plt.close(fig)

# 7e. Koefficienter
coef = pd.Series(model[-1].coef_[0], index=features).sort_values()
fig, ax = plt.subplots(figsize=(6, 5))
ax.barh(coef.index, coef.values, color=[BLA if c > 0 else ORANGE for c in coef.values])
ax.axvline(0, color="black", lw=0.8)
ax.set(title="LR-koefficienter (standardiserade sensorer)",
       xlabel="Positiv = högre värde → högre risk")
fig.tight_layout(); fig.savefig(FIG / "5_koefficienter.png"); plt.close(fig)

# 7f. Livslängd – varför ålder räcker dåligt
fig, ax = plt.subplots(figsize=(7, 4))
ax.hist(df.groupby("unit").cycle.max(), bins=20, color=GRA, edgecolor="white")
ax.axvline(alder_trosk, color=ORANGE, lw=2, label=f"Ålders-tröskel {alder_trosk}")
ax.set(title="Livslängd per motor varierar kraftigt", xlabel="Cykler till haveri", ylabel="Antal motorer")
ax.legend(frameon=False)
fig.tight_layout(); fig.savefig(FIG / "6_livslangd.png"); plt.close(fig)

rubrik("7. SPARADE FILER")
print(f"  {HERE / 'train_FD001_med_rul.csv'}")
for p in sorted(FIG.glob("*.png")):
    print(f"  {p}")
