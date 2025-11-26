import re
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_CSV  = BASE_DIR / "data" / "Merged_data.csv"
MASTER_OUT = BASE_DIR / "data" /"Caculated_data.csv"
STEPS_DIR  = BASE_DIR / "data" /"steps"

SUCCESSOR = {i: i + 1 for i in range(1, 14)}
SUCCESSOR[14] = None

# 如需特别改动（比如 4 的后继是 9），在这里覆写：
# OVERRIDE = {4: 9, 7: None}
# OVERRIDE = {}
# SUCCESSOR.update(OVERRIDE)

GROUP_COLS = ["任务父ID", "Plant", "Location", "供应商", "PN"]

COL_ORDER_MAIN = [
    "节点序号", "节点名称", "任务父ID",
    "Plant", "Location", "供应商", "PN",
    "品名", "品类", "大类",
    "时间", "MPQ", "PCS数", "整箱", "尾箱", "尾箱PCS",
    "耗时(分钟)"
]

def compute_group_durations(g: pd.DataFrame) -> pd.DataFrame:
    g = g.sort_values(["时间", "节点序号"], ascending=True, kind="mergesort").copy()

    step_first_time = (
        g.dropna(subset=["时间"])
         .groupby("节点序号", as_index=True)["时间"]
         .min()
    )

    duration_by_step = {}
    duration_raw_by_step = {}  # 保存原始差值

    for cur_step, t_cur in step_first_time.items():
        nxt_step = SUCCESSOR.get(cur_step, None)
        if nxt_step is None:
            duration_by_step[cur_step] = 0.0
            duration_raw_by_step[cur_step] = 0.0
            continue

        t_next = step_first_time.get(nxt_step, pd.NaT)
        if pd.notna(t_cur) and pd.notna(t_next):
            delta_min = (t_next - t_cur).total_seconds() / 60.0
            duration_raw_by_step[cur_step] = round(delta_min, 2)
            duration_by_step[cur_step] = round(delta_min, 2)
        else:
            duration_raw_by_step[cur_step] = 0.0
            duration_by_step[cur_step] = 0.0

    all_steps_in_group = g["节点序号"].dropna().unique()
    for s in all_steps_in_group:
        duration_by_step.setdefault(s, 0.0)
        duration_raw_by_step.setdefault(s, 0.0)

    g["耗时原值"] = g["节点序号"].map(duration_raw_by_step).fillna(0.0)
    g["耗时(分钟)"] = g["节点序号"].map(duration_by_step).fillna(0.0)
    return g

def _slugify_filename(s: str) -> str:
    s = str(s).strip()
    s = re.sub(r"[\\/:*?\"<>|\r\n\t]+", "_", s)
    s = re.sub(r"\s+", "_", s)
    return s



def main():
    p_in = Path(INPUT_CSV)
    if not p_in.exists():
        raise FileNotFoundError(f"未找到输入文件：{p_in}")

    df = pd.read_csv(p_in, parse_dates=["时间"], encoding="utf-8-sig")

    # 数值化
    df["节点序号"] = pd.to_numeric(df["节点序号"], errors="coerce")
    for c in ["MPQ", "PCS数", "整箱", "尾箱", "尾箱PCS"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    # 先整体按时间排一次（稳定）
    df = df.sort_values(["时间"], ascending=True, kind="mergesort", na_position="last")

    # —— 分组（同一物料）计算耗时 ——
    pieces = []
    for _, g in df.groupby(GROUP_COLS, sort=False):
        pieces.append(compute_group_durations(g))
    df_out = pd.concat(pieces, ignore_index=True)

    # ===== 最终排序：整体时间 -> 分组同一物料 -> 组内节点序号 =====
    df_out = df_out.sort_values(["时间"], ascending=True, kind="mergesort", na_position="last")
    df_out = (
        df_out.groupby(GROUP_COLS, sort=False, group_keys=False)
              .apply(lambda g: g.sort_values(["节点序号"], ascending=True, kind="mergesort"))
              .reset_index(drop=True)
    )

    # 固定列顺序
    cols_exist = [c for c in COL_ORDER_MAIN if c in df_out.columns]
    df_out = df_out[cols_exist]

    # === 现在再导出总表（已包含“耗时(分钟)”且按最终规则排序）===
    Path(MASTER_OUT).parent.mkdir(parents=True, exist_ok=True)
    df_out.to_csv(MASTER_OUT, index=False, encoding="utf-8-sig", float_format="%.2f")
    print(f"已生成总表：{MASTER_OUT}（含耗时(分钟)）")

    # === 导出 14 张附表（文件名含节点名称）===
    steps_dir = Path(STEPS_DIR)
    steps_dir.mkdir(parents=True, exist_ok=True)

    for step in range(1, 15):
        sub = df_out[df_out["节点序号"] == step].copy()
        if sub.empty:
            print(f"  - 附表：Step_{step}（无数据，跳过）")
            continue

        if "节点名称" in sub.columns and not sub["节点名称"].dropna().empty:
            node_name = sub["节点名称"].dropna().astype(str).value_counts().idxmax()
        else:
            node_name = "Unknown"

        safe_name = _slugify_filename(node_name)
        out_path = steps_dir / f"Step_{step}_{safe_name}.csv"
        sub.to_csv(out_path, index=False, encoding="utf-8-sig", float_format="%.2f")
        print(f"  - 附表：{out_path}（{len(sub)} 行）")

if __name__ == "__main__":
    main()