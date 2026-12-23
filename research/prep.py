"""Step 1: load FinAccess 2024, build disability flags, indices, mediators and predictors.

Usage: python prep.py /path/to/2024_Finaccess_Publicdata.sav   -> results/data.pkl
GPS centroids are never loaded.
"""
import sys
import numpy as np, pandas as pd, pyreadstat

WG = ["A24i", "A24ii", "A24iii", "A24iv", "A24v", "A24vi"]
COLS = WG + ["filt", "indWeight", "A07", "A08", "county", "Sex", "Age", "A18", "Education", "Quintiles",
    "Marital", "livelihoodcat", "ID_card", "T3", "S6", "fl_score", "PWD",
    "mobile_ownership_2", "S1", "S2__2", "S3", "S7_5", "S7_1", "S5__4",
    "bank_usage2", "C1_1a", "C1_1b", "C1_32", "formal_non_digital_loan_fnl", "Insurance_including_NHIF_fnl",
    "Pension_usage", "Sacco_usage", "Microfinance_usage_fnl", "Savings_formal", "bank_usage",
    "mobile_money_use", "Digital_credit_usage_fnl", "Mobile_bank_usage", "Overall_Access_fnl"]
raw, _ = pyreadstat.read_sav(sys.argv[1], usecols=COLS)
adults = raw[raw.filt == 1]
# 44 adults have the whole digital module blank; coding them as "excluded" would be wrong, so they are dropped
d = adults[adults.S1.notna()].reset_index(drop=True)
print("adults", len(adults), "analysed", len(d))

# --- disability (Washington Group Short Set)
wg = d[WG].where(d[WG].isin([1, 2, 3, 4]))
d["pwd"] = (wg >= 3).any(axis=1).astype(int)
d["pwd_some"] = (wg >= 2).any(axis=1).astype(int)
sev = (wg >= 3)
group = {"A24i": "Sensory", "A24ii": "Sensory", "A24iii": "Physical", "A24v": "Physical",
         "A24iv": "Cognitive/communication", "A24vi": "Cognitive/communication"}
n = sev.sum(axis=1)
d["dtype"] = np.where(n == 0, "None", np.where(n > 1, "Multiple", sev.idxmax(axis=1).map(group)))

# --- Digital Inclusion Index (0-7)
own = d.mobile_ownership_2.eq(1)
D = pd.DataFrame({
    "d_phone": own, "d_smart": own & d.S2__2.eq(1), "d_net": d.S3.isin([1, 2, 3, 4]),
    "d_weekly": d.S3.isin([1, 2]), "d_apps": d.S7_5.isin([3, 4]), "d_trans": d.S7_1.isin([3, 4]),
    "d_egov": d.S5__4.eq(1)}).astype(int)
# --- Financial Inclusion Index (0-6), purged of mobile money / mobile banking / digital credit
F = pd.DataFrame({
    "f_bank": d.bank_usage2.eq(1),                                   # excludes mobile banking
    "f_save": d.C1_1a.eq(1) | d.C1_1b.eq(1) | d.C1_32.eq(1),         # bank/MFB, MFI, Postbank savings
    "f_credit": d.formal_non_digital_loan_fnl.eq(1),
    "f_insure": d.Insurance_including_NHIF_fnl.eq(1), "f_pension": d.Pension_usage.eq(1),
    "f_sacco": d.Sacco_usage.eq(1) | d.Microfinance_usage_fnl.eq(1)}).astype(int)
# --- digital financial services (mediator, 0-3)
M = pd.DataFrame({"m_money": d.mobile_money_use.eq(1), "m_credit": d.Digital_credit_usage_fnl.eq(1),
                  "m_bank": d.Mobile_bank_usage.eq(1)}).astype(int)
d = pd.concat([d, D, F, M], axis=1)
d["dii"], d["fii"], d["dfs"] = D.sum(axis=1), F.sum(axis=1), M.sum(axis=1)
d["dig_excl"] = (d.dii <= 1).astype(int)
d["fin_excl"] = d.Overall_Access_fnl.eq(3).astype(int)

# --- labelled predictors
lab = lambda s, m, o="Other/not stated": s.map(m).fillna(o)
d["sex"] = d.Sex.map({1: "Male", 2: "Female"})
d["res"] = d.A08.map({1: "Rural", 2: "Urban"})
d["ageg"] = d.Age.map({2: "18-25", 3: "26-35", 4: "36-45", 5: "46-55", 6: "Over 55"})
d["educ"] = d.Education.map({1: "None", 2: "Primary", 3: "Secondary", 4: "Tertiary", 5: "Primary"})  # 8 'Other'
d["wealth"] = lab(d.Quintiles, {1: "Q1", 2: "Q2", 3: "Q3", 4: "Q4", 5: "Q5"}, "NS")
d["marital"] = lab(d.Marital, {1: "Single", 2: "Divorced/separated", 3: "Widowed", 4: "Married"}, "Single")
d["liveli"] = lab(d.livelihoodcat, {1: "Agriculture", 2: "Employed", 3: "Casual", 4: "Own business", 5: "Dependent"}, "Other")
d["dist"] = lab(d.T3, {1: "<1km", 2: "1-3km", 3: "1-3km", 4: "3-5km", 5: "3-5km", 6: ">5km", 7: ">5km", 8: ">5km"}, "Unknown")
# S6 is blank ONLY for people who never use the internet, so its missingness leaks the digital outcome.
# Use the share of OTHER respondents in the same enumeration area who report weak coverage instead.
weak, ok = d.S6.eq(3).astype(float), d.S6.isin([1, 2, 3]).astype(float)
g = d.A07; num = weak.groupby(g).transform("sum") - weak; den = ok.groupby(g).transform("sum") - ok
d["netweak"] = (num / den.where(den > 0)); d["netweak"] = d.netweak.fillna(d.groupby("county").netweak.transform("mean"))
d["id"] = d.ID_card.eq(1).astype(int)
d["finlit"] = d.fl_score.astype(int)
d["county"] = d.county.astype(int)
d["psu"] = d.A07.astype(int)
d["stratum"] = d.county * 10 + d.A08.astype(int)
w = d.indWeight
for k, v in {"w_unw": w * 0 + 1, "w_trim": w.clip(upper=w.quantile(.95)), "w_full": w}.items():
    d[k] = v / v.mean()
# one PWD holds ~52x the mean weight; w_drop1 repeats the full-weight analysis without that person
v = d.w_full.copy(); top = v.where(d.pwd == 1).idxmax(); print("largest PWD weight", round(v[top], 1), "share of PWD weight", round(v[top] / v[d.pwd == 1].sum(), 3))
v[top] = 0; d["w_drop1"] = v / v.mean()
print("kish n_eff PWD", {k: round(d.loc[d.pwd == 1, k].sum() ** 2 / (d.loc[d.pwd == 1, k] ** 2).sum()) for k in ["w_trim", "w_full", "w_drop1"]})
d.drop(columns=WG).to_pickle("results/data.pkl")
print(len(d), d.pwd.sum(), d.dtype.value_counts().to_dict() if hasattr(d.dtype,'value_counts') else d["dtype"].value_counts().to_dict())
print("missing:", d[["sex","res","ageg","educ","indWeight","A18"]].isna().sum().to_dict())
print(d[list(D)+list(F)+list(M)+["dig_excl","fin_excl"]].mean().round(3).to_dict())
print("dii", d.dii.value_counts().sort_index().to_dict(), "fii", d.fii.value_counts().sort_index().to_dict())
print("supplied Savings_formal vs non-digital:", pd.crosstab(d.Savings_formal, d.f_save).values.tolist())
print("dist", d.dist.value_counts().to_dict(), "wealth", d.wealth.value_counts().to_dict())
print("fin_excl among no-phone / phone", d.groupby("d_phone").fin_excl.mean().round(3).to_dict())
print("strata", d.stratum.nunique(), "single-PSU", (d.groupby("stratum").psu.nunique()==1).sum(), "psu", d.psu.nunique())
