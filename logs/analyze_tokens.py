import pandas as pd

# 读取 summary_combined.csv 文件
try:
    df = pd.read_csv("summary_combined.csv")
except FileNotFoundError:
    print("Error: summary_combined.csv not found. Please ensure the file is in the correct directory.")
    exit()

# 确保所有列名为小写，以避免大小写问题
df.columns = [col.lower() for col in df.columns]

# 按 'model_combo' 分组并计算平均值
# 使用 .agg() 方法一次性计算所有需要的平均值
agg_df = df.groupby('model_combo').agg(
    thinking_tokens=('thinking_completion_tokens', 'mean'),
    action_tokens=('action_completion_tokens', 'mean'),
    avg_iterations=('total_iteration', 'mean')
).reset_index()

# --- 根据计算出的平均值创建新列 ---

# 4. Total Tokens (Thinking Tokens + Action Tokens)
agg_df['total_tokens'] = agg_df['thinking_tokens'] + agg_df['action_tokens']

# 5. T/A Ratio (Thinking Tokens / Action Tokens)
#    为避免除以零的错误，在分母为0时返回0
agg_df['t_a_ratio'] = agg_df.apply(
    lambda row: row['thinking_tokens'] / row['action_tokens'] if row['action_tokens'] != 0 else 0,
    axis=1
)

# --- 重命名列以匹配最终输出要求 ---
final_df = agg_df.rename(columns={
    'model_combo': 'Model Config',
    'thinking_tokens': 'Thinking Tokens',
    'action_tokens': 'Action Tokens',
    'total_tokens': 'Total Tokens',
    't_a_ratio': 'T/A Ratio',
    'avg_iterations': 'Avg Iterations'
})

# --- 重新排序以匹配指定的列顺序 ---
final_df = final_df[[
    'Model Config',
    'Thinking Tokens',
    'Action Tokens',
    'Total Tokens',
    'T/A Ratio',
    'Avg Iterations'
]]

# 将结果保存到新的 CSV 文件
output_filename = "token_analysis.csv"
final_df.to_csv(output_filename, index=False, float_format='%.2f')

print(f"Analysis complete. Results saved to '{output_filename}'.")
