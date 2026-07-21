# autoprompt

基于 badcase 整体性归因的 system prompt 自动优化工具。

## 使用流程

```
将个人的 eval jsonl 评估数据集放到example文件夹中。将评估工程放到plugins文件夹中。
    ↓
执行 scripts/extract_eval_schema.sh，获得eval_schema.json
    ↓
在yaml中修改配置：

- baseline 修改个人评估数据集路径 + 上一步生成的eval_schema.json路径（建议都放example中）

- run 修改全量数据集 data_source路径 + 初始的system prompt路径 （其余超参数包括：额外业务规则rule context.txt文件，最大迭代次数，badcase小集验证的通过率等）

- eval runner改成自己的评估工程脚本。script：bash启动脚本。
  - 硬性要求3个参数，根据自己工程的参数名进行修改：
    1️⃣评估工程的产出目录（demo中为--output-dir）
    2️⃣评估工程的输入数据集（demo中为--data-source）
    3️⃣评估工程的输入系统提示词（demo中为--system-prompt）
     ↓
配置完毕后直接执行bash scripts/run_autoprompt.sh即可
```

## 目录结构

```
autoprompt/           # 核心引擎
plugins/              # LLM critic 评估插件目录，llm_critic为当前默认评估工程
scripts/              # 启动脚本
examples/             # 示例数据与 baseline
config.yaml           # 主配置
output/               # 运行产物（gitignored）
```

## 快速开始

```bash
pip install -r requirements.txt
# 或
pip install -e .

# 编辑 config.yaml 中的 LLM 连接与数据路径后：
bash scripts/run_autoprompt.sh
```

也可直接使用 Python 模块：

```bash
export PYTHONPATH=.
python3 -m autoprompt --config config.yaml
```

## 配置说明

`config.yaml` 主要字段：

| 段 | 说明 |
|---|---|
| `llm` | 整合/优化器使用的 LLM 连接 |
| `baseline` | 初始 eval jsonl 与 eval_schema |
| `run` | 数据源、system prompt、迭代参数 |
| `eval_runner` | 可插拔评估插件（每轮替换 input 与 prompt） |

## 前置：提取 eval schema
eval schema保存了各agent的评估维度、评估打分、打分理由等信息，帮助engine加载数据集并确认优化流程

baseline_eval.jsonl是各agent产出的初始评估文件（优化的起点），必须记录评估维度、打分以及打分理由，键值由autoprompt自动提取

若尚无 `eval_schema.json`，可从已有 eval jsonl 自动提取：

```bash
bash scripts/extract_eval_schema.sh \
  --eval-jsonl examples/baseline_eval.jsonl \
  --schema-output examples/eval_schema.json
```

## 评估插件接口

autoprompt 每轮向插件传递：
- `--output-dir`：评估脚本的产出目录
- `--data-source`：待评估 jsonl
- `--system-prompt`：当前候选 prompt 文件

插件需产出评估文件 `{system_prompt_dir}/run_eval_*.jsonl`（路径由 `eval_runner.eval_jsonl` glob 匹配）。

默认插件 `plugins/llm_critic/runner.sh` 执行 Step1 生成回答 + Step2 LLM critic 打分；也可替换为 `plugins/` 下符合契约的自有脚本。

## 输出

默认写入 `output/autoprompt/YYYYMMDD/HHMMSS/`，每轮产物在 `round_NN/` 子目录。
