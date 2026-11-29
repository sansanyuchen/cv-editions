---
name: cv-editions
description: 用 Git 管理简历的草稿、选定投递版和备选版式。适用于用 AI 修改已有简历、从内置 A4 模板生成 PDF、比较版本、单独归档排版或取回某次投递的原件。
---

# 用 Git 管简历

在用户指定的本地简历项目里工作。先用 `git status --short --branch` 和已有文档定位当前分支、文字源稿、生成方式和正式 PDF。现有项目有自己的文件名、分支或排版时沿用它们。安装目录只提供示例和工具，个人资料写入用户的项目。

从空目录开始且用户想建立版本管理时，先运行 `git init -b main`，准备好初始源稿再创建首个本地提交，然后开草稿或备选分支。如果 Git 提示缺少提交身份，使用用户指定的身份在该仓库内配置即可。仅预览模板时可直接生成文件。

## 选模板，生成候选稿

三种两页 A4 版式共用同一套 JSON 字段，可对同一份文字分别导出。根据用户指定的版式名选取；希望先看效果时，可直接给出随 Skill 安装的对应 PDF。

| 名称 | 参数 | 随包预览 |
| --- | --- | --- |
| 通栏浅蓝 | `ribbon` | [PDF](layouts/ribbon.pdf) |
| 右侧联系卡 | `card` | [PDF](layouts/card.pdf) |
| 瑞士红线 | `swiss` | [PDF](layouts/swiss.pdf) |

从空项目开始时，将 [虚构示例 JSON](layouts/library.json) 复制为工作区的 `resume.json`。已有正文则保留原件，只把用户提供的事实映射到所选版式。示例包括教育、经历、项目、技能和活动，缺少的栏目可省略。只看排版时直接用虚构数据，不必索取联系方式。

下面的命令在用户的项目根目录运行。`skill_dir` 指向当前 `SKILL.md` 所在的绝对目录，`resume.json` 替换成实际输入。Python 3.9+ 生成离线 HTML，PDF 使用本机 Chrome、Chromium 或 Edge。

```sh
python3 "$skill_dir/layouts/build.py" --layout card --source resume.json --out build/card.html
python3 "$skill_dir/print_pdf.py" build/card.html build/card.pdf
```

比较多个版式时，用版式名区分输出。打开成品核对页数、换行和联系方式。需要自定义样式时，将 `layouts/build.py`、`base.css` 和所选 CSS 一起复制到用户项目的排版目录，使用该副本构建并跟踪改动。

## 根据用户这次要做的事处理版本

- **改文字或试排版**：在草稿分支改源文件，用 `git diff` 给出变化，生成候选 PDF。模板默认用 `draft/…`，正式入口为 `selected.pdf`。
- **只想留个备选**：在 `variant/…` 分支归档本次文字、所选样式和审过的 `candidate.pdf`，在提交说明里写明版式。回到投递分支时，原来选定的 PDF 仍可直接使用。若工作区有无关改动，可用独立 worktree。
- **明确选定或已投递**：把审过的文件原样复制到正式入口，连同对应源稿和所选版式记录提交。核对正式分支包含这次提交后，按需给它打唯一的投递标签，例如 `sent-reading-room`。只暂存与本次简历有关的文件。
- **找回历史投递版**：先用 `git log --oneline -- selected.pdf` 或 `git tag --list` 定位提交，再用 `git archive --format=zip --output=previous-edition.zip <提交或标签> selected.pdf` 导出当时的文件，保证得到当时保存的 PDF 字节。

公开模板使用虚构数据。用户需要跨设备同步时，先核对远端及其可见性，按本次授权推送到指定的个人仓库。更多分支、选择和取回示例见 [仓库指南](README.md)。
