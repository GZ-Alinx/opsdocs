#!/usr/bin/env python3
"""灵王运维文档集合 - 静态站点生成器"""
import os
import re
import json
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape

# 导入各模块内容
from content_monitor import CONTENT

# ── 配置 ──────────────────────────────────────────────
ROOT      = Path(__file__).parent
TEMPLATES = ROOT / "templates"
OUT       = ROOT / "output"
STATIC    = ROOT / "static"

NAV = {
    "快速入门": [
        ("/docs/index.html", "文档首页"),
        ("/docs/getting-started.html", "快速开始"),
        ("/docs/glossary.html", "术语表"),
    ],
    "CICD": [
        ("/docs/cicd/jenkins.html", "Jenkins 自动化构建"),
        ("/docs/cicd/argocd.html", "ArgoCD GitOps 部署"),
        ("/docs/cicd/gitlab.html", "GitLab CI/CD"),
        ("/docs/cicd/tekton.html", "Tekton 流水线"),
        ("/docs/cicd/eks.html", "AWS EKS 集群"),
        ("/docs/cicd/pipeline.html", "Pipeline 设计与规范"),
        ("/docs/cicd/sharelib.html", "Jenkins ShareLib"),
        ("/docs/cicd/gitops.html", "GitOps 实践"),
        ("/docs/cicd/devops.html", "DevOps 标准化"),
    ],
    "监控": [
        ("/docs/monitor/prometheus.html", "Prometheus 入门与部署"),
        ("/docs/monitor/exporters.html", "多类型 Exporter 接入"),
        ("/docs/monitor/zabbix.html", "Zabbix 监控集成"),
        ("/docs/monitor/helmchart.html", "HelmChart 一键部署"),
    ],
    "日志系统": [
        ("/docs/logging/loki.html", "Loki 日志系统"),
        ("/docs/logging/efk.html", "EFK/ELK 日志集群"),
    ],
    "云数据库": [
        ("/docs/clouddb/rds.html", "AWS RDS 数据库"),
        ("/docs/clouddb/redis.html", "AWS ElastiCache Redis"),
        ("/docs/clouddb/mq.html", "AWS MQ 消息队列"),
    ],
    "基础设施": [
        ("/docs/infra/terraform.html", "Terraform 自动化"),
    ],
}

def render_markdown(text):
    """简单 Markdown → HTML 转换"""
    lines = text.expandtabs(4).splitlines()
    html  = []
    in_li = False
    in_code = False
    in_table = False
    code_buf = []

    def _esc(s):
        return (s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;"))

    def _md_inline(s):
        # bold
        s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
        # inline code
        s = re.sub(r'`(.+?)`', r'<code>\1</code>', s)
        # [text](url)
        s = re.sub(r'\[(.+?)\]\((.+?)\)', r'<a href="\2">\1</a>', s)
        return s

    i = 0
    while i < len(lines):
        line = lines[i]

        # 代码块
        if line.strip().startswith('```'):
            if not in_code:
                lang = line.strip()[3:]
                in_code = True
                code_buf = []
            else:
                in_code = False
                code_class = f' class="language-{lang}"' if lang else ''
                html.append(f'<pre><code{code_class}>')
                html.append(_esc('\n'.join(code_buf)))
                html.append(f'</code></pre>')
            i += 1
            continue

        if in_code:
            code_buf.append(line)
            i += 1
            continue

        # 标题
        m = re.match(r'^(#{1,6})\s+(.+)$', line)
        if m:
            if in_li:
                html.append('</ul>')
                in_li = False
            level = len(m.group(1))
            text  = _md_inline(m.group(2))
            html.append(f'<h{level}>{text}</h{level}>')
            i += 1
            continue

        # 表格
        if '|' in line and line.strip().startswith('|'):
            if not in_table:
                in_table = True
                headers = []
                # 解析表头
                parts = [c.strip() for c in line.split('|')[1:-1]]
                for h in parts:
                    headers.append(_md_inline(h))
                html.append('<div class="table-wrap"><table><thead><tr>')
                for h in headers:
                    html.append(f'<th>{h}</th>')
                html.append('</tr></thead><tbody>')
                i += 1
                continue
            elif line.strip() == '|---' * 10 or re.match(r'^\|[\s\-:|]+\|$', line):
                i += 1
                continue
            else:
                cells = [c.strip() for c in line.split('|')[1:-1]]
                html.append('<tr>')
                for c in cells:
                    html.append(f'<td>{_md_inline(c)}</td>')
                html.append('</tr>')
                i += 1
                continue
        else:
            if in_table:
                html.append('</tbody></table></div>')
                in_table = False

        # 列表
        m = re.match(r'^(\s*)[-*] (.*)$', line)
        if m:
            indent = len(m.group(1))
            if not in_li or indent == 0:
                if in_li:
                    html.append('</ul>')
                html.append('<ul>')
                in_li = True
            html.append(f'<li>{_md_inline(m.group(2))}</li>')
            i += 1
            continue
        else:
            if in_li:
                html.append('</ul>')
                in_li = False

        # 水平线
        if re.match(r'^---+$', line.strip()):
            html.append('<hr>')
            i += 1
            continue

        # 普通段落
        if line.strip():
            html.append(f'<p>{_md_inline(line.strip())}</p>')

        i += 1

    if in_li:
        html.append('</ul>')

    return '\n'.join(html)


def build_sidebar(current_path):
    """生成侧边栏"""
    items = []
    for section, links in NAV.items():
        section_html = f'<div class="sidebar-section"><div class="sidebar-title">{section}</div>'
        for path, label in links:
            active = ' class="active"' if current_path == path else ''
            section_html += f'<a href="{path}"{active}>{label}</a>'
        section_html += '</div>'
        items.append(section_html)
    return '\n'.join(items)


def get_breadcrumb(current_path):
    """生成面包屑"""
    for section, links in NAV.items():
        for path, label in links:
            if path == current_path:
                return f'<a href="/docs/index.html">文档首页</a> / <span>{label}</span>'
    return ''


def render_page(template_name, context):
    """渲染并输出单个页面"""
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES)),
        autoescape=select_autoescape(['html', 'xml'])
    )
    tmpl = env.get_template(template_name)
    html  = tmpl.render(**context)
    out_path = OUT / context['output_path']
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html)
    print(f"  ✓ {out_path}")


# ── 全局模板数据 ──────────────────────────────────────
def make_env(site_path=''):
    """生成模板 context"""
    return dict(
        site_path   = site_path,
        nav_items   = NAV,
        footer_year = 2026,
    )


# ── 页面内容（直接内嵌，快速生成）──────────────────────
def get_page_content(doc_key):
    return CONTENT.get(doc_key, "# 页面不存在\n")

# CI/CD 文档
from content_cicd import CONTENT as _cicd_content, PAGE_META as _cicd_meta
CONTENT.update(_cicd_content)

# 日志系统文档
from content_logging import CONTENT as _logging_content, PAGE_META as _logging_meta
CONTENT.update(_logging_content)

# 监控体系文档
from content_monitor import CONTENT as _monitor_content, PAGE_META as _monitor_meta
CONTENT.update(_monitor_content)

# 云数据库文档
from content_clouddb import CONTENT as _clouddb_content, PAGE_META as _clouddb_meta
CONTENT.update(_clouddb_content)

# 基础设施文档
from content_infra import CONTENT as _infra_content, PAGE_META as _infra_meta
CONTENT.update(_infra_content)


# ── CI/CD 页面构建 ─────────────────────────────────────
def build_cicd_pages(site_path=''):
    """渲染所有 CI/CD 页面"""
    env_base = make_env(site_path)

    for doc_key, meta in _cicd_meta.items():
        content_html = render_markdown(get_page_content(doc_key))
        ctx = dict(
            **env_base,
            title       = meta['title'],
            description = meta['description'],
            content     = content_html,
            current_path = meta['current_path'],
            output_path  = meta['output_path'],
            breadcrumb  = get_breadcrumb(meta['current_path']) or '',
        )
        ctx['nav_items'] = NAV
        render_page('base.html', ctx)


# ── 日志系统页面构建 ───────────────────────────────────
def build_logging_pages(site_path=''):
    """渲染所有日志系统页面"""
    env_base = make_env(site_path)
    breadcrumb_base = get_breadcrumb

    for doc_key, meta in _logging_meta.items():
        content_html = render_markdown(get_page_content(doc_key))
        ctx = dict(
            **env_base,
            title       = meta['title'],
            description = meta['description'],
            content     = content_html,
            current_path = meta['current_path'],
            output_path  = meta['output_path'],
            breadcrumb  = breadcrumb_base(meta['current_path']) or '',
        )
        # 动态注入 nav_items（sidebar）
        ctx['nav_items'] = NAV
        render_page('base.html', ctx)


# ── 监控体系页面构建 ───────────────────────────────────
def build_monitor_pages(site_path=''):
    """渲染所有监控体系页面"""
    env_base = make_env(site_path)
    breadcrumb_base = get_breadcrumb

    for doc_key, meta in _monitor_meta.items():
        content_html = render_markdown(get_page_content(doc_key))
        ctx = dict(
            **env_base,
            title       = meta['title'],
            description = meta['description'],
            content     = content_html,
            current_path = meta['current_path'],
            output_path  = meta['output_path'],
            breadcrumb  = breadcrumb_base(meta['current_path']) or '',
        )
        ctx['nav_items'] = NAV
        render_page('base.html', ctx)


# ── 云数据库页面构建 ───────────────────────────────────
def build_clouddb_pages(site_path=''):
    """渲染所有云数据库页面"""
    env_base = make_env(site_path)
    breadcrumb_base = get_breadcrumb

    for doc_key, meta in _clouddb_meta.items():
        content_html = render_markdown(get_page_content(doc_key))
        ctx = dict(
            **env_base,
            title       = meta['title'],
            description = meta['description'],
            content     = content_html,
            current_path = meta['current_path'],
            output_path  = meta['output_path'],
            breadcrumb  = breadcrumb_base(meta['current_path']) or '',
        )
        ctx['nav_items'] = NAV
        render_page('base.html', ctx)


# ── 基础设施页面构建 ───────────────────────────────────
def build_infra_pages(site_path=''):
    """渲染所有基础设施页面"""
    env_base = make_env(site_path)
    breadcrumb_base = get_breadcrumb

    for doc_key, meta in _infra_meta.items():
        content_html = render_markdown(get_page_content(doc_key))
        ctx = dict(
            **env_base,
            title       = meta['title'],
            description = meta['description'],
            content     = content_html,
            current_path = meta['current_path'],
            output_path  = meta['output_path'],
            breadcrumb  = breadcrumb_base(meta['current_path']) or '',
        )
        ctx['nav_items'] = NAV
        render_page('base.html', ctx)


if __name__ == '__main__':
    import sys
    site_path = sys.argv[1] if len(sys.argv) > 1 else ''
    print('Building CI/CD pages...')
    build_cicd_pages(site_path)
    print('Building logging pages...')
    build_logging_pages(site_path)
    print('Building monitor pages...')
    build_monitor_pages(site_path)
    print('Building clouddb pages...')
    build_clouddb_pages(site_path)
    print('Building infra pages...')
    build_infra_pages(site_path)
    print('Done.')



def build_index():
    env = Environment(loader=FileSystemLoader(str(TEMPLATES)), autoescape=select_autoescape(['html','xml']))
    tmpl = env.get_template('index.html')
    html = tmpl.render(
        title="文档首页",
        current_path="/docs/index.html",
        breadcrumb='<a href="/docs/index.html">文档首页</a>',
        nav_items=NAV,
        content="",
        site_path="",
        footer_year=2026,
    )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'docs' / 'index.html').write_text(html)
    print(f"  ✓ {OUT / 'docs' / 'index.html'}")

if __name__ == '__main__':
    import content_cicd, content_monitor, content_logging, content_clouddb, content_infra
    CONTENT.update(getattr(content_cicd, 'CONTENT', {}))
    CONTENT.update(getattr(content_monitor, 'CONTENT', {}))
    CONTENT.update(getattr(content_logging, 'CONTENT', {}))
    CONTENT.update(getattr(content_clouddb, 'CONTENT', {}))
    CONTENT.update(getattr(content_infra, 'CONTENT', {}))

    import sys
    target = sys.argv[1] if len(sys.argv) > 1 else 'all'

    if target == 'all':
        build_cicd_pages()
        build_monitor_pages()
        build_logging_pages()
        build_clouddb_pages()
        build_infra_pages()
        build_index()
    elif target == 'cicd':
        build_cicd_pages()
    elif target == 'monitor':
        build_monitor_pages()
    elif target == 'logging':
        build_logging_pages()
    elif target == 'clouddb':
        build_clouddb_pages()
    elif target == 'infra':
        build_infra_pages()
    elif target == 'index':
        build_index()
    print("Done.")
