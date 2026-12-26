#!/usr/bin/env python3
# 将 README.md 编译为「上海海洋大学算法竞赛备赛参考.pdf」（需要 XeLaTeX）

import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC_MD = os.path.join(ROOT, "README.md")
OUT_PDF = os.path.join(ROOT, "上海海洋大学算法竞赛备赛参考.pdf")

# 在该二级标题前强制分页，保持两页排版均衡
PAGE_BREAK_SECTION = "个人赛（天梯赛、蓝桥杯、传智杯）"


def esc_tex(s: str) -> str:
    s = s.replace("\\", r"\textbackslash{}")
    for ch, rep in [
        ("&", r"\&"),
        ("%", r"\%"),
        ("$", r"\$"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"),
    ]:
        s = s.replace(ch, rep)
    return s


def esc_href_url(url: str) -> str:
    return url.replace("%", r"\%").replace("#", r"\#")


def fmt_inline(s: str) -> str:
    # PDF 中去掉指向自身的下载提示
    s = re.sub(r"（可下载 \[PDF 版\]\([^)]+\)）", "", s)

    tokens = []

    def save(tex: str) -> str:
        idx = len(tokens)
        tokens.append(tex)
        return f"@@TOK{idx}@@"

    # Markdown 链接 [文本](URL)
    s = re.sub(
        r"\[([^\]]+)\]\((https?://[^\)]+)\)",
        lambda m: save(f"\\href{{{esc_href_url(m.group(2))}}}{{{esc_tex(m.group(1))}}}"),
        s,
    )
    # 行内代码 `...`
    s = re.sub(r"`([^`]+)`", lambda m: save(f"\\code{{{esc_tex(m.group(1))}}}"), s)
    # 裸 URL
    s = re.sub(
        r"https?://[^\s\)\]（），。]+",
        lambda m: save(f"\\url{{{m.group(0)}}}"),
        s,
    )
    # 加粗 **...**
    s = re.sub(
        r"\*\*([^*]+)\*\*",
        lambda m: save(f"\\textbf{{{esc_tex(m.group(1))}}}"),
        s,
    )

    s = esc_tex(s)
    for i, tex in enumerate(tokens):
        s = s.replace(f"@@TOK{i}@@", tex)
    return s


def md_to_tex(md_text: str) -> str:
    title = "上海海洋大学算法竞赛备赛参考"
    body = []
    depth = 0

    def close_lists(target: int = 0) -> None:
        nonlocal depth
        while depth > target:
            body.append(r"\end{itemize}")
            depth -= 1

    for raw in md_text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            close_lists(0)
            continue
        if line.startswith("# "):
            close_lists(0)
            title = fmt_inline(line[2:].strip())
        elif line.startswith("## "):
            close_lists(0)
            sec = line[3:].strip()
            if sec == PAGE_BREAK_SECTION:
                body.append(r"\clearpage")
            body.append(f"\\section*{{{fmt_inline(sec)}}}")
        elif line.startswith("  - "):
            if depth < 2:
                body.append(r"\begin{itemize}")
                depth = 2
            body.append(f"  \\item {fmt_inline(line[4:].strip())}")
        elif line.startswith("- "):
            if depth == 2:
                body.append(r"\end{itemize}")
                depth = 1
            elif depth == 0:
                body.append(r"\begin{itemize}")
                depth = 1
            body.append(f"\\item {fmt_inline(line[2:].strip())}")
        else:
            close_lists(0)
            body.append(fmt_inline(line.strip()) + "\n")

    close_lists(0)

    preamble = r"""\documentclass[10pt,a4paper]{article}
\usepackage[a4paper,top=1.5cm,bottom=1.5cm,left=1.9cm,right=1.9cm]{geometry}
\usepackage{xeCJK}
\usepackage{xcolor}
\usepackage{enumitem}
\usepackage{titlesec}
\usepackage{hyperref}
\usepackage{fancyhdr}

\definecolor{primary}{HTML}{1B4F72}
\definecolor{linkblue}{HTML}{1A5FB4}
\definecolor{codebg}{HTML}{F2F4F7}
\definecolor{rulegray}{HTML}{D5DBE5}

\setCJKmainfont[BoldFont=msyhbd.ttc]{msyh.ttc}
\setCJKmonofont{msyh.ttc}
\setmainfont{Segoe UI}
\setmonofont[Scale=0.92]{Consolas}

\newcommand{\code}[1]{\colorbox{codebg}{\texttt{\small #1}}}

\hypersetup{
  colorlinks=true,
  urlcolor=linkblue,
  linkcolor=linkblue,
  pdfborder={0 0 0},
  pdftitle={上海海洋大学算法竞赛备赛参考}
}

\linespread{1.28}
\setlength{\parskip}{3.5pt}
\setlength{\parindent}{0pt}

\titleformat{\section}
  {\large\bfseries\color{primary}}
  {}{0pt}{}
  [{\color{rulegray}\titlerule[0.6pt]}]
\titlespacing*{\section}{0pt}{8pt}{4pt}

\setlist[itemize,1]{leftmargin=1.4em,itemsep=1.8pt,parsep=0pt,topsep=2.5pt,label={\color{primary}\textbullet}}
\setlist[itemize,2]{leftmargin=1.4em,itemsep=1.4pt,parsep=0pt,topsep=1.5pt,label={\color{primary}\textendash}}

\pagestyle{fancy}
\fancyhf{}
\renewcommand{\headrulewidth}{0pt}
\fancyfoot[C]{\small\color{gray}\thepage}

\begin{document}
"""
    header = f"{{\\LARGE\\bfseries\\color{{primary}} {title}}}\\par\\vspace{{6pt}}\n\n"
    return preamble + header + "\n".join(body) + "\n\n\\end{document}\n"


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    with open(SRC_MD, "r", encoding="utf-8") as f:
        tex = md_to_tex(f.read())

    with tempfile.TemporaryDirectory() as tmp:
        tex_path = os.path.join(tmp, "guide.tex")
        with open(tex_path, "w", encoding="utf-8") as f:
            f.write(tex)
        for _ in range(2):
            res = subprocess.run(
                ["xelatex", "-interaction=nonstopmode", "guide.tex"],
                cwd=tmp,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if res.returncode != 0:
                print(res.stdout[-1500:])
                sys.exit(1)
        shutil.copy2(os.path.join(tmp, "guide.pdf"), OUT_PDF)
    print(f"已生成: {OUT_PDF}")


if __name__ == "__main__":
    main()
