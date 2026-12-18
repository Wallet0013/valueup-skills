"""iroha/ の Markdown から、目次を1枚で通読できる閲覧用 HTML を生成します。

使い方: python3 tools/build_iroha_page.py <出力先.html>
"""
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IROHA = ROOT / "iroha"
GH = "https://github.com/Wallet0013/valueup-skills/blob/main/iroha/"

CHAPTERS = [
    ("00-introduction", []),
    ("01-diagnosis", ["01-earning-power", "02-reproducibility", "03-information-foundation", "04-prioritization"]),
    ("02-strategy", []),
    ("03-offering", []),
    ("04-preparation", []),
    ("05-account-plan", []),
    ("06-execution", []),
    ("07-management", []),
    ("08-learning", []),
    ("99-appendix", []),
]


SKILLS = ROOT / "skills"
SKILL_DOCS = {
    "account-plan": ["references/structure.md", "references/checklist.md", "references/review-summary.md", "references/account-tiering.md"],
}
SKILL_FILES = {}
for _sk, _refs in SKILL_DOCS.items():
    SKILL_FILES[(SKILLS / _sk / "SKILL.md").resolve()] = "k-" + _sk
    for _r in _refs:
        SKILL_FILES[(SKILLS / _sk / _r).resolve()] = "k-" + _sk + "-" + Path(_r).stem


def anchor(rel: str) -> str:
    return "s-" + re.sub(r"[^a-z0-9]+", "-", rel.lower()).strip("-")


def resolve_link(href: str, base: Path) -> str:
    if href.startswith("http"):
        return href
    target = (base / href).resolve()
    if target in SKILL_FILES:
        return "#" + SKILL_FILES[target]
    if not target.is_relative_to(IROHA):
        return GH.replace("/iroha/", "/") + target.relative_to(ROOT).as_posix()
    rel = target.relative_to(IROHA).as_posix()
    if rel.endswith("README.md"):
        d = rel[: -len("README.md")].rstrip("/")
        if d.startswith("99-appendix/") or d == "":
            return GH + rel
        return "#" + anchor(d)
    return GH + rel


def inline(text: str, base: Path) -> str:
    out, pos = [], 0
    for m in re.finditer(r"\[([^\]]+)\]\(([^)]+)\)|`([^`]+)`|\*\*([^*]+)\*\*", text):
        out.append(html.escape(text[pos:m.start()]))
        if m.group(1):
            href = resolve_link(m.group(2), base)
            ext = ' target="_blank" rel="noopener"' if href.startswith("http") else ""
            out.append(f'<a href="{html.escape(href)}"{ext}>{html.escape(m.group(1))}</a>')
        elif m.group(3):
            out.append(f"<code>{html.escape(m.group(3))}</code>")
        else:
            out.append(f"<strong>{html.escape(m.group(4))}</strong>")
        pos = m.end()
    out.append(html.escape(text[pos:]))
    return "".join(out)


def render(md: str, base: Path, shift: int, skip_h1: bool) -> tuple[str, str, str]:
    """Markdown を HTML に変換します。戻り値は (見出し, 本文HTML, 冒頭段落)。"""
    if md.startswith("---\n"):
        md = md.split("\n---\n", 1)[1]
    lines = md.splitlines()
    title, lead, out, i = "", "", [], 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                i += 1
            i += 1
            continue
        m = re.match(r"^(#+)\s+(.*)", line)
        if m:
            level = len(m.group(1))
            if level == 1:
                title = m.group(2)
                if not skip_h1:
                    out.append(f"<h{1 + shift}>{inline(title, base)}</h{1 + shift}>")
            else:
                h = min(level + shift, 6)
                out.append(f"<h{h}>{inline(m.group(2), base)}</h{h}>")
            i += 1
        elif line.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                items.append("<li>" + inline(re.sub(r"^\[[ x]\] ", "☐ ", lines[i][2:]), base) + "</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
        elif re.match(r"^\d+\. ", line):
            items = []
            while i < len(lines) and re.match(r"^\d+\. ", lines[i]):
                items.append("<li>" + inline(re.sub(r"^\d+\. ", "", lines[i]), base) + "</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[1:] if not set("".join(r)) <= set("-: ")]
            t = "<thead><tr>" + "".join(f"<th>{inline(c, base)}</th>" for c in head) + "</tr></thead>"
            t += "<tbody>" + "".join(
                "<tr>" + "".join(f"<td>{inline(c, base)}</td>" for c in r) + "</tr>" for r in body
            ) + "</tbody>"
            out.append(f'<div class="scroll"><table>{t}</table></div>')
        elif line.strip():
            para = []
            while i < len(lines) and lines[i].strip() and not re.match(r"^(#|- |\||```|\d+\. )", lines[i]):
                para.append(lines[i])
                i += 1
            p = inline(" ".join(para), base)
            if not lead and len(out) <= 1:
                lead = p
            out.append(f"<p>{p}</p>")
        else:
            i += 1
    return title, "\n".join(out), lead


def build() -> str:
    nav, body, cards = [], [], []
    for ch, subs in CHAPTERS:
        base = IROHA / ch
        title, content, lead = render((base / "README.md").read_text(), base, 1, True)
        parts = [f'<section class="chapter" id="{anchor(ch)}"><h2>{inline(title, base)}</h2>{content}']
        sub_nav = []
        for s in subs:
            sb = base / s
            st, sc, _ = render((sb / "README.md").read_text(), sb, 2, True)
            parts.append(f'<div class="sub" id="{anchor(ch + "/" + s)}"><h3>{inline(st, sb)}</h3>{sc}</div>')
            sub_nav.append(f'<li><a href="#{anchor(ch + "/" + s)}">{html.escape(st)}</a></li>')
        parts.append("</section>")
        body.append("".join(parts))
        nav.append(
            f'<li><a href="#{anchor(ch)}">{html.escape(title)}</a>'
            + (f"<ul>{''.join(sub_nav)}</ul>" if sub_nav else "")
            + "</li>"
        )
        cards.append((ch, title))
    for sk, refs in SKILL_DOCS.items():
        sd = SKILLS / sk
        _, content, _ = render((sd / "SKILL.md").read_text(), sd, 1, True)
        title = f"Skill　{sk}"
        parts = [f'<section class="chapter" id="k-{sk}"><h2>{html.escape(title)}</h2>{content}']
        sub_nav = []
        for r in refs:
            rf = sd / r
            st, sc, _ = render(rf.read_text(), rf.parent, 2, True)
            aid = f"k-{sk}-{Path(r).stem}"
            parts.append(f'<div class="sub" id="{aid}"><h3>{html.escape(st)}</h3>{sc}</div>')
            sub_nav.append(f'<li><a href="#{aid}">{html.escape(st)}</a></li>')
        parts.append("</section>")
        body.append("".join(parts))
        nav.append(f'<li><a href="#k-{sk}">{html.escape(title)}</a><ul>{"".join(sub_nav)}</ul></li>')
    top_title, _, top_lead = render((IROHA / "README.md").read_text(), IROHA, 0, True)
    m = re.search(r"## 未決事項\n(.*?)(\n## |\Z)", (IROHA / "README.md").read_text(), re.S)
    pending = render("## 未決事項\n" + m.group(1), IROHA, 0, True)[1] if m else ""
    tpl = (Path(__file__).parent / "iroha_page_template.html").read_text()
    link = lambda ch: f'href="#{anchor(ch)}"'
    return (
        tpl.replace("{{TITLE}}", html.escape(top_title))
        .replace("{{LEAD}}", top_lead)
        .replace("{{NAV}}", "".join(nav))
        .replace("{{BODY}}", "\n".join(body))
        .replace("{{PENDING}}", pending)
        .replace("{{GH_LEVELS}}", GH + "99-appendix/levels/README.md")
        .replace("{{L00}}", link("00-introduction"))
        .replace("{{L01}}", link("01-diagnosis"))
        .replace("{{L01a}}", f'href="#{anchor("01-diagnosis/01-earning-power")}"')
        .replace("{{L01b}}", f'href="#{anchor("01-diagnosis/02-reproducibility")}"')
        .replace("{{L01c}}", f'href="#{anchor("01-diagnosis/03-information-foundation")}"')
        .replace("{{L01d}}", f'href="#{anchor("01-diagnosis/04-prioritization")}"')
        .replace("{{L02}}", link("02-strategy"))
        .replace("{{L03}}", link("03-offering"))
        .replace("{{L04}}", link("04-preparation"))
        .replace("{{L05}}", link("05-account-plan"))
        .replace("{{L06}}", link("06-execution"))
        .replace("{{L07}}", link("07-management"))
        .replace("{{L08}}", link("08-learning"))
    )


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(build())
