# Job_Time 项目说明


## 项目结构
```
Job_Time/
│
├── data/                          
│   ├── steps/                     # 按步骤拆分的数据
│   ├── Caculated_data.csv         # 计算耗时后的数据
│   ├── Merged_data.csv            # 按照（任务父ID、Plant、Location、PN、供应商）分组后的数据
│   ├── Processed_data.csv         # 按照排序规则处理后的数据
│   └── data.xlsx                  # 原始数据文件
│
├── data_process/                  # 数据预处理模块
│   ├── data_sort.py               # 1) 先对数据进行排序，保留必要的列（整体按照时间递增排序-按照统一物料工序排序）
│   ├── data_merge.py              # 2) 合并尾箱为0的整箱，并排序（排序规则如上）
│   └── data_process.py            # 3) 计算耗时并且按照工序进行切割
│
├── regression/                    # 回归分析模块
│   └── regression.py              # 执行机器学习回归与绘图
│
├── output/                        # 输出结果
│   └── steps/                     # 每个步骤的曲线图和系数文件
│       ├── Step_1_取货_拟合曲线.png
│       ├── Step_1_取货_系数.txt
│       ├── ...
│
├── requirements.txt               # Python 依赖
└── README.md                      # 项目说明文件
```

---

### 1. 克隆仓库
```bash
git clone <repo-url>
cd Job_Time
```

### 2. 安装依赖
```bash
pip install -r requirements.txt
```

### 3. 数据处理
运行以下脚本按顺序处理数据：
```bash
python data_process/data_sort.py
python data_process/data_merge.py
python data_process/data_process.py
```

### 4. 回归分析与绘图
```bash
python regression/regression.py
```

---

## 输出结果
运行后将在 `output/steps/` 下生成：
- **拟合曲线图**（`*.png`）
- **模型系数文件**（`*.txt`），包含回归公式和评估指标（MSE、R²）


## 模型评估指标说明

### 1. MSE（均方误差）
**定义**：
![MSE.png](Assets/MSE.png)

衡量预测值与真实值的平均平方差，越小越好。

**示例**：  
本例中 `MSE = 3.6858`，如果单位是分钟，则 `RMSE ≈ 1.92` 分钟。表示模型预测耗时与真实值平均相差约 1.92 分钟。

---

### 2. R²（决定系数）
**定义**：
![Rˆ2.png](Assets/Rˆ2.png)

衡量模型解释数据方差的能力，取值范围一般为 [0, 1]，越接近 1 模型拟合越好。

**示例**：  
本例中 `R² = 0.0006`，表示模型几乎不能解释数据的方差。

---