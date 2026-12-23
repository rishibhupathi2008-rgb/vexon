import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.diagnostic import het_breuschpagan


def profile(df: pd.DataFrame) -> dict:
    return {"rows": len(df), "columns": list(df.columns),
            "numeric": list(df.select_dtypes("number").columns),
            "missing": {c: int(v) for c, v in df.isna().sum().items()},
            "summary": df.describe().round(3).fillna(0).to_dict()}


def analyze(df: pd.DataFrame, x: str, y: str, robust: bool = False) -> dict:
    numeric = df.select_dtypes("number").columns
    if x == y or x not in numeric or y not in numeric:
        raise ValueError("Choose two different numeric columns")
    d = df[[x, y]].replace([float("inf"), float("-inf")], float("nan")).dropna()
    if len(d) < 8 or d[x].nunique() < 2 or d[y].nunique() < 2:
        raise ValueError("Need at least 8 complete rows and variation in both columns")
    pr, sr = stats.pearsonr(d[x], d[y]), stats.spearmanr(d[x], d[y])
    design = sm.add_constant(d[x])
    fit = sm.OLS(d[y], design).fit(cov_type="HC3" if robust else "nonrobust")
    return {"n": len(d), "dropped": len(df) - len(d), "robust": robust,
            "pearson_r": float(pr.statistic), "pearson_p": float(pr.pvalue),
            "spearman_r": float(sr.statistic), "spearman_p": float(sr.pvalue),
            "slope": float(fit.params[x]), "slope_p": float(fit.pvalues[x]),
            "r_squared": float(fit.rsquared),
            "normality_p": float(stats.shapiro(fit.resid).pvalue),
            "bp_p": float(het_breuschpagan(fit.resid, design)[1])}
