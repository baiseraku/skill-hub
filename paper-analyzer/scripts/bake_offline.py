#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""paper-analyzer · 烘焙为完全离线静态版（Round 5 第四步，强制）

把 standalone 单文件版里仍走 CDN 的 KaTeX 与 Mermaid 固化成静态标记，产出一个
断网、进受限 iframe（如 Zotero 阅读器）都能完整显示的最终交付件：

  1. headless Chromium 打开页面（file:// 直开），等 KaTeX auto-render 与 Mermaid 渲染完成；
  2. 保留 KaTeX 渲染结果（.katex 标记，$$ 与行内 $ 公式都支持）；页面引用了 katex.min.css
     就把它连同全部 woff2 字体内联成 <style>（字体转 data: URL，woff/ttf 备选格式剪掉）；
  3. Mermaid 渲染结果固化为内联 SVG；
  4. 删除页面里全部指向 http(s) 与协议相对（//host/…）的外链 <script>/<link>，
     以及 KaTeX/Mermaid 的渲染器内联脚本；
  5. 断网复验：重新加载烘焙结果并阻断一切 http(s) 请求，核对公式块数/图表数/图片
     加载与源文件一致、CSS 落地后才落盘，失败则原文件保持不动。

资源来源（按优先级）：
  - skill 自带 `vendor/`（katex.min.css/js、auto-render、mermaid.min.js、20 个 woff2 字体）：
    渲染时把页面里的 CDN URL 改写为本地 file:// 路径，样式与字体直接读本地——整个烘焙
    过程零网络，也绕开系统代理问题；
  - vendor 缺失时回退 CDN / npmmirror 镜像 / --no-proxy-server 直连逐档重试，且经网络
    抓到的 css 与字体会自动补种进 vendor/，下次起即为离线。

烘焙是破坏性转换：文件里不再有 `$$` 源码，之后改内容必须回 index.html 改了重转。

用法:
  <venv>/bin/python bake_offline.py index_standalone.html            # 就地烘焙（自动备份 .bak）
  <venv>/bin/python bake_offline.py in.html --out final.html         # 指定输出
  <venv>/bin/python bake_offline.py index_standalone.html --check    # 只检查是否已烘焙，不改写
  <venv>/bin/python bake_offline.py in.html --shot shot.png          # 复验通过后补一张首屏截图供目视

退出码: 0 = 完全离线（或已是烘焙版/无需烘焙）；2 = 还有 CDN 依赖（--check 时=尚未烘焙）；
        1 = 用法/文件/复验失败

依赖: playwright（复用本机 Chromium，探测顺序同 verify_render.py，不下载）。
"""
import argparse
import base64
import glob
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urljoin

CHROMIUM_GLOBS = [
    "~/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-*/chrome-headless-shell",
    "~/Library/Caches/ms-playwright/chromium-*/chrome-mac-*/Chromium.app/Contents/MacOS/Chromium",
    "~/.cache/ms-playwright/chromium_headless_shell-*/chrome-linux*/chrome-headless-shell",
    "~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome",
]

FONT_MIME = {".woff2": "font/woff2", ".woff": "font/woff", ".ttf": "font/ttf", ".otf": "font/otf"}

BAKED_MARKER = '<meta name="paper-analyzer-baked" content="fully-offline">'

MIRROR_BASE = "https://registry.npmmirror.com"

# KaTeX auto-render 默认忽略的标签：其中的 $$ 不渲染，计数时必须剔除，否则计数虚高导致假超时
IGNORED_TAGS = ("script", "style", "textarea", "noscript", "pre", "code")

VENDOR_DIR = Path(__file__).resolve().parent.parent / "vendor"

# CDN URL → vendor 文件的映射（按文件名匹配，不锁定版本号）
VENDOR_MAP = (  # (CDN 正则, vendor 相对路径)
    (r"katex@[^/]+/dist/katex\.min\.css", "katex/katex.min.css"),
    (r"katex@[^/]+/dist/katex\.min\.js", "katex/katex.min.js"),
    (r"katex@[^/]+/dist/contrib/auto-render\.min\.js", "katex/auto-render.min.js"),
    (r"mermaid@[^/]+/dist/mermaid\.min\.js", "mermaid.min.js"),
)


def find_chromium():
    env = os.environ.get("CHROMIUM_PATH")
    if env:
        if os.path.exists(env):
            return env
        print(f"⚠ CHROMIUM_PATH 指定的二进制不存在，改用自动探测: {env}")
    for pat in CHROMIUM_GLOBS:
        hits = sorted(glob.glob(os.path.expanduser(pat)))
        if hits:
            return hits[-1]
    return None


def body_source(html: str) -> str:
    """取 <body> 内内容；<body> 带属性或缺失时也能正确切分。"""
    return re.split(r"<body\b[^>]*>", html, maxsplit=1, flags=re.I)[-1]


def strip_ignored(text: str) -> str:
    for tag in IGNORED_TAGS:
        text = re.sub(rf"<{tag}\b[^>]*>.*?</{tag}>", "", text, flags=re.I | re.S)
    return text


def count_dollars(html: str) -> int:
    """正文里的 $$ 个数（已剔除 pre/code 等不渲染区域）。公式块数 = 个数 // 2。"""
    return strip_ignored(body_source(html)).count("$$")


def count_class_token(html: str, token: str) -> int:
    """class 列表里含指定词法单元（精确匹配，不误伤 mermaidTooltip 之类）的元素数。"""
    return sum(
        1 for m in re.finditer(r'class\s*=\s*(["\'])(.*?)\1', html, re.I)
        if token in m.group(2).split()
    )


def external_refs(html: str):
    """页面仍依赖网络的所有引用：外链脚本/样式/图片（含协议相对 //host/…）、CSS url()、渲染器内联脚本。"""
    out = []
    pats = (
        (r'<script\b[^>]*?\bsrc\s*=\s*["\']((?:https?:)?//[^"\']+)', "script"),
        (r'<link\b[^>]*?\bhref\s*=\s*["\']((?:https?:)?//[^"\']+)', "link"),
        (r'<img\b[^>]*?\bsrc\s*=\s*["\']((?:https?:)?//[^"\']+)', "image"),
        (r"url\(\s*[\"']?((?:https?:)?//[^)\"']+)", "css url()"),
    )
    for pat, kind in pats:
        for m in re.finditer(pat, html, re.I):
            out.append((kind, m.group(1)))
    for m in re.finditer(r"<script\b[^>]*>(.*?)</script>", html, re.I | re.S):
        body = m.group(1)
        if "mermaid.initialize" in body or "renderMathInElement" in body:
            out.append(("renderer inline script", body.strip()[:60]))
    return out


def katex_css_url(html: str):
    m = re.search(
        r'<link\b[^>]*?rel=["\']stylesheet["\'][^>]*?href=["\']([^"\']*katex[^"\']*)["\']',
        html, re.I) or re.search(
        r'<link\b[^>]*?href=["\']([^"\']*katex[^"\']*\.css[^"\']*)["\']', html, re.I)
    return m.group(1) if m else None


def vendor_ready() -> bool:
    """vendor 是否齐全：四个脚本/样式 + 至少 1 个字体文件。"""
    for _pat, rel in VENDOR_MAP:
        if not (VENDOR_DIR / rel).is_file():
            return False
    return any((VENDOR_DIR / "katex/fonts").glob("*.woff2"))


def rewrite_to_vendor(html: str) -> str:
    """把页面里的 CDN URL 改写为 vendor 的 file:// 路径（渲染阶段零网络）。"""

    def repl(m):
        for pat, rel in VENDOR_MAP:
            if re.fullmatch(pat, m.group(2)):
                return f"{m.group(1)}file://{VENDOR_DIR / rel}{m.group(3)}"
        return m.group(0)

    pats = "|".join(pat for pat, _ in VENDOR_MAP)
    return re.sub(
        rf'((?:src|href)\s*=\s*["\'])https://cdn\.jsdelivr\.net/npm/({pats})(["\'])',
        repl, html, flags=re.I)


def rewrite_jsdelivr(html: str) -> str:
    """jsdelivr → npmmirror：cdn.jsdelivr.net/npm/name@ver/rest → registry.npmmirror.com/name/ver/files/rest。
    jsdelivr 在部分网络环境下不可达/过慢，npmmirror 稳定；仅重写 src/href 属性里的 URL。"""
    def repl(m):
        url = m.group(2)
        pkg_ver, sep, rest = url.partition("/")
        if not sep or "@" not in pkg_ver:
            return m.group(0)
        name, _, ver = pkg_ver.rpartition("@")
        return f"{m.group(1)}{MIRROR_BASE}/{name}/{ver}/files/{rest}{m.group(3)}"

    return re.sub(
        r'((?:src|href)\s*=\s*["\'])https://cdn\.jsdelivr\.net/npm/([^"\']+)(["\'])',
        repl, html, flags=re.I)


def http_get(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except (urllib.error.URLError, urllib.error.HTTPError, OSError) as e:
        print(f"× 抓取失败（vendor 缺失时烘焙需一次网络；也可手动把 katex/mermaid 资源"
              f"补进 {VENDOR_DIR}）: {url}\n  {e}")
        sys.exit(1)


def seed_vendor_from_url(css_text: str, css_url: str) -> None:
    """把经网络抓到的 KaTeX css 与字体补种进 vendor/（尽力而为，失败不影响本次交付）。"""
    try:
        (VENDOR_DIR / "katex/fonts").mkdir(parents=True, exist_ok=True)
        (VENDOR_DIR / "katex/katex.min.css").write_text(css_text, encoding="utf-8")
        for ref in set(re.findall(r"url\((fonts/[^)]+?\.woff2)\)", css_text)):
            raw = http_get(urljoin(css_url, ref))
            (VENDOR_DIR / "katex" / ref).write_bytes(raw)
        print(f"  已把本次抓取的 css 与字体补种进 {VENDOR_DIR}/katex（下次烘焙离线可用）")
    except OSError as e:
        print(f"  ⚠ vendor 补种失败（不影响本次交付）: {e}")


def inline_css_fonts(css: str, css_url: str) -> str:
    """剪掉非首选字体格式，把其余 url() 引用全部转 data: URL。
    vendor 有本地字体就读本地，否则走网络（抓到的同时补种 vendor）。"""
    if ".woff2" in css:  # 仅当存在 woff2 备选时才剪，避免把唯一格式误剪
        css = re.sub(r',?\s*url\([^)]+\)\s*format\(["\']?(?:woff|truetype)["\']?\)', "", css)
    local_fonts = VENDOR_DIR / "katex/fonts"

    def repl(m):
        ref = m.group(1).strip()
        if ref.startswith("data:"):
            return m.group(0)
        local = local_fonts / Path(ref).name
        if local.is_file():
            raw = local.read_bytes()
            src_desc = f"{local.name}（本地 vendor）"
        else:
            abs_url = ref if ref.startswith("http") else urljoin(css_url, ref)
            raw = http_get(abs_url)
            src_desc = f"{Path(abs_url).name}"
            try:
                (VENDOR_DIR / "katex/fonts").mkdir(parents=True, exist_ok=True)
                local.write_bytes(raw)
            except OSError:
                pass
        mime = FONT_MIME.get(local.suffix.lower(), "application/octet-stream")
        print(f"    字体 {src_desc}（{len(raw)/1024:.0f} KB）")
        return f"url(data:{mime};base64,{base64.b64encode(raw).decode()})"

    return re.sub(r"url\(\s*['\"]?([^'\")]+)['\"]?\s*\)", repl, css)


def load_katex_css(css_url: str) -> str:
    vendor_css = VENDOR_DIR / "katex/katex.min.css"
    if vendor_css.is_file():
        print("KaTeX 样式与字体：读取 skill 内置 vendor/（零网络）")
        return vendor_css.read_text(encoding="utf-8")
    print("抓取 KaTeX 样式与字体（vendor 缺失，需一次网络；完成后自动补种 vendor）:")
    css = http_get(css_url).decode("utf-8")
    seed_vendor_from_url(css, css_url)
    return css


def wait_rendered(page, expect_display: int, timeout_ms: int):
    """轮询直到渲染收尾（公式块完成数含错误块，避免渲染错误被超时分支遮蔽）。超时返回 None。"""
    deadline = time.time() * 1000 + timeout_ms
    while time.time() * 1000 < deadline:
        s = page.evaluate(
            """() => {
                const kd = document.querySelectorAll('.katex-display').length;
                const errs = document.querySelectorAll('.katex-error').length;
                const pres = Array.from(document.querySelectorAll('pre.mermaid, .mermaid'));
                const done = pres.filter(
                    e => e.getAttribute('data-processed') === 'true'
                         || e.querySelector('svg')).length;
                return {kd, errs,
                        katexAny: document.querySelectorAll('.katex').length,
                        mTotal: pres.length, mDone: done,
                        mSvg: document.querySelectorAll('.mermaid svg, pre.mermaid svg').length};
            }"""
        )
        katex_done = (s["kd"] + s["errs"]) >= expect_display
        mermaid_done = s["mTotal"] == 0 or s["mDone"] == s["mTotal"]
        if katex_done and mermaid_done:
            return s
        page.wait_for_timeout(300)
    return None


def main():
    ap = argparse.ArgumentParser(
        description="paper-analyzer 烘焙：CDN 公式/图表 → 完全离线静态单文件", add_help=True)
    ap.add_argument("target", help="standalone HTML 路径（应已由 inline_images.py 内嵌全部图片）")
    ap.add_argument("--out", help="输出路径（默认就地覆盖，自动备份 .bak）")
    ap.add_argument("--check", action="store_true", help="只检查是否已烘焙，不改写")
    ap.add_argument("--shot", help="断网复验通过后输出一张首屏截图到此路径，供目视抽查")
    ap.add_argument("--timeout", type=int, default=30000, help="等待渲染完成的毫秒数")
    try:
        args = ap.parse_args()
    except SystemExit as e:
        return 0 if e.code in (0, None) else 1  # --help→0；用法错误→1，不与"2=尚未烘焙"撞车

    src = Path(args.target)
    if not src.is_file():
        print(f"✗ 找不到文件: {src}")
        return 1
    out = Path(args.out) if args.out else src
    if out.is_dir():
        print(f"✗ --out 指向已存在的目录，请给出完整文件路径: {out}")
        return 1
    if not out.parent.is_dir():
        print(f"✗ --out 的父目录不存在: {out.parent}")
        return 1

    html = src.read_text(encoding="utf-8")
    dollars = count_dollars(html)
    expect_display = dollars // 2
    expect_mermaid = count_class_token(html, "mermaid")
    n_imgs = len(re.findall(r"<img\b", html, re.I))
    ext = external_refs(html)
    css_url = katex_css_url(html)

    print(f"源文件   : {src}（{src.stat().st_size/1024/1024:.1f} MB）")
    print(f"内容     : $$ 公式块 {expect_display}，mermaid 图 {expect_mermaid}，<img> {n_imgs}，"
          f"外链依赖 {len(ext)}")

    if args.check:
        if ext or dollars:
            kinds = sorted({k for k, _ in ext})
            print(f"✗ 尚未烘焙：{'仍有外链依赖' if ext else '正文仍含未渲染的 $$ 源码'}"
                  + (f"（{', '.join(kinds)}），离线/受限 iframe 打开时公式与图表会缺失" if ext else ""))
            for k, u in ext[:6]:
                print(f"    [{k}] {u[:88]}")
            return 2
        if BAKED_MARKER in html:
            print("✓ 已是烘焙后的完全离线版（无外链依赖，公式为静态 .katex 标记）")
        else:
            print("✓ 无外链依赖、无未渲染公式，无需烘焙")
        return 0

    if BAKED_MARKER in html:
        print("✓ 已是烘焙后的完全离线版，无需重跑；要改内容请回 index.html 重走第三、四步")
        return 0

    # 图片必须先由 inline_images.py 内嵌，否则烘焙产物带着相对路径图出门就裂
    local_imgs = re.findall(
        r'<img\b[^>]*?\bsrc\s*=\s*["\'](?!data:|(?:https?:)?//)([^"\']+)', html, re.I)
    if local_imgs:
        print(f"✗ 还有 {len(local_imgs)} 张图片未内嵌（如 {local_imgs[0][:60]}）。"
              f"先跑 inline_images.py，再烘焙")
        return 1

    if expect_display and not css_url:
        print("✗ 页面有公式块但找不到 katex.min.css 的 <link>，烘焙会丢公式样式，终止")
        return 1

    chromium = find_chromium()
    if not chromium:
        sys.exit("× 本机没有可复用的 Playwright Chromium（探测顺序同 verify_render.py）；"
                 "是否下载请先与用户确认（约 150MB+），本脚本不自动下载")
    print(f"Chromium : {chromium}")

    from playwright.sync_api import sync_playwright

    tmp_renders = []  # 本函数创建的临时渲染源，结束时统一清理
    stats = page = browser = None
    use_vendor = vendor_ready()

    with sync_playwright() as p:

        def attempt(path_obj):
            # 不用 wait_until="load"：load 要等 CDN 资源全部到位，CDN 慢/断时会白等 30s；
            # DOM 就绪即继续，渲染收尾由 wait_rendered 轮询兜底
            page.goto("file://" + str(path_obj.resolve()), wait_until="domcontentloaded")
            return wait_rendered(page, expect_display, args.timeout)

        def prep(kind):
            """准备该档渲染源，返回文件路径；css_url 会被就地切到对应来源。"""
            nonlocal css_url
            if kind == "vendor":
                text = rewrite_to_vendor(html)
            elif kind == "mirror":
                text = rewrite_jsdelivr(html)
            else:
                return src
            tmp = src.with_name(f"{src.stem}.{kind}.tmp.html")
            tmp.write_text(text, encoding="utf-8")
            tmp_renders.append(tmp)
            if kind == "mirror":
                css_url = katex_css_url(text) or css_url
            return tmp

        # 回退梯子：vendor（零网络，首选）→ CDN → 直连 → npmmirror 镜像 → 直连+镜像。
        # 常见故障：系统代理对 CDN 不通（curl 直连却正常）、jsdelivr 不可达
        combos = []
        if use_vendor:
            combos.append(("vendor", False))
        combos += [("cdn", False), ("cdn", True), ("mirror", False), ("mirror", True)]

        for i, (kind, no_proxy) in enumerate(combos):
            browser = p.chromium.launch(
                executable_path=chromium,
                args=["--no-proxy-server"] if no_proxy else [])
            page = browser.new_page(viewport={"width": 1000, "height": 1300})
            stats = attempt(prep(kind))
            if stats is not None:
                break
            if i < len(combos) - 1:
                # 保留最后一轮的 browser/page 供失败诊断；其余打印快照后关闭进下一档
                snap = page.evaluate(
                    """() => ({
                        katexLoaded: typeof katex === 'object' || typeof katex === 'function',
                        errs: document.querySelectorAll('.katex-error').length,
                        kd: document.querySelectorAll('.katex-display').length,
                    })"""
                )
                tags = [t for t, on in (("vendor", kind == "vendor"),
                                        ("直连", no_proxy),
                                        ("npmmirror 镜像", kind == "mirror")) if on]
                print(f"ℹ 本次渲染未完成（{' + '.join(tags) or '默认网络设置'}，"
                      f"katex加载={'是' if snap['katexLoaded'] else '否'}，"
                      f"已渲染块 {snap['kd']}，错误 {snap['errs']}），自动切换下一档重试…")
                browser.close()
                browser = page = None

        def render_fail_diag():
            # 超时未必是网络慢：auto-render 遇非法公式默认抛错并中止整段渲染，
            # 此时既没有 .katex-error 也没有渲染块，只剩未消费的 $$。先诊断再报错。
            diag = page.evaluate(
                """() => ({
                    katexLoaded: typeof katex === 'object' || typeof katex === 'function',
                    autoLoaded: typeof renderMathInElement === 'function',
                    errs: document.querySelectorAll('.katex-error').length,
                    dollars: (document.body.innerText.match(/\\$\\$/g) || []).length,
                })"""
            )
            browser.close()
            for t in tmp_renders:
                t.unlink(missing_ok=True)
            if diag["errs"]:
                print(f"× {diag['errs']} 处 KaTeX 渲染错误（.katex-error），"
                      f"回 index.html 修公式后重新走第三步→第四步")
            elif not diag["katexLoaded"] or not diag["autoLoaded"]:
                print("× KaTeX 脚本未加载成功（vendor 与 CDN/镜像/直连均失败或 vendor 缺失且"
                      "网络不可达）；vendor 缺失时请检查网络，或手动把 katex/mermaid 资源补进 "
                      f"{VENDOR_DIR}")
            elif diag["dollars"]:
                print(f"× 渲染中止后仍有 {diag['dollars']} 个 $$ 未消费：多为非法公式使 "
                      f"KaTeX 抛错中断了 auto-render（错误公式之前的已渲染，之后的全部未动），"
                      f"回 index.html 检查公式后重新走第三步→第四步")
            else:
                print("× 等待渲染超时且页面无公式动静：大概率 Mermaid 脚本未加载或语法非法"
                      "（见浏览器控制台报错）")
            return 1

        if stats is None:
            return render_fail_diag()
        if stats["errs"]:
            browser.close()
            for t in tmp_renders:
                t.unlink(missing_ok=True)
            print(f"× {stats['errs']} 处 KaTeX 渲染错误（.katex-error），"
                  f"回 index.html 修公式后重新走第三步→第四步")
            return 1
        if stats["katexAny"] and not css_url:
            browser.close()
            for t in tmp_renders:
                t.unlink(missing_ok=True)
            print("× 页面渲染出了 KaTeX 公式，但没有引用 katex.min.css，烘焙无法内联样式；"
                  "在 index.html 的 <head> 补上 katex.min.css 的 <link> 后重走第三步→第四步")
            return 1
        print(f"渲染完成 : .katex-display {stats['kd']}，mermaid svg {stats['mSvg']}")
        # 用 getAttribute 而非 .src/.href 属性：协议相对（//host/…）在 file:// 页面里
        # 会被解析成 file://host/…，属性值失真导致漏删
        page.evaluate(
            """() => {
                const ext = (u) => /^https?:/.test(u) || u.startsWith('//')
                    || (u.startsWith('file://') && u.includes('/vendor/'));
                document.querySelectorAll('script[src]').forEach(s => {
                    if (ext(s.getAttribute('src') || '')) s.remove();
                });
                document.querySelectorAll('script').forEach(s => {
                    if (/mermaid\\.initialize|renderMathInElement/.test(s.textContent))
                        s.remove();
                });
                document.querySelectorAll('link[href]').forEach(l => {
                    if (ext(l.getAttribute('href') || '')) l.remove();
                });
            }"""
        )
        page.wait_for_timeout(200)
        baked = page.content()
        browser.close()
        for t in tmp_renders:
            t.unlink(missing_ok=True)

    if css_url:
        css = load_katex_css(css_url)
        style = f"{BAKED_MARKER}<style>\n{inline_css_fonts(css, css_url)}\n</style>\n"
        if "</head>" in baked:
            baked = baked.replace("</head>", style + "</head>", 1)
        else:
            baked = re.sub(r"(<head\b[^>]*>)", r"\1" + style, baked, count=1, flags=re.I)
        # 注入断言：防止 replace 静默失效产出无样式产物
        if BAKED_MARKER not in baked or "@font-face" not in baked:
            print("× KaTeX 样式注入失败（找不到 </head>/<head> 且无 fallback），产物未落盘")
            return 2

    leftover = external_refs(baked)
    if leftover:
        print(f"✗ 烘焙后仍有 {len(leftover)} 处外链依赖，产物未落盘：")
        for k, u in leftover[:8]:
            print(f"    [{k}] {u[:88]}")
        return 2

    # 断网复验：阻断一切 http(s) 请求重新加载，核对公式/图表/图片与源一致
    tmp = src.with_name(src.stem + ".baking.tmp.html")
    tmp.write_text(baked, encoding="utf-8")

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chromium)
        ctx = browser.new_context(viewport={"width": 1000, "height": 1300})
        ctx.route("**/*", lambda route: (
            route.abort() if route.request.url.startswith("http") else route.continue_()))
        page = ctx.new_page()
        page.goto("file://" + str(tmp.resolve()), wait_until="domcontentloaded")
        page.wait_for_timeout(800)
        v = page.evaluate(
            """() => {
                const kd = document.querySelectorAll('.katex-display').length;
                const imgs = Array.from(document.images);
                return {kd,
                        svg: document.querySelectorAll('.mermaid svg, pre.mermaid svg').length,
                        imgs: imgs.length, loaded: imgs.filter(i => i.naturalWidth > 0).length,
                        dollar: Array.from(document.querySelectorAll(
                                     'p,td,figcaption,li,h2,h3'))
                                     .filter(e => e.innerText.includes('$')).length};
            }"""
        )
        ok = (v["kd"] == expect_display and v["svg"] == expect_mermaid
              and v["imgs"] == n_imgs and v["loaded"] == n_imgs and v["dollar"] == 0)
        print(f"断网复验 : 公式块 {v['kd']}/{expect_display}，mermaid {v['svg']}/{expect_mermaid}，"
              f"图片 {v['loaded']}/{v['imgs']}，$ 残留 {v['dollar']}")
        if ok and args.shot:
            page.screenshot(path=args.shot, type="png")
            print(f"首屏截图 → {args.shot}")
        browser.close()

    if not ok:
        tmp.unlink(missing_ok=True)
        print("× 断网复验未通过，原文件保持不动。常见原因：字体没抓全、CSS 注入失效、"
              "页面内还有按网络条件变化的逻辑")
        return 1

    if out.resolve() == src.resolve():
        shutil.copy2(src, src.with_suffix(src.suffix + ".bak"))
        print(f"已备份原文件 → {src.name}.bak")
    shutil.move(str(tmp), str(out))
    print(f"✓ 烘焙完成（{out.stat().st_size/1024/1024:.1f} MB）→ {out}")
    print("✓ 完全离线：断网、受限 iframe（Zotero 阅读器等）均可完整显示公式与图表")
    return 0


if __name__ == "__main__":
    sys.exit(main())
