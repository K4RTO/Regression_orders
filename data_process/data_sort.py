import pandas as pd
from pathlib import Path
import numpy as np

BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_EXCEL  = BASE_DIR / "data" / "data.xlsx"
OUTPUT_CSV = BASE_DIR / "data" / "Processed_data.csv"

SHEET_NAME  = 0

KEEP_COLS = [
    "节点序号", "节点名称", "任务父ID", "时间",
    "Plant", "Location", "供应商", "PN",
    "品名", "品类", "大类", "MPQ", "PCS数", "整箱", "尾箱", "尾箱PCS"
]
KEY_MATERIAL = ["Plant", "Location", "供应商", "PN"]

COL_ORDER = [
    "节点序号", "节点名称", "任务父ID",
    "Plant", "Location", "供应商", "PN",
    "品名", "品类", "大类",
    "时间", "MPQ", "PCS数", "整箱", "尾箱", "尾箱PCS"
]

def fill_by_parent(df: pd.DataFrame, parent_col: str, target_cols):
    """用相同 parent_col 内的非空值补全 target_cols 列的缺失值"""
    for col in target_cols:

        fill_vals = df.groupby(parent_col)[col].transform(
            lambda s: s.dropna().iloc[0] if s.dropna().size else np.nan
        )
        df[col] = df[col].fillna(fill_vals)
    return df

def main():
    df = pd.read_excel(INPUT_EXCEL, sheet_name=SHEET_NAME)

    missing = [c for c in KEEP_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"源文件缺少这些列：{missing}")

    df = df[KEEP_COLS].copy()


    df["时间"] = pd.to_datetime(df["时间"], errors="coerce")
    df["节点序号"] = pd.to_numeric(df["节点序号"], errors="coerce")

    # 补全 Plant / Location
    df = fill_by_parent(df, parent_col="任务父ID", target_cols=["Plant", "Location"])

    # 1) 全局先按时间升序（NaT 放最后）
    df = df.sort_values(["时间"], ascending=True, kind="mergesort", na_position="last")

    # 2) 再按分组字段把同组行收拢到一起，并在组内按 节点序号 升序
    group_cols = ["任务父ID", "Plant", "Location", "供应商", "PN"]
    df = (
        df.groupby(group_cols, sort=False, group_keys=False)
        .apply(lambda g: g.sort_values(["节点序号"], ascending=True, kind="mergesort"))
        .reset_index(drop=True)
    )


    df = df[COL_ORDER]

    Path(OUTPUT_CSV).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")

    print(f"已生成：{OUTPUT_CSV}")
    print(f"行数：{len(df)}；列：{list(df.columns)}")

if __name__ == "__main__":
    main()