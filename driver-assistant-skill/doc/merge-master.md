# merge-master

> 安全合入 master — 先保护当前分支，再拉取 `origin/master`，解决冲突后停在提交前。

## 一句话介绍

把最新 `origin/master` 合入当前或指定分支前，先检查本地改动和未推送提交，避免工作丢失；合并时禁用自动提交，让用户在 review 后手动完成 merge commit。

## 适用场景

| 场景 | 处理方式 |
|------|----------|
| 分支同步 | 将最新 `origin/master` 合入业务分支 |
| 冲突处理 | 读取冲突文件，做最小必要修改并 staged |
| 提交前保护 | 有未提交改动时先停止，并建议保存当前工作的 commit message |
| 推送提醒 | 分支 ahead upstream 时提示先推送当前分支 |
| 合并复核 | 解决冲突后给出 merge commit message，停在提交前 |

## 核心能力

### 安全顺序

```
1. 检查仓库    → 当前分支、工作树、暂存区、未跟踪文件
2. 保护改动    → 未提交内容必须先保存，避免 merge 覆盖
3. 推送提醒    → 本地提交未推送时建议先 push 当前分支
4. 拉取 master → fetch origin master，使用最新远端分支
5. 开始合并    → git merge --no-commit --no-ff origin/master
6. 处理冲突    → 最小修改、逐文件 stage、运行检查
7. 停在提交前  → 给出 merge commit message，等待用户 review
```

### 默认策略

| 项 | 默认 |
|----|------|
| 远端 | `origin` |
| 来源分支 | `origin/master` |
| 目标分支 | 用户指定分支；未指定时使用当前分支 |
| 合并命令 | `git merge --no-commit --no-ff origin/master` |
| 提交策略 | 不自动提交 |
| 推送策略 | 不自动推送 |

## 快速使用

在 Agent 对话中直接说：

```text
用 merge-master 把最新 master 合到当前分支
```

或指定分支：

```text
把 origin/master 合进 domain-agent，帮我处理冲突，但不要提交
```

## 输出约定

完成或停止时，Agent 会报告：

- 当前分支和合入来源
- 是否有未提交改动、未推送提交或已开始的 merge
- 冲突文件与处理方式
- 已运行的验证命令和结果
- 建议的保存当前工作 commit message 或 merge commit message
- 明确说明是否没有执行 commit / push

## 安全边界

- 不自动 `git commit`
- 不自动 `git push`
- 不自动 `git reset`、`git clean`、`git checkout --`
- 不使用 blanket `--ours` / `--theirs` 处理冲突
- 遇到二进制文件、锁文件、删除冲突或领域判断时会先询问

## 触发关键词

Agent 在以下情况会自动启用本技能：

- 合并 master / `origin/master`
- sync 当前分支 with master
- 把 master 合到某个业务分支
- 处理来自 master 的 merge conflict
- 合并前帮我检查当前分支是否安全

## 安装

```bash
# 一键安装全部技能
bash install-skills/scripts/install.sh

# 或单独安装
d-skills add ./merge-master -a cursor -g -y
```

安装后重启 IDE 或新开对话即可使用。
