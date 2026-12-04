"""
Övning 2b, del 2 – Simulera underhållsstrategier på testmotorerna.

Strategier (en händelse per motor: antingen planerat byte eller haveri):
 1) Kör tills haveri.
 2) Byt vid fast cykel = 10:e percentilen av livslängden (från träningsmotorerna).
 3) Byt första cykeln då modellens P(fail_20) >= tröskel.

Kostnad: planerat byte 10 000 kr, haveri 100 000 kr.
Bortkastade cykler = true_rul när motorn byts (livslängd som aldrig användes).

Tröskeln för strategi 3 väljs på TRÄNINGSmotorerna (med korsvalidering per motor),
och utvärderas sedan på testmotorerna. Att välja tröskeln direkt på test vore fusk:
då har vi tittat på facit.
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
from sklearn.model_selection import GroupKFold

sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).parent
FIG = HERE / "figurer"
FIG.mkdir(exist_ok=True)
HORISONT = 20
KOSTNAD_BYTE = 10_000
KOSTNAD_HAVERI = 100_000
TROSKLAR = [0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9, 0.95, 0.98, 0.99, 0.995, 0.999]


def rubrik(text):
    print("\n" + "=" * 78)
    print(f" {text}")
    print("=" * 78)


def kr(v):
    return f"{v:,.0f} kr".replace(",", " ")


# ---------------------------------------------------------------- Data och modell (som i fail20_modell.py)
cols = ["unit", "cycle", "op1", "op2", "op3"] + [f"s{i}" for i in range(1, 22)]
df = pd.read_csv(HERE / "train_FD001.txt", sep=r"\s+", header=None, names=cols)
df["true_rul"] = df.groupby("unit")["cycle"].transform("max") - df["cycle"]
df["fail_20"] = (df["true_rul"] <= HORISONT).astype(int)

test_units = [int(u) for u in df.unit.unique() if u % 5 == 0]
train = df[~df.unit.isin(test_units)].copy()
test = df[df.unit.isin(test_units)].copy()
features = [s for s in [f"s{i}" for i in range(1, 22)] if train[s].nunique() > 2]


def ny_modell():
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))


model = ny_modell().fit(train[features], train.fail_20)
test["p"] = model.predict_proba(test[features])[:, 1]

# Sannolikheter för träningsmotorerna som modellen INTE tränats på (5-faldig korsvalidering per motor)
train["p"] = np.nan
for tr_idx, va_idx in GroupKFold(n_splits=5).split(train, groups=train.unit):
    m = ny_modell().fit(train.iloc[tr_idx][features], train.iloc[tr_idx].fail_20)
    train.iloc[va_idx, train.columns.get_loc("p")] = m.predict_proba(train.iloc[va_idx][features])[:, 1]

livslangd_train = train.groupby("unit").cycle.max()
FAST_CYKEL = int(np.percentile(livslangd_train, 10))


# ---------------------------------------------------------------- Simulering
def simulera(data, byt_vid):
    """byt_vid(g) -> cykel då motorn byts, eller None (kör till haveri).
    Returnerar en rad per motor."""
    rader = []
    for u, g in data.groupby("unit"):
        liv = int(g.cycle.max())
        c = byt_vid(g)
        if c is not None and c < liv:  # byte före sista cykeln = planerat byte
            rader.append({"unit": u, "livslängd": liv, "bytt_vid": c, "haveri": 0,
                          "bortkastat": liv - c, "kostnad": KOSTNAD_BYTE})
        else:
            rader.append({"unit": u, "livslängd": liv, "bytt_vid": liv, "haveri": 1,
                          "bortkastat": 0, "kostnad": KOSTNAD_HAVERI})
    return pd.DataFrame(rader)


def kor_till_haveri(g):
    return None


def fast_cykel(g):
    return FAST_CYKEL


def risk_troskel(t):
    def f(g):
        larm = g.loc[g.p >= t, "cycle"]
        return int(larm.iloc[0]) if len(larm) else None
    return f


def summera(r):
    return {
        "Haverier": int(r.haveri.sum()),
        "Planerade byten": int((1 - r.haveri).sum()),
        "Total kostnad": int(r.kostnad.sum()),
        "Bortkastade cykler": int(r.bortkastat.sum()),
        "Bortkastat/motor": r.bortkastat.mean(),
        "Använda cykler": int(r.bytt_vid.sum()),
        "Kr per använd cykel": r.kostnad.sum() / r.bytt_vid.sum(),
    }


def tabell(sum_dict):
    t = pd.DataFrame(sum_dict).T
    ut = pd.DataFrame(index=t.index)
    ut["Haverier"] = t["Haverier"].astype(int)
    ut["Planerade"] = t["Planerade byten"].astype(int)
    ut["Total kostnad"] = t["Total kostnad"].map(kr)
    ut["Bortkastade cykler"] = t["Bortkastade cykler"].astype(int)
    ut["Bortk./motor"] = t["Bortkastat/motor"].map(lambda v: f"{v:.1f}")
    ut["Kr/använd cykel"] = t["Kr per använd cykel"].map(lambda v: f"{v:.0f}")
    return ut


# ---------------------------------------------------------------- 1. Välj tröskel på träningsmotorerna
rubrik("1. VAL AV TRÖSKEL – PÅ TRÄNINGSMOTORERNA (korsvaliderade sannolikheter)")
trosk_train = {f"p >= {t:g}": summera(simulera(train, risk_troskel(t))) for t in TROSKLAR}
print(tabell(trosk_train).to_string())
# Billigast = lägst total kostnad. Vid lika kostnad: minst bortkastade cykler.
def rang(d):
    return lambda k: (d[k]["Total kostnad"], d[k]["Bortkastade cykler"])


bast_namn = min(trosk_train, key=rang(trosk_train))
BAST_T = float(bast_namn.split(">=")[1])
print(f"\nBilligast på träningsmotorerna: tröskel {BAST_T:g} "
      f"({kr(trosk_train[bast_namn]['Total kostnad'])} för {train.unit.nunique()} motorer)")

# ---------------------------------------------------------------- 2. Alla trösklar på test (för insyn)
rubrik("2. ALLA TRÖSKLAR PÅ TESTMOTORERNA (endast för att se känsligheten)")
trosk_test = {f"p >= {t:g}": summera(simulera(test, risk_troskel(t))) for t in TROSKLAR}
print(tabell(trosk_test).to_string())
bast_test = min(trosk_test, key=rang(trosk_test))
print(f"\nBilligast i efterhand på test: {bast_test}. Den siffran är något optimistisk,"
      f"\neftersom den är vald med facit. Därför används tröskeln från träningen nedan.")

# ---------------------------------------------------------------- 3. Strategijämförelse på test
strategier = {
    "1) Kör tills haveri": simulera(test, kor_till_haveri),
    f"2) Fast byte vid cykel {FAST_CYKEL}": simulera(test, fast_cykel),
    f"3) Risk p >= {BAST_T:g}": simulera(test, risk_troskel(BAST_T)),
}
sammanf = {k: summera(v) for k, v in strategier.items()}

rubrik(f"3. STRATEGIER PÅ DE {test.unit.nunique()} TESTMOTORERNA")
print(f"Planerat byte {kr(KOSTNAD_BYTE)}, haveri {kr(KOSTNAD_HAVERI)}.")
print(f"Fast cykel {FAST_CYKEL} = 10:e percentilen av träningsmotorernas livslängd.\n")
print(tabell(sammanf).to_string())

billigast = min(sammanf, key=rang(sammanf))
print(f"\nBilligast: {billigast}  ->  {kr(sammanf[billigast]['Total kostnad'])}")
for k, v in sammanf.items():
    if k != billigast:
        print(f"  sparar {kr(v['Total kostnad'] - sammanf[billigast]['Total kostnad'])} jämfört med {k}")

print("\nPer motor (cykel då motorn togs ur drift, H = haveri):")
per_motor = pd.DataFrame({"livslängd": strategier["1) Kör tills haveri"].set_index("unit")["livslängd"]})
for k, v in strategier.items():
    v = v.set_index("unit")
    per_motor[k.split(")")[0] + ")"] = [f"{c}{' H' if h else ''}" for c, h in zip(v.bytt_vid, v.haveri)]
print(per_motor.to_string())

print("""
Att tänka på:
 - Kör tills haveri: noll bortkastade cykler, men varje motor kostar 100 000 kr.
 - Fast cykel: billig per byte, men slänger mycket livslängd på motorer som håller
   länge, och kan ändå inte förhindra haverier hos de som går sönder tidigt.
 - Risk-tröskel: anpassar sig efter varje motors faktiska slitage. Alla trösklar
   upp till 0.99 ger noll haverier, så kostnaden är densamma och skillnaden ligger
   i bortkastade cykler. Högre tröskel = mindre slöseri, ända tills den blir för
   sen: redan vid 0.995 börjar motorer haverera, och varje haveri kostar lika
   mycket som 10 byten. Den billigaste tröskeln ligger alltså precis vid kanten.
   I praktiken är det klokt att välja lite lägre (t.ex. 0.9-0.95) som säkerhets-
   marginal: det kostar några extra bortkastade cykler per motor men skyddar mot
   att nya motorer beter sig lite annorlunda än de vi testat på.
 - Simuleringen räknar en händelse per motor. Strategier som byter tidigt använder
   färre cykler totalt, så kolumnen "Kr/använd cykel" är ett rättvisare mått på
   lång sikt (då en ny motor sätts in efter varje byte).""")

# ---------------------------------------------------------------- Grafer
plt.rcParams.update({"figure.dpi": 120, "axes.spines.top": False, "axes.spines.right": False})
BLA, ORANGE, GRA, GRON = "#2a6fdb", "#e07b39", "#888888", "#2e9d5b"

# 7. Kostnad mot tröskel
fig, ax1 = plt.subplots(figsize=(8, 4.5))
n_tr, n_te = train.unit.nunique(), test.unit.nunique()
pos = np.arange(len(TROSKLAR))  # jämna avstånd, annars trycks 0.9-0.999 ihop
ax1.plot(pos, [trosk_train[f"p >= {t:g}"]["Total kostnad"] / n_tr for t in TROSKLAR],
         "o-", color=GRA, label="Träning (korsvaliderat)")
ax1.plot(pos, [trosk_test[f"p >= {t:g}"]["Total kostnad"] / n_te for t in TROSKLAR],
         "o-", color=BLA, lw=2, label="Test")
ax1.axvline(TROSKLAR.index(BAST_T), color=BLA, ls=":", lw=1)
ax1.annotate(f"vald tröskel {BAST_T:g}", (TROSKLAR.index(BAST_T), 100_000), fontsize=8,
             xytext=(-4, -4), textcoords="offset points", va="top", ha="right")
ax1.set_xticks(pos, [f"{t:g}" for t in TROSKLAR], fontsize=8)
for k, färg in [(list(sammanf)[0], ORANGE), (list(sammanf)[1], GRON)]:
    ax1.axhline(sammanf[k]["Total kostnad"] / n_te, color=färg, ls="--", lw=1.2, label=f"{k} (test)")
ax1.set(xlabel="Tröskel för P(fail_20)", ylabel="Kostnad per motor (kr)",
        title="Strategi 3: kostnad per motor beroende på tröskel")
ax1.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v/1000:.0f} tkr"))
ax1.legend(frameon=False, fontsize=8, loc="center left")
fig.tight_layout(); fig.savefig(FIG / "7_kostnad_vs_troskel.png"); plt.close(fig)

# 8. Avvägning haverier vs bortkastade cykler (test)
fig, ax = plt.subplots(figsize=(7, 4.5))
xs = [trosk_test[f"p >= {t:g}"]["Bortkastat/motor"] for t in TROSKLAR]
ys = [trosk_test[f"p >= {t:g}"]["Haverier"] for t in TROSKLAR]
ax.plot(xs, ys, "o-", color=BLA, label="Risk-tröskel")
for i, (t, x, y) in enumerate(zip(TROSKLAR, xs, ys)):
    ax.annotate(f"{t:g}", (x, y), xytext=(0, 7 if i % 2 else -12), textcoords="offset points",
                fontsize=7, ha="center")
for k, färg in [(list(sammanf)[0], ORANGE), (list(sammanf)[1], GRON)]:
    ax.plot(sammanf[k]["Bortkastat/motor"], sammanf[k]["Haverier"], "s", ms=9, color=färg, label=k)
ax.set_ylim(-1.5, 21)
ax.set(xlabel="Bortkastade cykler per motor", ylabel=f"Antal haverier (av {n_te})",
       title="Avvägning: haverier mot bortkastad livslängd (test)")
ax.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(FIG / "8_haverier_vs_bortkastat.png"); plt.close(fig)

# 9. Strategijämförelse
fig, axes = plt.subplots(1, 3, figsize=(12, 4))
namn = list(sammanf)
korta = ["Kör till\nhaveri", f"Fast\ncykel {FAST_CYKEL}", f"Risk\np ≥ {BAST_T:g}"]
färger = [ORANGE, GRON, BLA]
for ax, (nyckel, titel, f) in zip(axes, [
        ("Total kostnad", "Total kostnad", lambda v: f"{v/1000:.0f} tkr"),
        ("Haverier", "Antal haverier", lambda v: f"{v:.0f}"),
        ("Bortkastade cykler", "Bortkastade cykler", lambda v: f"{v:.0f}")]):
    v = [sammanf[n][nyckel] for n in namn]
    b = ax.bar(korta, v, color=färger)
    ax.bar_label(b, labels=[f(x) for x in v], fontsize=9)
    ax.set_title(titel)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
fig.suptitle(f"Underhållsstrategier på {n_te} testmotorer (byte 10 tkr, haveri 100 tkr)")
fig.tight_layout(); fig.savefig(FIG / "9_strategier.png"); plt.close(fig)

rubrik("SPARADE GRAFER")
for p in ["7_kostnad_vs_troskel.png", "8_haverier_vs_bortkastat.png", "9_strategier.png"]:
    print(f"  {FIG / p}")
