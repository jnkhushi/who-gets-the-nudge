"""The app's visual vocabulary. Every estimate, table and evidence marker is drawn by one of these."""
from html import escape

import streamlit as st

from ui.format import span


def section_gap():
    st.html('<div class="gap"></div>')


def page_title(title, lede):
    st.html(f'<h1 class="t1">{title}</h1><p class="lede">{lede}</p>')


def heading(title, note="", tag=""):
    side = f'<span class="tag">{tag}</span>' if tag else ""
    note = f'<p class="txt mut sm">{note}</p>' if note else ""
    st.html(f'<div class="head"><div><h2 class="t2">{title}</h2>{note}</div>{side}</div>')


def evidence(level, text):
    """level: yes (settled), half (open) or no (not shown). The words carry the meaning; the shape repeats it."""
    label = f"<span>{text}</span>" if text else ""
    return f'<span class="ev"><span class="dot {level}"></span>{label}</span>'


def key(token):
    return f'<span class="k" style="background:var(--{token})"></span>'


def tip(term, text):
    return f'<span class="tip" tabindex="0" data-tip="{escape(text)}">{term}</span>'


def note(html):
    st.html(f'<p class="note">{html}</p>')


def findings(items, width="112px", title=""):
    """items: (evidence html or "", heading, body)."""
    head = f'<h2 class="t2">{title}</h2>' if title else ""
    plain = "" if items[0][0] else " plain"
    rows = "".join(f'<li>{e}<div>{f"<b>{h}</b>" if h else ""}<p class="txt{" mut" if h else ""}">{b}</p></div></li>' for e, h, b in items)
    st.html(f'{head}<ul class="list{plain}" style="--w:{width}">{rows}</ul>')


def facts(pairs):
    st.html('<dl class="spec">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in pairs) + "</dl>")


def table(columns, rows, css=""):
    """columns: (title, css class). rows: lists of cell html."""
    head = "".join(f'<th class="{k}">{t}</th>' for t, k in columns)
    body = "".join("<tr>" + "".join(f'<td class="{k}">{v}</td>' for v, (_, k) in zip(row, columns)) + "</tr>" for row in rows)
    st.html(f'<div class="scroll"><table class="tb {css}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')


def bars(rows, top):
    """rows: (label, value, text, colour token)."""
    st.html("".join(f'<div class="hb"><span>{a}</span><div><u style="width:{100 * v / top:.2f}%;background:var(--{k})"></u></div>'
                    f"<span>{t}</span></div>" for a, v, t, k in rows))


def interval_plot(rows, domain, ticks, fmt, axis, label_width=190, reference=None):
    """Estimates with 95% intervals on one shared scale.

    rows: dicts with label, value, lo, hi, color, and optionally sub, detail, key, divider.
    A row with lo=None is drawn hollow, because no interval was published for it.
    """
    lo, hi = domain

    def at(v):
        return 100 * (min(max(v, lo), hi) - lo) / (hi - lo)

    grid = "".join(f'<i class="{"z" if t == 0 else ""}" style="left:{at(t):.3f}%"></i>' for t in ticks)
    ref = ""
    if reference:
        grid += f'<i class="be" style="left:{at(reference[0]):.3f}%"></i>'
        ref = f'<span style="left:{at(reference[0]):.3f}%">{reference[1]}</span>'
    out = [f'<div class="iv" style="--lab:{label_width}px"><span class="h"></span><div class="plot belab">{ref}</div>'
           '<span class="h r">Estimate</span><span class="h r">95% interval</span>']
    for r in rows:
        known = r["lo"] is not None
        text = span(r["lo"], r["hi"], fmt) if known else "Not published"
        color = f'var(--{r["color"]})'
        band = (f'<div class="b" style="left:{at(r["lo"]):.3f}%;width:{at(r["hi"]) - at(r["lo"]):.3f}%;background:{color}"></div>' if known else "")
        hint = "\n".join(x for x in (f'{r["label"]}: {fmt(r["value"])}', f"95% interval: {text}", r.get("detail")) if x)
        sub = f'<br><span class="mut sm">{r["sub"]}</span>' if r.get("sub") else ""
        out.append(
            ("<hr>" if r.get("divider") else "") + f'<span>{key(r["color"]) if r.get("key") else ""}{r["label"]}{sub}</span>'
            f'<div class="plot trk" tabindex="0" data-tip="{escape(hint)}">{grid}{band}<div class="d{"" if known else " o"}" '
            f'style="left:{at(r["value"]):.3f}%;background:{color}{"" if known else f";border-color:{color}"}"></div></div>'
            f'<span class="r big">{fmt(r["value"])}</span><span class="r ci mut">{text}</span>')
    scale = "".join(f'<span style="left:{at(t):.3f}%">{fmt(t)}</span>' for t in ticks)
    out.append(f'<span class="e"></span><div class="plot ax">{scale}<em>{axis}</em></div><span class="e"></span><span class="e"></span></div>')
    st.html("".join(out))


def nice_scale(values, most=7):
    """Round axis limits and ticks that cover the values and zero."""
    lo, hi = min([*values, 0]), max([*values, 0])
    step = next((s for s in (10, 20, 25, 50, 100, 200, 250, 500, 1000) if (hi - lo) / s <= most), 2000)
    first, last = int(lo // step), int(-(-hi // step)) or 1
    return (first * step, last * step), [i * step for i in range(first, last + 1)]
