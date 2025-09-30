import pandas as pd
import re

# 读取文件
file_path = "summary_combined.csv"
df = pd.read_csv(file_path)

# 确保列名小写化，方便统一处理
df.columns = [c.lower() for c in df.columns]

# 处理 True 占比（第二列）
def build_success_ratio(series):
    return (series == True).mean() * 100

# 处理 test_execution_rate（第三列）
def parse_percentage(val):
    try:
        if isinstance(val, str) and val.endswith("%"):
            return float(val.strip("%"))
        return float(val)
    except:
        return None

# 处理 tool_success_rate（可能有 "25/38 (66%)" 的情况）
def parse_tool_success_rate(val):
    if isinstance(val, str):
        match = re.search(r"\((\d+)%\)", val)
        if match:
            return float(match.group(1))
        if val.endswith("%"):
            return float(val.strip("%"))
    try:
        return float(val)
    except:
        return None

# 应用处理函数
df["build_success"] = df["build_success"].astype(str).map(lambda x: True if x.upper() == "TRUE" else False)
df["test_execution_rate"] = df["test_execution_rate"].map(parse_percentage)
df["tool_success_rate"] = df["tool_success_rate"].map(parse_tool_success_rate)

# 分组计算
grouped = df.groupby("model_combo").agg(
    build_success_ratio=("build_success", build_success_ratio),
    avg_test_execution_rate=("test_execution_rate", "mean"),
    avg_tool_success_rate=("tool_success_rate", "mean"),
    total_tool_error=("total_tool_error", "mean")
).reset_index()

# 计算总计
total_build_success = build_success_ratio(df["build_success"])
total_test_execution = df["test_execution_rate"].mean()
total_tool_success = df["tool_success_rate"].mean()
total_tool_error_avg = df["total_tool_error"].mean()

# 创建总计行
total_row = pd.DataFrame([{
    "model_combo": "Total",
    "build_success_ratio": total_build_success,
    "avg_test_execution_rate": total_test_execution,
    "avg_tool_success_rate": total_tool_success,
    "total_tool_error": total_tool_error_avg
}])

# 将总计行附加到分组结果
grouped = pd.concat([grouped, total_row], ignore_index=True)

grouped.to_csv("table 1.csv", index=False)
