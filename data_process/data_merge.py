import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_CSV  = BASE_DIR / "data" / "Processed_data.csv"
OUTPUT_CSV = BASE_DIR / "data" / "Merged_data.csv"

COL_ORDER = [
    "节点序号", "节点名称", "任务父ID",
    "Plant", "Location", "供应商", "PN",
    "品名", "品类", "大类",
    "时间", "MPQ", "PCS数", "整箱", "尾箱", "尾箱PCS"
]

GROUP_COLS = ["任务父ID", "Plant", "Location", "供应商", "PN"]
DUP_KEYS   = GROUP_COLS + ["节点序号", "节点名称", "时间"]

def safe_group_sort(df: pd.DataFrame, group_cols, sort_cols):
    out = (df.groupby(group_cols, sort=False, group_keys=False)
           .apply(lambda g: g.sort_values(sort_cols, ascending=True, kind="mergesort")))
    return out.reset_index(drop=True)

def main():
    if not Path(INPUT_CSV).exists():
        raise FileNotFoundError(f"未找到输入文件：{INPUT_CSV}，请先生成 Processed_data.csv")

    df = pd.read_csv(INPUT_CSV, parse_dates=["时间"], encoding="utf-8-sig")


    for c in ["节点序号", "整箱", "尾箱", "尾箱PCS", "MPQ", "PCS数"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")

    mask_tail0 = df["尾箱"].fillna(0).eq(0)
    tail0  = df.loc[mask_tail0].copy()
    others = df.loc[~mask_tail0].copy()

    agg = {
        "整箱": "sum",
        "尾箱": "max",
        "尾箱PCS": "max",
        "时间": "min"
    }
    for col in tail0.columns:
        if col not in DUP_KEYS and col not in agg:
            agg[col] = "first"

    tail0_merged = (tail0.groupby(DUP_KEYS, dropna=False, as_index=False).agg(agg))
    df = pd.concat([tail0_merged, others], ignore_index=True)

    # —— 排序规则：先全局按时间，再按 5 列分组后组内按“节点序号”升序 ——
    df = df.sort_values(["时间"], ascending=True, kind="mergesort", na_position="last")
    df = safe_group_sort(df, GROUP_COLS, ["节点序号"])


    df = df[COL_ORDER]
    Path(OUTPUT_CSV).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")

    print(f"已生成：{OUTPUT_CSV}")
    print(f"行数：{len(df)}；列：{list(df.columns)}")

if __name__ == "__main__":
    main()