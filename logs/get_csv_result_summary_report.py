import os
import re
import csv
from pathlib import Path
from typing import Optional, Dict, Any
import pandas as pd
import os
import re
import csv
from pathlib import Path
from typing import Optional, Dict, Any

def parse_project_folder(folder: str) -> Optional[Dict[str, Any]]:
    """
    读取给定项目目录并抽取：
      - project_name
      - build_success (bool)
      - test_execution_rate (str)  # 优先 .setup_agent/unexecuted_tests.txt；否则 '#{Execution Rate}'
      - total_iteration (int)
      - tool_success_rate (str)
      - total_tool_error (int) / execution_tool_error (int) / validation_tool_error (int) / system_tool_error (int)
      - tool_by_kind_distribution (str)
      - thinking_* / action_* 六个 token 汇总
    """
    root = Path(folder)

    # 1) project_name: 通过 command_project_{project}.log
    project_name = None
    for p in root.glob("command_project_*.log"):
        m = re.match(r"command_project_(.+)\.log$", p.name)
        if m:
            project_name = m.group(1)
            break
    if not project_name:
        return None  # 跳过该项目

    # 2) 找 setup-report*.md
    setup_md = None
    for p in sorted(root.glob("setup-report*.md")):
        if p.suffix == ".md":
            setup_md = p
            break

    build_success = False
    total_iteration = None
    tool_success_rate = None
    tool_by_kind_distribution = None
    overview_block = None
    backup_execution_rate = None  # 例如 "91.9% (1120/1219)"，备用

    # 新增：工具错误计数字段（默认 0）
    execution_tool_error = 0
    validation_tool_error = 0
    system_tool_error = 0

    # 3) 解析 setup-report
    if setup_md and setup_md.exists():
        text = setup_md.read_text(encoding="utf-8", errors="ignore")

        # 3.1 '**Result:**' 行包含 SUCCESS
        result_ok = False
        for line in text.splitlines():
            if line.strip().startswith("**Result:**"):
                if "SUCCESS" in line.upper():
                    result_ok = True
                break

        # 3.2 Build & Test Overview 代码块包含四项关键字，并提取 Execution Rate 作为备份
        overview_ok = False
        anchor = re.search(r"^###\s+Build\s*&\s*Test\s*Overview\s*$", text, flags=re.MULTILINE | re.IGNORECASE)
        if anchor:
            after = text[anchor.end():]
            code_match = re.search(r"```.*?\n(.*?)```", after, flags=re.DOTALL)
            if code_match:
                overview_block = code_match.group(1)
        if overview_block:
            needed = ["Repository", "Build", "Total Tests", "Execution Rate"]
            overview_ok = all(k in overview_block for k in needed)

            # 提取 Execution Rate 行，形成备份
            exec_line = None
            for ln in overview_block.splitlines():
                if "Execution Rate" in ln:
                    exec_line = ln
                    break
            if exec_line:
                m = re.search(r"([0-9]+(?:\.[0-9]+)?%\s*\(\s*\d+\s*/\s*\d+\s*\))", exec_line)
                if m:
                    backup_execution_rate = m.group(1).replace(" ", "")
                    backup_execution_rate = re.sub(r"%\(\s*(\d+)\s*/\s*(\d+)\s*\)", r"% (\1/\2)", backup_execution_rate)

        build_success = bool(result_ok and overview_ok)

        # 3.3 '**Runtime:**' 行：提 iterations 与 success rate
        runtime_line = None
        for line in text.splitlines():
            if line.strip().startswith("**Runtime:**"):
                runtime_line = line.strip()
                break
        if runtime_line:
            body = runtime_line.split("**Runtime:**", 1)[-1].strip()
            parts = [seg.strip() for seg in body.split("|")]
            if len(parts) >= 2:
                iters_match = re.search(r"(\d+)\s+iterations", parts[1], flags=re.IGNORECASE)
                if iters_match:
                    total_iteration = int(iters_match.group(1))
            if parts:
                last = parts[-1]
                sr_match = re.search(r"success\s*rate\s*(.+)$", last, flags=re.IGNORECASE)
                if sr_match:
                    tool_success_rate = sr_match.group(1).strip()

        # 3.4 '### Tool Usage' 下一行 -> tool_by_kind_distribution
        usage_anchor = re.search(r"^###\s+Tool\s+Usage\s*$", text, flags=re.MULTILINE | re.IGNORECASE)
        if usage_anchor:
            after = text[usage_anchor.end():]
            for line in after.splitlines():
                if line.strip() and not line.strip().startswith("#"):
                    tool_by_kind_distribution = line.strip()
                    break

        # 3.5 '**Tool Error Categories:**' 段 -> 跳过段首空行，直到下一个空行；或解析同一行的合并写法
        err_anchor = re.search(r"^\*\*Tool\s+Error\s+Categories:\*\*\s*$", text,
                               flags=re.MULTILINE | re.IGNORECASE)
        block_text = None
        if err_anchor:
            after = text[err_anchor.end():]
            lines = []
            started = False
            for ln in after.splitlines():
                if not started and not ln.strip():
                    # 段首空行：跳过
                    continue
                if not ln.strip():
                    # 已开始收集，遇到首个空行 -> 终止
                    break
                cleaned = ln.strip()
                # 兼容两种写法：- **validation**: 5 errors / - validation: 5 errors
                m = re.match(r"^-?\s*\*\*(.+?)\*\*\s*:\s*(.+)$", cleaned)
                if m:
                    cleaned = f"{m.group(1)}: {m.group(2)}"
                else:
                    m2 = re.match(r"^-?\s*(.+?)\s*:\s*(.+)$", cleaned)
                    if m2:
                        cleaned = f"{m2.group(1)}: {m2.group(2)}"
                lines.append(cleaned)
                started = True
            if lines:
                block_text = "; ".join(lines)

        # 3.6 兼容“单行合并写法”（没有 '**Tool Error Categories:**' 标题的情况）
        # 例：execution: 23 errors; validation: 14 errors; system: 14 errors
        if not block_text:
            # 在全文中尝试直接找包含三种类别关键字的合并行
            # 为避免误匹配，要求至少出现两个类别名和 "errors"
            for ln in text.splitlines():
                low = ln.lower()
                if "errors" in low and sum(k in low for k in ("execution", "validation", "system")) >= 2:
                    block_text = ln.strip()
                    break

        # 3.7 从 block_text 中提取三个类别的错误数量
        if block_text:
            low = block_text.lower()
            # 统一移除加粗与多余空白
            low = re.sub(r"\*\*", "", low)
            low = re.sub(r"\s+", " ", low)

            for m in re.finditer(r"\b(execution|validation|system)\b\s*:\s*(\d+)\s*errors?", low):
                kind = m.group(1)
                val = int(m.group(2))
                if kind == "execution":
                    execution_tool_error = val
                elif kind == "validation":
                    validation_tool_error = val
                elif kind == "system":
                    system_tool_error = val

    # 4) token_usage.csv 透视统计
    thinking_total = thinking_prompt = thinking_completion = 0
    action_total = action_prompt = action_completion = 0
    token_csv = root / "token_usage.csv"
    if token_csv.exists():
        with token_csv.open("r", encoding="utf-8", errors="ignore") as f:
            reader = csv.DictReader(f)
            for row in reader:
                t = (row.get("type") or "").strip().lower()
                def to_int(v: str) -> int:
                    try:
                        return int(v)
                    except Exception:
                        try:
                            return int(float(v))
                        except Exception:
                            return 0
                total_tokens = to_int(row.get("total_tokens", "0"))
                prompt_tokens = to_int(row.get("prompt_tokens", "0"))
                completion_tokens = to_int(row.get("completion_tokens", "0"))

                if t == "thought":
                    thinking_total += total_tokens
                    thinking_prompt += prompt_tokens
                    thinking_completion += completion_tokens
                elif t == "action":
                    action_total += total_tokens
                    action_prompt += prompt_tokens
                    action_completion += completion_tokens

    # 5) test_execution_rate：优先用 unexecuted_tests.txt；不存在则用备份 Execution Rate 并加 '#'
    test_execution_rate = None
    coverage_file = root / ".setup_agent" / "unexecuted_tests.txt"
    if coverage_file.exists():
        for line in coverage_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            m = re.search(r"Test\s+Coverage:\s*([0-9]+(?:\.[0-9]+)?)\s*%", line, flags=re.IGNORECASE)
            if m:
                test_execution_rate = f"{m.group(1)}%"
                break
    else:
        if backup_execution_rate:
            test_execution_rate = f"#{backup_execution_rate}"

    total_tool_error = execution_tool_error + validation_tool_error + system_tool_error

    return {
        "project_name": project_name,
        "build_success": build_success,
        "test_execution_rate": test_execution_rate,
        "total_iteration": total_iteration,
        "tool_success_rate": tool_success_rate,
        "total_tool_error": total_tool_error,
        "execution_tool_error": execution_tool_error,
        "validation_tool_error": validation_tool_error,
        "system_tool_error": system_tool_error,
        "tool_by_kind_distribution": tool_by_kind_distribution,
        "thinking_total_tokens": thinking_total,
        "thinking_prompt_tokens": thinking_prompt,
        "thinking_completion_tokens": thinking_completion,
        "action_total_tokens": action_total,
        "action_prompt_tokens": action_prompt,
        "action_completion_tokens": action_completion,
    }



def batch_parse_project_folders(parent_folder: str):
    results = []
    for entry in Path(parent_folder).iterdir():
        if entry.is_dir():
            res = parse_project_folder(str(entry))
            if res is not None:
                results.append(res)
    return results

def save_results_to_csv(parent_folder,output_path=None):
    # 如果一个参数，则为项目log的目录。会在该目录下生成 project_results.csv
    # 如果两个参数，则第二个为输出csv路径
    results = batch_parse_project_folders(parent_folder)
    df = pd.DataFrame(results)
    if output_path is None:
        output_path = Path(parent_folder) / "project_results.csv"
    df.to_csv(output_path, index=False, encoding="utf-8")
    print(f"Saved to {output_path}")

if __name__ == "__main__":
    parent_folder = "logs/Log_Results"
    for entry in Path(parent_folder).iterdir():
        if entry.is_dir():
            output_path = "logs/summary/" + f"{entry.name}.csv"
            save_results_to_csv(str(entry),output_path)