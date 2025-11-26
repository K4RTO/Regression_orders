import re
import pandas as pd
from pathlib import Path
import matplotlib
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score

matplotlib.rcParams['font.sans-serif'] = [
    'PingFang SC', 'Heiti SC', 'Songti SC',
    'Arial Unicode MS', 'Noto Sans CJK SC',
    'Microsoft YaHei', 'SimHei', 'SimSun'
]
matplotlib.rcParams['axes.unicode_minus'] = False

BASE_DIR = Path(__file__).resolve().parents[1]
STEPS_DIR = BASE_DIR / "data" / "steps"
OUTPUT_DIR = BASE_DIR / "output" / "steps"

FEATURES = ["整箱", "尾箱", "尾箱PCS", "MPQ"]

def _slugify_filename(s: str) -> str:
    s = str(s).strip()
    s = re.sub(r'[\\/:*?"<>|\r\n\t]+', "_", s)
    s = re.sub(r"\s+", "_", s)
    return s or "Unknown"

def fit_and_plot(step_num, df):
    df = df.dropna(subset=["耗时(分钟)"] + FEATURES).copy()

    if "节点名称" in df.columns and not df["节点名称"].dropna().empty:
        node_name = df["节点名称"].astype(str).mode().iat[0]
    else:
        node_name = "Unknown"
    safe_name = _slugify_filename(node_name)

    # 自变量 X、因变量 y
    X = df[FEATURES]
    y = df["耗时(分钟)"]

    # 划分训练集/测试集
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    # 建模
    model = LinearRegression()
    model.fit(X_train, y_train)

    # 预测 & 评估
    y_pred = model.predict(X_test)
    mse = mean_squared_error(y_test, y_pred)
    r2  = r2_score(y_test, y_pred)

    # 系数保存
    coef_info = pd.DataFrame({
        "Feature": ["基础耗时"] + FEATURES,
        "Coefficient": [model.intercept_] + list(model.coef_)
    })

    out_txt = Path(OUTPUT_DIR) / f"Step_{step_num}_{safe_name}_系数.txt"
    with open(out_txt, "w", encoding="utf-8") as f:
        f.write(f"Step {step_num} - {node_name} - 拟合曲线\n")
        f.write("="*40 + "\n")
        f.write(coef_info.to_string(index=False))
        f.write("\n\n评估指标：\n")
        f.write(f"MSE: {mse:.4f}\n")
        f.write(f"R² : {r2:.4f}\n")
        # 从 coef_info 里取数值
        intercept = model.intercept_
        coefs = dict(zip(FEATURES, model.coef_))

        # 拼接公式字符串
        formula_parts = [f"{intercept:.6f}"]
        for feature in FEATURES:
            formula_parts.append(f"{coefs[feature]:+.6f}×{feature}")

        formula_str = "耗时 ≈ " + " ".join(formula_parts)

        # 写入文件
        f.write(f"耗时公式: {formula_str}\n")

    # 可视化（整箱 vs 耗时）
    plt.figure(figsize=(6, 4))
    plt.scatter(X_test["整箱"], y_test, alpha=0.6, s=20, label="实际值")
    plt.scatter(X_test["整箱"], y_pred, alpha=0.6, s=20, label="预测值")

    sort_idx = X_test["整箱"].argsort()
    plt.plot(X_test["整箱"].iloc[sort_idx], y_pred[sort_idx], color='red', linewidth=1.5, label="拟合线")

    plt.xlabel("整箱")
    plt.ylabel("耗时(分钟)")
    plt.title(f"Step {step_num} - {node_name}")
    plt.legend()
    plt.grid(True)

    out_png = Path(OUTPUT_DIR) / f"Step_{step_num}_{safe_name}_拟合曲线.png"
    plt.savefig(out_png, dpi=200, bbox_inches="tight")
    plt.close()

    print(f"Step {step_num} 拟合完成：{out_txt}  {out_png}")

def main():
    Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)

    for step in range(1, 15):
        pattern = f"Step_{step}_*.csv"
        matches = sorted((STEPS_DIR).glob(pattern))
        if not matches:
            print(f"没有找到 {pattern}，跳过")
            continue

        for step_file in matches:
            df = pd.read_csv(step_file, encoding="utf-8-sig")
            if "耗时(分钟)" not in df.columns:
                print(f"{step_file.name} 没有耗时(分钟)列，跳过")
                continue
            fit_and_plot(step, df)

if __name__ == "__main__":
    main()