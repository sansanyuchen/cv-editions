# CV Editions

用 Git 管简历。改一条经历可以看文字差异，试一套排版可以开分支，上次投出去的 PDF 也能原样取回。

[查看一页 A4 示例](selected.pdf) · [查看示例文字](sample.json) · [MIT 许可证](LICENSE)

## 作为 Codex Skill 安装

这个仓库的根目录就是 [`cv-editions` Skill](SKILL.md)。安装一次会带上三套可编辑版式、虚构样例、PDF 预览和导出脚本。

复制当前公开模板仓库的网址，在 Codex 中发送以下消息，把括号里的内容替换为刚复制的网址。

> 使用 $skill-installer 从（模板仓库网址）安装 main 分支的根目录 Skill。路径用 `.`，安装名用 `cv-editions`，使用 download 方式。

重新打开 Codex 会话后，可以这样直接调用：

> $cv-editions 用同一份虚构数据导出通栏浅蓝、右侧联系卡、瑞士红线三份 PDF，让我选一套。

> $cv-editions 把我的简历试排成右侧联系卡，在备选分支保存，当前投递版继续用原来的。

如果使用安装脚本，参数为 `--url <模板仓库网址> --ref main --path . --name cv-editions --method download`。个人简历的修改在自己的工作区完成。

## 选一套两页版式

三份 PDF 使用同一份虚构的图书馆履历，便于直接比较信息栏、正文和分页。点击下表查看完整 PDF。

![三款简历首页的页眉与正文对照](layouts/preview.png)

| 版式 | 版面特点 | 完整预览 |
| --- | --- | --- |
| 通栏浅蓝 | 姓名下方是整行联系方式，单栏阅读，经历栏用蓝色竖线分组 | [查看 PDF](layouts/ribbon.pdf) |
| 右侧联系卡 | 姓名在左、浅蓝联系卡在右，培训经历并排，第二页底部双栏 | [查看 PDF](layouts/card.pdf) |
| 瑞士红线 | 宽主栏配窄侧栏，章节线与日期使用红色 | [查看 PDF](layouts/swiss.pdf) |

复制到自己的私有仓库后，改 [两页示例数据](layouts/library.json)，选一个版式生成预览。下方的 `ribbon` 可以换成 `card` 或 `swiss`。

```sh
python3 layouts/build.py --layout ribbon --source layouts/library.json --out build/preview.html
python3 print_pdf.py build/preview.html build/candidate.pdf
```

看过生成的 PDF 后，可按下文的选定步骤将它保存为投递版。采用两页版式时，在草稿分支上用 `git add layouts/library.json layouts/ribbon.css selected.pdf` 将数据、版式和选定的 PDF 一起提交。选其他版式时把 CSS 文件名换成对应的名字。

## 从虚构示例开始

示例写的是社区图书馆的借阅与编目工作。准备写入自己的经历时，先在 GitHub 点 **Use this template → Create a new repository**，选择 **Private**。也可以下载源码，在本地建立自己的 Git 仓库。

需要 Python 3.9 或更新版本。PDF 导出使用本机的 Chrome、Chromium 或 Edge，无需安装 Python 第三方库。以下命令在仓库根目录运行。

```sh
python3 render.py --source sample.json --style styles.css --out build/preview.html
python3 print_pdf.py build/preview.html build/candidate.pdf
```

用浏览器打开 `build/preview.html` 看草稿，用 PDF 阅读器打开 `build/candidate.pdf` 核对分页。也可以直接在浏览器里打印 HTML，纸张选 A4，关闭页眉和页脚。更换机器后，字体与浏览器版本可能改变换行，已经投出的文件值得连同源文件一起保存。

## 一套简历，三种状态

| 想做的事 | 在哪里做 | 留下什么 |
| --- | --- | --- |
| 随时拿到当前投递版 | `main` 分支 | 固定入口 `selected.pdf` 和生成它的文字、样式 |
| 修改经历或尝试排版 | `draft/…` 分支 | 可以逐行比较的文字和样式，预览放在 `build/` |
| 留住一个候选方案 | `variant/…` 分支 | 当时的源文件与 `candidate.pdf`，以后可单独取回 |

可以在本仓库的分支选择器里切到 `variant/field-notes`，打开 `candidate.pdf` 看同一份文字的另一种排版。返回 `main`，首页链接仍指向选定的示例。

### 改一处，先看差异

从投递版开一个草稿分支。改文字就编辑 `sample.json`，调字号或页边距就编辑 `styles.css`。每做完一项能说清楚的修改，留一次提交。

```sh
git switch main
git switch -c draft/reading-room
# 编辑文件并运行上面的两条构建命令
git diff -- sample.json styles.css
git add sample.json styles.css
git commit -m "补充读者导览项目"
```

### 选中后，再更新投递版

在草稿分支上打开刚生成的 PDF，检查文字、分页和联系方式。决定采用这版后，把审过的 PDF 原样复制进固定入口，再合入主分支。下面的操作假设主分支期间没有前进。

```sh
python3 -c "from shutil import copyfile; copyfile('build/candidate.pdf', 'selected.pdf')"
git add selected.pdf
git commit -m "选定导览项目版用于投递"
git switch main
git merge --ff-only draft/reading-room
git tag sent-reading-room
```

如果快进合并失败，先把最新的 `main` 合入草稿，重新导出并核对 PDF，再选定。每次需要留档的投递都可以起一个独立的标签名。有远端时，运行 `git push origin main` 和 `git push origin sent-reading-room` 备份分支和标签。

### 想留着一套排版，又想继续用手头这版

在另一条分支试排版，把审过的预览保存成 `candidate.pdf`，再切回主分支。此时主分支上的投递文件仍指向上次选中的版本。

```sh
git switch main
git switch -c variant/compact
# 编辑 styles.css，重新构建并查看 build/candidate.pdf
python3 -c "from shutil import copyfile; copyfile('build/candidate.pdf', 'candidate.pdf')"
git add styles.css candidate.pdf
git commit -m "归档紧凑排版候选稿"
git push -u origin variant/compact
git switch main
```

### 找回某次投递的原件

```sh
git log --oneline main -- selected.pdf
git diff sent-reading-room..main -- sample.json
git archive --format=zip --output=sent-reading-room.zip sent-reading-room selected.pdf
```

最后一条命令把标签里的 PDF 导出到 ZIP，工作区里的文件可以继续编辑。查看备选稿可以用同样的命令，把标签换成 `variant/compact`、文件名换成 `candidate.pdf`。

## 自定义内容

`sample.json` 顶层包含姓名 `display_name`、一句话介绍 `headline`、联系方式列表 `contacts` 和栏目列表 `sections`。每个栏目有标题 `title` 和条目列表 `entries`。条目的 `heading` 为必填，补充说明 `meta`、要点列表 `bullets` 可以省略。打开示例 JSON 就能照着改。样式表内嵌进导出的 HTML，预览文件可以离线打开。
