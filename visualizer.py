"""Sweep planner: a local web page over basic_model.py.

Start it with:   .venv/bin/streamlit run visualizer.py
It opens in your browser. Stop it with Ctrl+C in the terminal.

This file only displays things. Every number comes from basic_model.py, which has
the math and the tests. If the page needs a new calculation, it goes there.
"""
import html
import io
import zipfile

import matplotlib

matplotlib.use("Agg")  # report charts are drawn to images, never windows
import matplotlib.pyplot as plt
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import basic_model as bm
import examples as ex

st.set_page_config(page_title="Sweep planner", page_icon=":material/local_fire_department:", layout="wide")

# ----------------------------------------------------------------------------
# Look and feel
# ----------------------------------------------------------------------------
FF_COLORS = ["#257de0", "#f47230", "#2a9d8f", "#8e5cd9", "#c99700", "#5c6b7a"]
STATUS_COLORS = {"unchecked": "#f1f3f5", "searching": "#ffe08a", "cleared": "#c8ecd2", "cut_off": "#c9ced4"}
STATUS_LABELS = {"unchecked": "Not checked yet", "searching": "Being searched", "cleared": "Cleared and marked",
                 "cut_off": "Cut off (can't be reached)"}
HAZARD = "#d64545"
INK, MUTED, LINE = "#1f2933", "#6b7785", "#d5dbe1"
EXHAUSTIVE_HARD_LIMIT = 3_000_000

st.markdown(f"""
<style>
.block-container {{padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1600px;}}
h1, h2, h3 {{letter-spacing: -0.01em;}}
.chips {{margin: 0.1rem 0 0.6rem 0;}}
.chip {{display: inline-block; padding: 3px 11px; margin: 0 6px 6px 0; border-radius: 999px;
        background: #eef2f7; color: #33404d; font-size: 0.82rem;}}
.chip b {{font-weight: 600;}}
.chip.hazard {{background: #fde8e8; color: #9b1c1c;}}
.ff-card {{border: 1px solid {LINE}; border-radius: 10px; padding: 10px 14px 6px 14px; margin-bottom: 10px;
           background: white;}}
.ff-head {{font-weight: 600; font-size: 0.95rem; margin-bottom: 4px; color: {INK};}}
.ff-dot {{display: inline-block; width: 11px; height: 11px; border-radius: 50%; margin-right: 7px;
          vertical-align: -1px;}}
.ff-step {{display: flex; gap: 8px; font-size: 0.84rem; padding: 3px 0; border-top: 1px solid #f0f2f4;
           color: {INK};}}
.ff-num {{flex: 0 0 22px; height: 20px; border-radius: 50%; color: white; font-size: 0.72rem;
          font-weight: 600; text-align: center; line-height: 20px;}}
.ff-room {{flex: 1;}}
.ff-room small {{color: {MUTED};}}
.ff-time {{color: {MUTED}; font-variant-numeric: tabular-nums; white-space: nowrap;}}
.ff-out {{font-size: 0.84rem; color: {MUTED}; padding: 4px 0 4px 30px; border-top: 1px solid #f0f2f4;}}
.legend {{font-size: 0.82rem; color: {MUTED}; margin: 0 0 4px 0;}}
.legend span.sw {{display: inline-block; width: 13px; height: 13px; border-radius: 3px; margin: 0 5px 0 12px;
                   vertical-align: -2px; border: 1px solid #c3cad1;}}
</style>
""", unsafe_allow_html=True)


def mmss(seconds):
    if seconds is None or seconds != seconds or seconds == float("inf"):   # missing, or no workable plan
        return "—"
    seconds = max(0, round(seconds))
    return f"{seconds // 60}:{seconds % 60:02d}"


def fig_bytes(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    return buf.getvalue()


PLOT_CONFIG = {"displayModeBar": False}


def base_layout(fig, height, title=None):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=40 if title else 10, b=10), plot_bgcolor="white",
                      paper_bgcolor="white", font=dict(color=INK, size=12),
                      title=dict(text=title, x=0, xanchor="left", font=dict(size=14)) if title else None,
                      hoverlabel=dict(bgcolor="white"))
    fig.update_xaxes(gridcolor="#eef0f2", zerolinecolor=LINE, linecolor=LINE)
    fig.update_yaxes(gridcolor="#eef0f2", zerolinecolor=LINE, linecolor=LINE)
    return fig


# ----------------------------------------------------------------------------
# Cached calls into the model (going back to earlier settings is instant)
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def run_plan(building, P, visibility, together, firefighters, opts):
    return bm.plan_sweep(building, P, visibility, together=together, firefighters=firefighters, **dict(opts))


BIG_BUILDING_ROOMS = 20   # above this, slow analyses wait for a switch


def gate(name, what):
    """For a big building, show why an analysis is slow and a switch to run it.
    Returns True when the analysis should run."""
    if not big:
        return True
    st.info(f"This building has {len(room_ids)} rooms, so {what} means planning the whole sweep many times, which "
            "can take from minutes to hours. Turn it on when you need it.", icon=":material/hourglass_top:")
    return st.toggle(f"Run the {name}", key=f"run-{name}-{source_key}")


@st.cache_data(show_spinner=False)
def run_units(building, P, visibility, max_units, opts):
    return bm.compare_units(building, P, max_units=max_units, visibility_m=visibility, **dict(opts))


@st.cache_data(show_spinner=False)
def run_smoke(building, P, firefighters, opts):
    return (bm.compare_strategies(building, P, firefighters=firefighters, **dict(opts)),
            bm.smoke_curve(building, P, firefighters=firefighters, **dict(opts)))


@st.cache_data(show_spinner=False)
def run_compare(building, P, visibility, together, firefighters, opts):
    return bm.compare_blockage(building, P, visibility_m=visibility, together=together, firefighters=firefighters,
                               **dict(opts))


@st.cache_data(show_spinner=False)
def run_scan(building, P, visibility, together, firefighters, opts):
    return bm.blockage_scan(building, P, visibility_m=visibility, together=together, firefighters=firefighters,
                            **dict(opts))


@st.cache_data(show_spinner=False)
def run_what_if(building, P, params, visibility, together, firefighters, opts):
    return bm.what_if(building, P, params, visibility_m=visibility, together=together, firefighters=firefighters,
                      **dict(opts))


# ----------------------------------------------------------------------------
# The floor plan (Plotly, so it animates in the browser)
# ----------------------------------------------------------------------------
def floor_grid(building, box=(640, 640), gap=5.0):
    """Arrange the floors side by side or stacked, whichever draws them bigger in a
    box of about box = (width, height) pixels. Returns {floor: (dx, dy)}, the
    drawing's bounds, the top-left corner of one floor, and the scale in px per meter."""
    nodes, rooms = building["nodes"], building["rooms"]
    xs, ys = list(nodes.x_m.astype(float)), list(nodes.y_m.astype(float))
    if all(c in rooms for c in bm.RECT):
        r = rooms.dropna(subset=["width_m"])
        xs += list(r.x_m.astype(float)) + list((r.x_m + r.width_m).astype(float))
        ys += list(r.y_m.astype(float)) + list((r.y_m + r.depth_m).astype(float))
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    w, h = x1 - x0, y1 - y0
    floors = sorted(set(nodes.floor) | set(rooms.floor))
    best = None
    for cols in sorted({1, min(2, len(floors)), min(3, len(floors))}):
        rows = (len(floors) + cols - 1) // cols
        total_w, total_h = cols * w + (cols - 1) * gap + 4, rows * h + (rows - 1) * (gap + 2.4) + 5
        scale = min(box[0] / total_w, box[1] / total_h)
        if best is None or scale > best[0] + 1e-9:
            best = (scale, cols, rows)
    scale, cols, rows = best
    row_h = h + gap + 2.4
    shift = {f: ((i % cols) * (w + gap), -(i // cols) * row_h) for i, f in enumerate(floors)}
    bounds = (x0, x1 + (cols - 1) * (w + gap), y0 - (rows - 1) * row_h, y1)
    return shift, bounds, (x0, y1), scale


def floor_plan(building, result=None, hazard=None, show_ids=False, speed_ms=60, width_px=620):
    nodes, edges, rooms = building["nodes"], building["edges"], building["rooms"]
    shift, (bx0, bx1, by0, by1), (fx0, fy1), scale = floor_grid(building, (width_px, 640))
    compact = scale < 17  # small drawing: shorter room labels

    def at(x, y, f):
        return x + shift[f][0], y + shift[f][1]

    xy = {n.node_id: (*at(float(n.x_m), float(n.y_m), n.floor), n.floor) for n in nodes.itertuples()}
    has_rect = all(c in rooms for c in bm.RECT)
    S = result["scenario"] if result else None
    who = {}
    if result:
        for i, (name, route) in enumerate(zip(result["names"], result["routes"])):
            for k, r in enumerate(route):
                who[r] = (i, name, k + 1)
    traces = []

    # Rooms (one trace each, recolored by the animation)
    room_index, centers = {}, {}
    status0 = bm.room_status_at(result, 0) if result else {r: "unchecked" for r in rooms.room_id}
    for r in rooms.itertuples():
        hover = f"<b>{r.room_id} · {html.escape(str(r.name))}</b><br>{r.use}, {r.headcount:g} people · {r.area_m2:g} m²"
        if S is not None:
            row = S.room_table.set_index("room").loc[r.room_id]
            hover += (f"<br>likely inside: {row.expected_inside:.2f} · unsurvivable in {row.minutes_unsurvivable:g} min"
                      f"<br>urgency {row.urgency:.3f} people/min · room time {row.room_time_s:.0f} s")
            if r.room_id in who:
                hover += f"<br>checked by {who[r.room_id][1]} (stop {who[r.room_id][2]})"
        outline, lw = (HAZARD, 3.5) if r.room_id == hazard else ("#5b6670", 1.4)
        room_index[r.room_id] = len(traces)
        if has_rect and not bm._blank(r.width_m):
            x0, y0 = at(float(r.x_m), float(r.y_m), r.floor)
            x1, y1 = x0 + float(r.width_m), y0 + float(r.depth_m)
            centers[r.room_id] = ((x0 + x1) / 2, (y0 + y1) / 2)
            traces.append(go.Scatter(x=[x0, x1, x1, x0, x0], y=[y0, y0, y1, y1, y0], fill="toself", mode="lines",
                                     line=dict(color=outline, width=lw), fillcolor=STATUS_COLORS[status0[r.room_id]],
                                     hoveron="fills", hoverinfo="text", text=hover, showlegend=False))
        else:
            x, y, _ = xy.get(r.door_node, (0, 0, 1))
            centers[r.room_id] = (x, y + 1.5)
            traces.append(go.Scatter(x=[x], y=[y + 1.5], mode="markers", hoverinfo="text", hovertext=hover,
                                     showlegend=False, marker=dict(symbol="square", size=26,
                                     color=STATUS_COLORS[status0[r.room_id]], line=dict(color=outline, width=1))))

    # Room labels
    traces.append(go.Scatter(
        x=[centers[r][0] for r in rooms.room_id], y=[centers[r][1] for r in rooms.room_id], mode="text",
        text=[(f"<b>{r.room_id}</b><br><span style='font-size:9px;color:{MUTED}'>{r.headcount:g} ppl</span>"
               if compact else
               f"<b>{r.room_id}</b><br><span style='font-size:10px'>{html.escape(str(r.name))}</span>"
               f"<br><span style='font-size:10px;color:{MUTED}'>{r.headcount:g} ppl</span>")
              + (f"<br><span style='font-size:10px;color:{HAZARD}'><b>HAZARD</b></span>" if r.room_id == hazard else "")
              for r in rooms.itertuples()],
        textfont=dict(color=INK, size=11), hoverinfo="skip", showlegend=False))

    # Hallways and stairs
    hx, hy, sx, sy = [], [], [], []
    for e in edges.itertuples():
        if e.from_node in xy and e.to_node in xy:
            (xa, ya, _), (xb, yb, _) = xy[e.from_node], xy[e.to_node]
            (sx if e.kind == "stair" else hx).extend([xa, xb, None])
            (sy if e.kind == "stair" else hy).extend([ya, yb, None])
    traces.append(go.Scatter(x=hx, y=hy, mode="lines", line=dict(color="#dde2e7", width=9), hoverinfo="skip",
                             showlegend=False))
    if sx:
        traces.append(go.Scatter(x=sx, y=sy, mode="lines", line=dict(color="#9aa5b1", width=1.5, dash="dot"),
                                 hoverinfo="skip", showlegend=False))

    # Paths around the outside (when allowed): dotted, along the building's outline
    if S is not None:
        ox, oy = [], []
        for a, c, ed in S.G.edges(data=True):
            if ed["kind"] == "outside":
                fl = S.G.nodes[a]["floor"]
                for x, y in ed.get("via", [S.G.nodes[a]["xy"], S.G.nodes[c]["xy"]]):
                    px, py = at(x, y, fl)
                    ox.append(px)
                    oy.append(py)
                ox.append(None)
                oy.append(None)
        if ox:
            traces.append(go.Scatter(x=ox, y=oy, mode="lines", line=dict(color="#2a9d8f", width=1.5, dash="dot"),
                                     hoverinfo="skip", showlegend=False))

    # Blocked pieces: red, with a cross in the middle
    shut = result["blocked"] if result else bm.blocked_pieces(building)
    if shut:
        bx, by, mx, my, tips = [], [], [], [], []
        for a, c in shut:
            if a in xy and c in xy:
                (xa, ya, _), (xc, yc, _) = xy[a], xy[c]
                bx += [xa, xc, None]
                by += [ya, yc, None]
                mx.append((xa + xc) / 2)
                my.append((ya + yc) / 2)
                tips.append(f"Blocked: {bm.piece_label(a, c)}")
        traces.append(go.Scatter(x=bx, y=by, mode="lines", line=dict(color=HAZARD, width=7), hoverinfo="skip",
                                 showlegend=False))
        traces.append(go.Scatter(x=mx, y=my, mode="markers", marker=dict(symbol="x", size=15, color=HAZARD,
                                 line=dict(color="white", width=1.5)), hoverinfo="text", hovertext=tips,
                                 showlegend=False))

    # Routes (faint)
    moves = bm.movements(result) if result else {}
    if result:
        n_ff = len(result["names"])
        for i, name in enumerate(result["names"]):
            off = 0.22 * (i - (n_ff - 1) / 2)
            rx, ry = [], []
            for kind, _, _, info in moves[name]:
                if kind == "walk":
                    for k, (_, x, y, fl) in enumerate(info):
                        if k and info[k - 1][3] != fl:
                            rx.append(None)
                            ry.append(None)
                        px, py = at(x, y, fl)
                        rx.append(px + off)
                        ry.append(py + off)
                    rx.append(None)
                    ry.append(None)
            traces.append(go.Scatter(x=rx, y=ry, mode="lines", line=dict(color=FF_COLORS[i % 6], width=3),
                                     opacity=0.45, hoverinfo="skip", showlegend=False))

    # Points
    exits = nodes[nodes.kind == "exit"]
    traces.append(go.Scatter(x=[xy[n][0] for n in exits.node_id], y=[xy[n][1] for n in exits.node_id],
                             mode="markers+text", text=[f"<b>EXIT</b> {n}" for n in exits.node_id],
                             textposition="bottom center", textfont=dict(size=10, color=INK),
                             marker=dict(symbol="square", size=13, color=INK), hoverinfo="skip", showlegend=False))
    stairs = nodes[nodes.kind == "stair"]
    if not stairs.empty:
        traces.append(go.Scatter(x=[xy[n][0] for n in stairs.node_id], y=[xy[n][1] for n in stairs.node_id],
                                 mode="markers+text", text=[f"stairs {n}" for n in stairs.node_id],
                                 textposition="top center", textfont=dict(size=9, color=MUTED),
                                 marker=dict(symbol="triangle-up", size=12, color="#5b6670"), hoverinfo="skip",
                                 showlegend=False))
    small = nodes[nodes.kind.isin(["door", "junction"])]
    traces.append(go.Scatter(x=[xy[n][0] for n in small.node_id], y=[xy[n][1] for n in small.node_id],
                             mode="markers+text" if show_ids else "markers",
                             text=list(small.node_id) if show_ids else None, textposition="middle right",
                             textfont=dict(size=9, color=MUTED),
                             marker=dict(size=[6 if k == "door" else 4 for k in small.kind], color="#5b6670"),
                             hoverinfo="text", hovertext=[f"{n} ({k})" for n, k in zip(small.node_id, small.kind)],
                             showlegend=False))

    # Stop numbers: a colored badge inside each room, next to its door
    if result:
        bxs, bys, btx, bcol = [], [], [], []
        for r in rooms.itertuples():
            if r.room_id not in who:
                continue
            i, name, k = who[r.room_id]
            dx, dy, _ = xy[r.door_node]
            cx, cy = centers[r.room_id]
            vx, vy = cx - dx, cy - dy
            norm = max((vx ** 2 + vy ** 2) ** 0.5, 1e-9)
            reach = min(1.1, 0.4 * norm)  # stay clear of the label in small rooms
            bxs.append(dx + reach * vx / norm)
            bys.append(dy + reach * vy / norm)
            btx.append(str(k))
            bcol.append(FF_COLORS[i % 6])
        traces.append(go.Scatter(x=bxs, y=bys, mode="markers+text", text=btx, textfont=dict(color="white", size=10),
                                 marker=dict(size=19, color=bcol, line=dict(color="white", width=1.5)),
                                 hoverinfo="skip", showlegend=False))

    # Firefighters and animation frames
    frames, ff_index = [], {}
    clock0 = None
    if result:
        n_ff = len(result["names"])
        ff_off = {name: 0.22 * (i - (n_ff - 1) / 2) for i, name in enumerate(result["names"])}

        def place(name, where):
            x, y, fl, doing = where[name]
            px, py = at(x, y, fl)
            if doing.startswith("searching"):
                px += 2.0  # beside the room label, not on it
            return px + ff_off[name], py + ff_off[name]

        T = result["T"]

        def clock(t, where):
            doing = " · ".join(f"<span style='color:{FF_COLORS[i % 6]}'><b>{n}</b></span> {where[n][3]}"
                               for i, n in enumerate(result["names"]))
            return f"<b>{mmss(t)}</b> <span style='color:{MUTED}'>of {mmss(T)}</span>    {doing}"

        where0 = bm.position_at(result, moves, 0)
        clock0 = clock(0, where0)
        for i, name in enumerate(result["names"]):
            x, y = place(name, where0)
            ff_index[name] = len(traces)
            traces.append(go.Scatter(x=[x], y=[y], mode="markers+text", text=[name],
                                     textposition=["top left", "top right", "bottom left", "bottom right"][i % 4],
                                     textfont=dict(color=FF_COLORS[i % 6], size=12),
                                     marker=dict(size=20, color=FF_COLORS[i % 6], line=dict(color="white", width=2.5)),
                                     hoverinfo="text", hovertext=[f"{name}: {where0[name][3]}"], showlegend=False))

        step = max(1, round(T / 250))
        times = [i * step for i in range(int(T // step) + 1)]
        if times[-1] < T:
            times.append(T)
        for t in times:
            where = bm.position_at(result, moves, t)
            status = bm.room_status_at(result, t)
            data, idx = [], []
            for r in rooms.room_id:
                if traces[room_index[r]].fill == "toself":
                    data.append(go.Scatter(fillcolor=STATUS_COLORS[status[r]]))
                else:
                    data.append(go.Scatter(marker=dict(color=STATUS_COLORS[status[r]])))
                idx.append(room_index[r])
            for name in result["names"]:
                x, y = place(name, where)
                data.append(go.Scatter(x=[x], y=[y], hovertext=[f"{name}: {where[name][3]}"]))
                idx.append(ff_index[name])
            frames.append(go.Frame(data=data, traces=idx, name=f"{t:.0f}",
                                   layout=go.Layout(title_text=clock(t, where))))

    fig = go.Figure(data=traces, frames=frames)
    if len(shift) > 1:
        for f, (dx, dy) in shift.items():
            fig.add_annotation(x=fx0 + dx, y=fy1 + dy + 1.6, text=f"<b>Floor {f}</b>", showarrow=False,
                               xanchor="left", font=dict(size=13, color=INK))
    fig.add_shape(type="line", x0=bx0, x1=bx0 + 5, y0=by0 - 1.3, y1=by0 - 1.3, line=dict(color=MUTED, width=2))
    fig.add_annotation(x=bx0 + 2.5, y=by0 - 1.3, text="5 m", showarrow=False, yshift=-9,
                       font=dict(size=10, color=MUTED))
    top_pad = 2.4 if len(shift) > 1 else 1.0
    y_lo, y_hi = by0 - 2.6, by1 + top_pad

    span_x, span_y = bx1 - bx0 + 4, y_hi - y_lo
    height = int(min(700, max(240, width_px * span_y / span_x))) + (115 if frames else 20)
    fig.update_layout(
        height=height, plot_bgcolor="white", paper_bgcolor="white", showlegend=False,
        margin=dict(l=5, r=5, t=40 if result else 10, b=75 if frames else 5), hoverlabel=dict(bgcolor="white"),
        title=dict(text=clock0, x=0.01, xanchor="left", font=dict(size=14, color=INK)) if clock0 else None,
        # equal scale on both axes; spare room goes to the sides, not above and below
        xaxis=dict(visible=False, range=[bx0 - 2, bx1 + 2], constrain="domain"),
        yaxis=dict(visible=False, range=[y_lo, y_hi], scaleanchor="x", scaleratio=1, constrain="domain"),
    )
    if frames:
        label_every = max(1, len(frames) // 8)
        fig.update_layout(
            updatemenus=[dict(type="buttons", direction="left", x=0, y=-0.02, xanchor="left", yanchor="top",
                              showactive=False, pad=dict(t=8, r=10), bgcolor="white", bordercolor=LINE,
                              font=dict(size=12), buttons=[
                dict(label="▶  Play", method="animate",
                     args=[None, {"frame": {"duration": speed_ms, "redraw": True}, "fromcurrent": True,
                                  "transition": {"duration": 0}}]),
                dict(label="❚❚  Pause", method="animate",
                     args=[[None], {"frame": {"duration": 0, "redraw": False}, "mode": "immediate"}]),
            ])],
            sliders=[dict(x=0.2, len=0.8, y=-0.02, yanchor="top", pad=dict(t=8, b=0), ticklen=0,
                          minorticklen=0, bgcolor="#e9edf1", activebgcolor=FF_COLORS[0], bordercolor=LINE,
                          font=dict(size=10, color=MUTED), currentvalue=dict(visible=False),
                          steps=[dict(method="animate", label=mmss(float(f.name)) if j % label_every == 0 else "",
                                      args=[[f.name], {"mode": "immediate", "frame": {"duration": 0, "redraw": True},
                                                       "transition": {"duration": 0}}])
                                 for j, f in enumerate(frames)])],
        )
    return fig


def status_legend():
    items = "".join(f"<span class='sw' style='background:{c}'></span>{STATUS_LABELS[s]}"
                    for s, c in STATUS_COLORS.items())
    return (f"<div class='legend'>Rooms:{items}<span class='sw' style='background:white;border:2px solid {HAZARD}'>"
            f"</span>Hazard · <span style='color:{HAZARD}'><b>✕</b></span> blocked hallway · "
            f"numbered badges = stop order</div>")


def plan_cards(result, hazard):
    info_of = result["scenario"].room_table.set_index("room")
    table = result["table"]
    out = []
    for i, (name, start) in enumerate(zip(result["names"], result["starts"])):
        color = FF_COLORS[i % 6]
        steps = []
        for row in table[table.firefighter == name].itertuples():
            if row.order == "out":
                steps.append(f"<div class='ff-out'>Out through <b>{row.room}</b> at {mmss(row.done_s)}</div>")
                continue
            info = info_of.loc[row.room]
            flag = f" <span style='color:{HAZARD}'><b>hazard</b></span>" if row.room == hazard else ""
            carry_note = (f" · <span style='color:{FF_COLORS[i % 6]}'>+{mmss(row.carry_s)} carry-out</span>"
                          if row.carry_s >= 0.5 else "")
            steps.append(
                f"<div class='ff-step'><div class='ff-num' style='background:{color}'>{row.order}</div>"
                f"<div class='ff-room'><b>{row.room}</b> {html.escape(str(info['name']))}{flag}<br>"
                f"<small>{info.use}, {info.headcount:g} ppl · floor {info.floor}{carry_note}</small></div>"
                f"<div class='ff-time'>{mmss(row.arrive_s)}–{mmss(row.done_s)}</div></div>")
        out.append(f"<div class='ff-card'><div class='ff-head'><span class='ff-dot' style='background:{color}'></span>"
                   f"{name} · enters at {start}</div>{''.join(steps)}</div>")
    return "".join(out)


def timeline_chart(result):
    table, names = result["table"], result["names"]
    room_names = result["scenario"].room_table.set_index("room").name
    fig = go.Figure()
    for i, name in enumerate(names):
        t = 0.0
        for row in table[table.firefighter == name].itertuples():
            if row.arrive_s > t:
                fig.add_trace(go.Bar(y=[name], x=[row.arrive_s - t], base=[t], orientation="h", width=0.18,
                                     marker=dict(color="#cfd6dd"), showlegend=False,
                                     hovertemplate=f"{name} walking<br>{mmss(t)} → {mmss(row.arrive_s)}<extra></extra>"))
            if row.order != "out":
                fig.add_trace(go.Bar(y=[name], x=[row.done_s - row.arrive_s], base=[row.arrive_s], orientation="h",
                                     width=0.6, marker=dict(color=FF_COLORS[i % 6], line=dict(color="white", width=2)),
                                     text=[row.room], textposition="inside", insidetextanchor="middle",
                                     textfont=dict(color="white", size=11), showlegend=False,
                                     hovertemplate=f"<b>{row.room}</b> {html.escape(str(room_names[row.room]))}<br>"
                                     f"{mmss(row.arrive_s)} → {mmss(row.done_s)}<extra></extra>"))
                if row.carry_s > 0.05:
                    fig.add_trace(go.Bar(y=[name], x=[row.carry_s], base=[row.done_s], orientation="h", width=0.6,
                                         marker=dict(color=FF_COLORS[i % 6], opacity=0.35,
                                                     line=dict(color="white", width=2)),
                                         showlegend=False,
                                         hovertemplate=f"Carrying people out of <b>{row.room}</b> (expected time)<br>"
                                         f"{mmss(row.done_s)} → {mmss(row.leave_s)}<extra></extra>"))
            t = row.leave_s
        fig.add_annotation(x=t, y=name, text=f" out {mmss(t)}", showarrow=False, xanchor="left",
                           font=dict(size=11, color=MUTED))
    base_layout(fig, 70 + 48 * len(names))
    fig.update_layout(barmode="overlay", bargap=0.3,
                      xaxis=dict(title="seconds since the sweep started (grey = walking, pale = carrying people out)", range=[0, result["T"] * 1.12]),
                      yaxis=dict(autorange="reversed", categoryorder="array", categoryarray=names))
    return fig


def line_chart(x, series, title, xlabel, ylabel, height=300, mark_x=None, highlight=None):
    fig = go.Figure()
    for k, (label, y) in enumerate(series):
        y = [None if v == float("inf") else v for v in y]   # no workable plan: a gap in the line
        fig.add_trace(go.Scatter(x=list(x), y=y, mode="lines+markers" if len(x) < 12 else "lines", name=label,
                                 line=dict(color=FF_COLORS[k], width=2.5), marker=dict(size=8)))
    if highlight is not None:
        fig.add_trace(go.Scatter(x=[highlight[0]], y=[highlight[1]], mode="markers", name="recommended",
                                 marker=dict(size=18, color="rgba(0,0,0,0)", line=dict(color=INK, width=2)),
                                 hoverinfo="skip"))
    if mark_x is not None:
        fig.add_vline(x=mark_x, line=dict(color=MUTED, dash="dot", width=1))
    base_layout(fig, height, title)
    fig.update_layout(showlegend=len(series) > 1, legend=dict(orientation="h", y=-0.28, x=0),
                      xaxis_title=xlabel, yaxis_title=ylabel, yaxis_rangemode="tozero")
    if all(float(v).is_integer() for v in x) and len(x) < 12:
        fig.update_xaxes(dtick=1)  # whole numbers only, e.g. numbers of firefighters
    return fig


def tornado(table, metric, title):
    wide = table.pivot(index="symbol", columns="setting", values=metric).fillna(0.0)
    wide = wide.loc[wide.abs().max(axis=1).sort_values(ascending=True).index][-12:]
    meaning = table.drop_duplicates("symbol").set_index("symbol").meaning
    def nice(s):
        m = meaning[s].split(":")[0] if ":" in meaning[s] and len(meaning[s]) > 38 else meaning[s]
        return f"{m[:44]} <span style='color:{MUTED}'>({s})</span>"

    labels = [nice(s) for s in wide.index]
    fig = go.Figure()
    for col, color, label in (("low", FF_COLORS[0], "parameter at its low value"),
                              ("high", FF_COLORS[1], "parameter at its high value")):
        if col in wide:
            fig.add_trace(go.Bar(y=labels, x=wide[col], orientation="h", name=label, marker_color=color,
                                 customdata=[meaning[s] for s in wide.index],
                                 hovertemplate="<b>%{y}</b>: %{customdata}<br>%{x:+.1f}%<extra></extra>"))
    base_layout(fig, 110 + 32 * len(wide), title)
    fig.update_layout(barmode="group", legend=dict(orientation="h", y=-0.12, x=0), xaxis_title="change (%)")
    fig.add_vline(x=0, line=dict(color=MUTED, width=1))
    return fig


# ----------------------------------------------------------------------------
# Sidebar: the scenario
# ----------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### :material/local_fire_department: Sweep planner")
    st.caption("Plans how firefighters sweep a building. Math: `basic_model.py`, `docs/basic_model.md`.")

    st.markdown("**Building**")
    scenario_of = {sc["label"]: (key, sc) for key, sc in ex.SCENARIOS.items()}
    source = st.selectbox("Building", ["Figure 1 (problem statement)", *scenario_of, "Test building: 2 floors",
                                       "Upload a workbook…"], label_visibility="collapsed")
    scenario = scenario_of[source][1] if source in scenario_of else {}
    if source.startswith("Figure 1"):
        raw, source_key = bm.figure1(), "figure1"
    elif scenario:
        raw, source_key = scenario["build"](), scenario_of[source][0]
        st.caption(f"{scenario['about']} Made-up layout with typical sizes; not building 2 or 3. "
                   "The suggested hazard, team and smoke are filled in below.")
    elif source.startswith("Test building"):
        raw, source_key = bm.test_building(), "test_building"
        st.caption("Made up for checking the code; not building 2 or 3.")
    else:
        upload = st.file_uploader("Workbook with tabs nodes, edges, rooms", type=["xlsx"])
        template = io.BytesIO()
        bm.save_building(bm.figure1(), template, with_help=True)
        st.download_button("Get the template", template.getvalue(), "template_building.xlsx",
                           icon=":material/download:", width="stretch")
        if upload is None:
            st.info("Upload a building workbook, or pick a built-in building above.")
            st.stop()
        try:
            tabs = pd.read_excel(upload, sheet_name=None)
        except Exception as exc:
            st.error(f"Could not open the file as an Excel workbook: {exc}")
            st.stop()
        raw = {k: tabs[k] for k in ("nodes", "edges", "rooms") if k in tabs}
        source_key = f"upload-{upload.name}-{upload.size}"

    st.markdown("**Goal**")
    goal = st.segmented_control("Goal", ["harm", "time"], default="harm", label_visibility="collapsed",
                                format_func=lambda g: "Least harm" if g == "harm" else "Fastest",
                                key="goal") or "harm"
    st.caption("Urgent rooms first, then as fast as possible." if goal == "harm"
               else "Everyone out as soon as possible, then least harm.")

    st.markdown("**Team**")
    firefighters = st.number_input("Firefighters", 1, 6, scenario.get("firefighters", 2), key=f"ff-{source_key}")
    mode = st.segmented_control("How they work", ["split", "together"], default="split",
                                format_func=lambda m: "Split up" if m == "split" else "Stay together",
                                key="mode") or "split"
    together = mode == "together"

    st.markdown("**Situation**")
    hazard_box = st.container()
    visibility = st.slider("Visibility (m)", 0.25, 30.0, float(scenario.get("visibility", 30.0)), 0.25,
                           key=f"vis-{source_key}",
                           help="30 = clear air. Below 10 m walking slows; below about 1 m searching slows too.")
    st.caption(":material/air: Clear air" if visibility >= bm.P["vis_smoke"] else
               ":material/foggy: Smoke: walking is slower" if visibility >= bm.P["w_office"] / 2 else
               ":material/foggy: Dense smoke: walking and searching are slower")
    blocked_box = st.container()
    outside = st.toggle("Allow walking around the outside", value=False,
                        help="Lets a firefighter leave by one exit and walk around the outside of the building to "
                             "another exit (1 m from the walls, the shorter way round, clear-air speed). Matters "
                             "when a blocked hallway cuts the building in two.")
    carry = st.toggle("Carry out people who can't leave", value=True,
                      help="After searching a room, the firefighter carries out the people who can't leave on "
                           "their own (infants, some preschoolers, a few adults) and walks back. The model adds the "
                           "EXPECTED time: expected trips × (exit distance ÷ carrying speed + walk back). Carrying "
                           "speed and people per trip are on the Parameters tab (v_carry, q_...).")

    with st.expander("More settings"):
        starts_box = st.container()
        seconds = st.number_input("Seconds since the alarm when the sweep starts", 0, 1800,
                                  int(bm.SECONDS_SINCE_ALARM), 30,
                                  help="Placeholder. The later the sweep starts, the more people have already left.")
        method_label = st.selectbox("Planning method", ["Automatic", "Try every plan", "Fast method"],
                                    help=f"Automatic tries every plan when there are at most {bm.EXHAUSTIVE_LIMIT:,}.")
        method = {"Automatic": "auto", "Try every plan": "exhaustive", "Fast method": "fast"}[method_label]
        speed = st.select_slider("Animation speed", ["Slow", "Normal", "Fast"], "Normal")
        speed_ms = {"Slow": 150, "Normal": 60, "Fast": 20}[speed]

# ----------------------------------------------------------------------------
# Page header and tabs
# ----------------------------------------------------------------------------
header = st.container()
tab_plan, tab_block, tab_units, tab_smoke, tab_whatif, tab_building, tab_params, tab_export = st.tabs([
    ":material/map: Plan", ":material/block: Blocked hallway", ":material/groups: Team size",
    ":material/foggy: Smoke", ":material/tune: Sensitivity", ":material/apartment: Building",
    ":material/settings: Parameters", ":material/download: Export"])

# Parameters tab first, because every other tab uses its values
with tab_params:
    st.markdown("#### Parameters")
    st.caption("Every value is a **placeholder** until Person 1 freezes the parameter sheet. Edit a baseline to try "
               "another value; low and high are used by the Sensitivity tab.")
    if st.button("Reset to the placeholder values", icon=":material/restart_alt:"):
        st.session_state.pop("params", None)
    edited_params = st.data_editor(
        bm.PARAMS.assign(status="placeholder"), key="params", hide_index=True, width="stretch", height=600,
        disabled=["symbol", "unit", "meaning", "status"],
        column_order=["symbol", "meaning", "baseline", "low", "high", "unit", "status"],
        column_config={"symbol": st.column_config.TextColumn("Symbol", width="small"),
                       "meaning": st.column_config.TextColumn("Meaning", width="large"),
                       "baseline": st.column_config.NumberColumn("Baseline", format="%g"),
                       "low": st.column_config.NumberColumn("Low", format="%g"),
                       "high": st.column_config.NumberColumn("High", format="%g"),
                       "unit": st.column_config.TextColumn("Unit", width="small"),
                       "status": st.column_config.TextColumn("Status", width="small")})
P = dict(zip(edited_params.symbol, edited_params.baseline.astype(float)))

# Building tab next, because its editors decide the building
with tab_building:
    errors, warnings = bm.check_building(raw)
    status_box = st.container()
    if not errors:
        b0 = bm.prepare_building(raw)
        edges_view = b0["edges"].copy()
        edges_view["length_m"] = [l if g else None for l, g in zip(edges_view.length_m, edges_view.length_given)]
        edges_view = edges_view.drop(columns=["coord_length_m", "length_given"])
        rooms_view = b0["rooms"].drop(columns=["area_m2"]) if "width_m" in b0["rooms"] else b0["rooms"]
        drawing = st.container()
        st.markdown("##### Edit the building")
        st.caption("Changes apply immediately. A blank hallway length is worked out from the coordinates; stairs "
                   "need a length. Save your edits from the Export tab.")
        t_rooms, t_nodes, t_edges = st.tabs(["Rooms", "Points (exits, doors, junctions, stairs)",
                                             "Hallways and stairs"])
        with t_rooms:
            rooms_ed = st.data_editor(rooms_view, key=f"rooms-{source_key}", num_rows="dynamic", hide_index=True,
                                      width="stretch", column_config={
                                          "use": st.column_config.SelectboxColumn("use", options=list(bm.USE)),
                                          "headcount": st.column_config.NumberColumn("headcount", min_value=0)})
        with t_nodes:
            nodes_ed = st.data_editor(b0["nodes"], key=f"nodes-{source_key}", num_rows="dynamic", hide_index=True,
                                      width="stretch", column_config={
                                          "kind": st.column_config.SelectboxColumn("kind", options=sorted(bm.NODE_KINDS))})
        with t_edges:
            edges_ed = st.data_editor(edges_view, key=f"edges-{source_key}", num_rows="dynamic", hide_index=True,
                                      width="stretch", column_config={
                                          "kind": st.column_config.SelectboxColumn("kind", options=sorted(bm.EDGE_KINDS)),
                                          "blocked": st.column_config.CheckboxColumn(
                                              "blocked", help="Tick if this piece can't be used.")})
        raw = {"nodes": nodes_ed, "edges": edges_ed, "rooms": rooms_ed}
        errors, warnings = bm.check_building(raw)
        if not errors:
            building = bm.prepare_building(raw)
            with drawing:
                st.plotly_chart(floor_plan(building, show_ids=True, width_px=900), width="stretch", config=PLOT_CONFIG)
    with status_box:
        if errors:
            st.error(f"**{len(errors)} problem(s) to fix before planning:**\n\n" + "\n".join(f"- {e}" for e in errors))
        if warnings:
            st.warning("**Worth a look:**\n\n" + "\n".join(f"- {w}" for w in warnings))
        if not errors and not warnings:
            st.success("Building check passed: no problems found.", icon=":material/check_circle:")

if errors:
    with header:
        st.markdown("## Evacuation sweep planner")
        st.error("The building has problems. Open the **Building** tab to see and fix them.")
    st.stop()

# Choices that depend on the building
room_ids = list(building["rooms"].room_id)
hazard_choices = ["None"] + room_ids
hazard_label = hazard_box.selectbox("Hazard (fire or gas) in", hazard_choices, key=f"hazard-{source_key}",
                                    index=hazard_choices.index(scenario["hazard"]) if scenario.get("hazard")
                                    in hazard_choices else 0,
                                    help="That room becomes unsurvivable soonest (D_origin); rooms within near_m "
                                         "of it next (D_near); the rest last (D_far).")
hazard = None if hazard_label == "None" else hazard_label
exits = list(building["nodes"].node_id[building["nodes"].kind == "exit"])
edges_now = building["edges"]
doors_now = dict(zip(building["rooms"].door_node, building["rooms"].room_id))
piece_names = {}
for a, c, k, l in zip(edges_now.from_node, edges_now.to_node, edges_now.kind, edges_now.length_m):
    if k == "outside":
        continue
    note = f"door of {doors_now.get(a, doors_now.get(c))}" if a in doors_now or c in doors_now else f"{l:.1f} m {k}"
    piece_names[(a, c)] = f"{bm.piece_label(a, c)} ({note})"
blocked = blocked_box.multiselect(
    "Blocked hallway", list(piece_names), format_func=piece_names.get, key=f"blocked-{source_key}",
    placeholder="Nothing blocked",
    help="Hallway pieces found blocked just before the sweep. They are taken out of the network and the sweep is "
         "re-planned. The Blocked hallway tab compares with the original plan. (Pieces ticked 'blocked' in the "
         "Building tab count too.)")
starts = starts_box.multiselect("Where firefighters may enter", list(building["nodes"].node_id), default=exits,
                                key=f"starts-{source_key}", help="The planner picks the best of these. Default: exits.")
if not starts:
    st.error("Choose at least one place where firefighters may enter (sidebar, More settings).")
    st.stop()

# Big buildings: the fast method uses no random restarts (only the greedy starting plans), and the
# slow analysis tabs wait for a switch. Small buildings keep 8 restarts and run everything.
big = len(room_ids) > BIG_BUILDING_ROOMS
opts = (("goal", goal), ("method", method), ("starts", tuple(starts)), ("seconds_since_alarm", float(seconds)),
        ("hazard_room", hazard), ("carry", carry), ("restarts", 0 if big else 8),
        ("blocked", tuple(sorted(blocked))), ("outside", outside))
n_plans = bm.count_plans(len(room_ids), 1 if together else firefighters, len(starts))
if method == "exhaustive" and n_plans > EXHAUSTIVE_HARD_LIMIT:
    st.error(f"Trying every plan would mean {n_plans:,} plans, which takes too long. Choose Automatic or Fast method.")
    st.stop()
with st.spinner("Planning the sweep…"):
    result = run_plan(building, P, visibility, together, firefighters, opts)
blocked_all = [bm.piece_label(a, c) for a, c in result["blocked"]]

with header:
    smoke_word = "clear air" if visibility >= P["vis_smoke"] else f"smoke, {visibility:g} m visibility"
    chips = [f"<span class='chip'><b>{html.escape(source.split(' (')[0].replace('…', ''))}</b></span>",
             f"<span class='chip'>{'Least harm first' if goal == 'harm' else 'Fastest first'}</span>",
             f"<span class='chip'>{firefighters} firefighter{'s' if firefighters > 1 else ''}, "
             f"{'together' if together else 'split up'}</span>",
             f"<span class='chip'>{smoke_word}</span>",
             f"<span class='chip hazard'>hazard in {hazard}</span>" if hazard else "<span class='chip'>no hazard located</span>",
             f"<span class='chip'>{len(room_ids)} rooms, {building['nodes'].floor.nunique()} floor(s)</span>",
             "<span class='chip'>carry-out included</span>" if carry else "<span class='chip'>no carry-out</span>"]
    if blocked_all:
        chips.append(f"<span class='chip hazard'>blocked: {', '.join(blocked_all)}</span>")
    if outside:
        chips.append("<span class='chip'>may walk around outside</span>")
    st.markdown("## Evacuation sweep planner")
    st.markdown(f"<div class='chips'>{''.join(chips)}</div>", unsafe_allow_html=True)
    if not result["feasible"]:
        st.error(f"**No plan can reach every room.** With {', '.join(blocked_all)} blocked, the building is cut into "
                 f"parts, and {'one team' if together or firefighters == 1 else f'{firefighters} firefighters'} "
                 "can't cover them all from inside. Turn on **Allow walking around the outside** in the sidebar, "
                 "add firefighters, split up, or unblock a piece.", icon=":material/block:")
        st.stop()
    if result["cut_off"]:
        st.warning(f"**Cut off:** {', '.join(result['cut_off'])} can't be reached from any entrance with "
                   f"{', '.join(blocked_all)} blocked. It is left out of the plan, H and T (shown grey).",
                   icon=":material/block:")

# ----------------------------------------------------------------------------
# Plan tab
# ----------------------------------------------------------------------------
with tab_plan:
    S, b = result["scenario"], result["bounds"]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Harm H", f"{result['H']:.3f}", f"lower bound {b['H']:.3f}", delta_color="off", delta_arrow="off",
              border=True, help="Sum over rooms of urgency × minute the room's search ends. Lower is better. "
                                "No plan can go below the bound.")
    k2.metric("Everyone out (T)", mmss(result["T"]), f"{result['T']:.0f} s · bound {b['T']:.0f} s",
              delta_color="off", delta_arrow="off", border=True,
              help="When the last firefighter walks out. No plan can be faster than the bound.")
    k3.metric("Team", f"{firefighters} {'together' if together else 'split up'}",
              "enter at " + ", ".join(result["starts"]), delta_color="off", delta_arrow="off", border=True)
    if result["plans_checked"]:
        k4.metric("Plan quality", "Best possible", f"checked all {result['plans_checked']:,} plans",
                  delta_color="off", delta_arrow="off", border=True,
                  help=f"{result['plans_tied']:,} plans tie for the best value of the goal.")
    else:
        main = "H" if goal == "harm" else "T"
        gap = 100 * (result[main] / b[main] - 1) if b[main] > 0 else 0
        quick = " (quick setting)" if big else ""
        k4.metric("Plan quality", "Fast method" + quick,
                  f"{gap:.0f}% above the {main} bound" if big else "matched the best in 120/120 tests",
                  delta_color="off", delta_arrow="off", border=True,
                  help=f"Too many plans to try them all ({n_plans:.3g}), so the fast method was used. In 120 test "
                       f"cases small enough to check, it found the true best every time. "
                       + (f"For a building this big it skips the random restarts and improves only the greedy "
                          f"starting plans, so the plan may be a little worse than with restarts. " if big else "")
                       + f"The lower bound on {main} is loose (this plan is {gap:.0f}% above it); the true best is "
                       f"somewhere in between.")

    left, right = st.columns([2.3, 1], gap="medium")
    with left:
        st.markdown(status_legend(), unsafe_allow_html=True)
        st.plotly_chart(floor_plan(building, result, hazard=hazard, speed_ms=speed_ms), width="stretch",
                        config=PLOT_CONFIG)
    with right:
        st.markdown("##### The plan")
        st.markdown(plan_cards(result, hazard), unsafe_allow_html=True)

    st.markdown("##### Timeline")
    st.plotly_chart(timeline_chart(result), width="stretch", config=PLOT_CONFIG)

    with st.expander("Room details: who is likely inside and how urgent each room is", icon=":material/table:"):
        done = result["table"][result["table"].order != "out"].set_index("room")
        rt = S.room_table.copy()
        rt["checked_by"] = rt.room.map(done.firefighter)
        rt["done_at"] = rt.room.map(done.done_s).map(mmss)
        st.dataframe(
            rt.sort_values("urgency", ascending=False), hide_index=True, width="stretch",
            column_order=["room", "name", "floor", "use", "headcount", "expected_inside", "minutes_unsurvivable",
                          "urgency", "room_time_s", "expected_carried", "carry_out_s", "checked_by", "done_at"],
            column_config={
                "room": "Room", "name": "Name", "floor": "Floor", "use": "Use",
                "headcount": st.column_config.NumberColumn("People normally", format="%g"),
                "expected_inside": st.column_config.NumberColumn("Likely still inside", format="%.2f"),
                "minutes_unsurvivable": st.column_config.NumberColumn("Unsurvivable in (min)", format="%g"),
                "urgency": st.column_config.ProgressColumn("Urgency (people/min)", format="%.3f", min_value=0,
                                                           max_value=max(float(rt.urgency.max()), 1e-9)),
                "room_time_s": st.column_config.NumberColumn("Room time (s)", format="%.0f"),
                "expected_carried": st.column_config.NumberColumn("Likely carried out", format="%.2f"),
                "carry_out_s": st.column_config.NumberColumn("Carry-out (s)", format="%.1f"),
                "checked_by": "Checked by", "done_at": "Cleared at"})
        st.caption(f"Share of able occupants already out when the sweep starts: F = {S.F:.3f}. "
                   "Urgency = vulnerability × likely inside ÷ minutes until unsurvivable. "
                   "Carry-out = expected trips × (exit distance ÷ carrying speed + walk back).")
    with st.expander("Route timetable", icon=":material/schedule:"):
        tt = result["table"].copy()
        tt["order"] = tt["order"].astype(str)
        tt["arrive"] = tt.arrive_s.map(mmss)
        tt["done"] = tt.done_s.map(mmss)
        tt["leave"] = tt.leave_s.map(mmss)
        st.dataframe(tt[["firefighter", "start", "order", "room", "arrive", "done", "leave", "arrive_s", "done_s",
                         "carry_s"]],
                     hide_index=True, width="stretch",
                     column_config={"firefighter": "Firefighter", "start": "Entered at", "order": "Stop",
                                    "room": "Room / exit", "arrive": "Arrives", "done": "Search done",
                                    "leave": "Moves on",
                                    "carry_s": st.column_config.NumberColumn("Carry-out (s)", format="%.1f"),
                                    "arrive_s": st.column_config.NumberColumn("Arrives (s)", format="%.1f"),
                                    "done_s": st.column_config.NumberColumn("Done (s)", format="%.1f")})

# ----------------------------------------------------------------------------
# Blocked hallway tab
# ----------------------------------------------------------------------------
VERDICT_LOOK = {"severe": (st.error, ":material/dangerous:", "Severe disruption"),
                "meaningful": (st.warning, ":material/warning:", "Meaningful disruption"),
                "minor": (st.info, ":material/info:", "Minor disruption"),
                "no effect": (st.success, ":material/check_circle:", "No effect")}


def scan_chart(scan):
    top = scan[scan.plan_uses_it].head(15).iloc[::-1]
    fig = go.Figure()
    for col, color, label in (("T_change_pct", FF_COLORS[1], "Time T"), ("H_change_pct", FF_COLORS[0], "Harm H")):
        fig.add_trace(go.Bar(y=top.piece, x=top[col].clip(upper=1000), orientation="h", name=label,
                             marker_color=color, customdata=top.verdict,
                             hovertemplate="<b>%{y}</b>: %{x:+.1f}% (%{customdata})<extra></extra>"))
    base_layout(fig, 120 + 30 * len(top), "How much worse the best plan gets when one piece is blocked")
    fig.add_vline(x=10, line=dict(color=MUTED, dash="dot", width=1))
    fig.update_layout(barmode="group", legend=dict(orientation="h", y=-0.15, x=0),
                      xaxis_title="change from the original plan (%) · dotted line = 10% rule")
    return fig


with tab_block:
    compare = scan = None
    with st.expander("What counts as a meaningful disruption?", icon=":material/help:"):
        st.markdown(
            "A blocked piece is taken out of the network and the sweep is re-planned from scratch. Two tests:\n\n"
            "1. **The original plan uses the piece**: a firefighter walks through it (or an expected carry-out "
            "trip does). If not, nothing changes: the original plan still works at the same cost, and a "
            "blockage can never make any plan faster, so it is still the best.\n"
            "2. **The best new plan is at least 10% worse** in time T or harm H (the group's 10% rule).\n\n"
            "**No effect**: fails test 1. **Minor**: passes 1, fails 2. **Meaningful**: passes both. "
            "**Severe**: a room is cut off from every entrance, or no plan can reach every room.")
    if not blocked_all:
        st.info("Nothing is blocked. Choose a **Blocked hallway** piece in the sidebar to compare the re-planned sweep "
                "with the original, or scan every piece below to see which blockage would hurt most.",
                icon=":material/block:")
    else:
        with st.spinner("Planning the original sweep and comparing…"):
            compare = run_compare(building, P, visibility, together, firefighters, opts)
        say, icon, title = VERDICT_LOOK[compare["verdict"]]
        say(f"**{title}.** {compare['reason']}", icon=icon)
        base_res, new_res = compare["base"], compare["new"]
        m1, m2, m3 = st.columns(3)
        m1.metric("Original plan", f"T {mmss(base_res['T'])}", f"H {base_res['H']:.3f} · nothing blocked",
                  delta_color="off", delta_arrow="off", border=True)
        kept = ("impossible: a route is cut" if compare["kept_T"] == float("inf") else
                f"T {mmss(compare['kept_T'])} · H {compare['kept_H']:.3f}")
        m2.metric("Original plan, kept as is", "Impossible" if compare["kept_T"] == float("inf")
                  else f"T {mmss(compare['kept_T'])}", kept if compare["kept_T"] < float("inf") else
                  "a firefighter can't get through", delta_color="off", delta_arrow="off", border=True,
                  help="The old routes, walking around the blockage where there is another way.")
        m3.metric("Revised plan", f"T {mmss(new_res['T'])}",
                  f"T {compare['T_change_pct']:+.0f}% · H {new_res['H']:.3f} ({compare['H_change_pct']:+.0f}%)",
                  delta_color="off", delta_arrow="off", border=True)
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            st.markdown("##### Original plan (nothing blocked)")
            st.plotly_chart(floor_plan(compare["clean"], base_res, hazard=hazard, speed_ms=speed_ms, width_px=520),
                            width="stretch", config=PLOT_CONFIG, key="fp-original")
        with c2:
            st.markdown(f"##### Revised plan ({', '.join(blocked_all)} blocked)")
            st.plotly_chart(floor_plan(compare["clean"], new_res, hazard=hazard, speed_ms=speed_ms, width_px=520),
                            width="stretch", config=PLOT_CONFIG, key="fp-revised")
        st.markdown("##### Plans side by side")
        st.dataframe(compare["summary"], hide_index=True, width="stretch", column_config={
            "plan": "Plan", "H": st.column_config.NumberColumn("Harm H", format="%.3f"),
            "T_s": st.column_config.NumberColumn("T (s)", format="%.1f"),
            "H_change_pct": st.column_config.NumberColumn("H change (%)", format="%+.1f"),
            "T_change_pct": st.column_config.NumberColumn("T change (%)", format="%+.1f"),
            "routes": st.column_config.TextColumn("Routes", width="large")})
        st.markdown("##### Room by room")
        st.dataframe(compare["rooms"], hide_index=True, width="stretch", column_config={
            "room": "Room", "before_by": "Before: who", "before_stop": "Before: stop",
            "before_done_s": st.column_config.NumberColumn("Before: cleared (s)", format="%.1f"),
            "after_by": "After: who", "after_stop": "After: stop",
            "after_done_s": st.column_config.NumberColumn("After: cleared (s)", format="%.1f"),
            "done_change_s": st.column_config.NumberColumn("Cleared later by (s)", format="%+.1f"),
            "changed_hands": st.column_config.CheckboxColumn("Changed firefighter")})

    st.markdown("##### Which blockage would hurt most?")
    if gate("blockage scan", "blocking each hallway piece in turn"):
        with st.spinner("Blocking each hallway piece in turn and re-planning…"):
            scan, _ = run_scan(building, P, visibility, together, firefighters, opts)
        st.caption("Each hallway and stair piece blocked on its own (door pieces left out: blocking one just shuts "
                   "that room). Pieces the original plan never uses can't change anything, so they are not "
                   "re-planned.")
        if scan.plan_uses_it.any():
            st.plotly_chart(scan_chart(scan), width="stretch", config=PLOT_CONFIG)
        st.dataframe(scan.drop(columns=["from_node", "to_node"]), hide_index=True, width="stretch", column_config={
            "piece": "Piece", "kind": "Kind", "length_m": st.column_config.NumberColumn("Length (m)", format="%.1f"),
            "plan_uses_it": st.column_config.CheckboxColumn("Original plan uses it"),
            "H": st.column_config.NumberColumn("H", format="%.3f"),
            "T_s": st.column_config.NumberColumn("T (s)", format="%.1f"),
            "H_change_pct": st.column_config.NumberColumn("H change (%)", format="%+.1f"),
            "T_change_pct": st.column_config.NumberColumn("T change (%)", format="%+.1f"),
            "rooms_cut_off": "Rooms cut off", "verdict": "Verdict"})

# ----------------------------------------------------------------------------
# Team size tab
# ----------------------------------------------------------------------------
with tab_units:
    units = n_best = why = None
    if gate("team-size analysis", "comparing team sizes"):
        c1, c2 = st.columns([1, 3])
        max_units = c1.number_input("Try up to this many firefighters", 2, 8, 4)
        with st.spinner("Planning for each team size…"):
            units, _ = run_units(building, P, visibility, max_units, opts)
        n_best, why = bm.recommend_units(units)
        with c2:
            say = st.warning if why.startswith("Every extra") else st.success
            say(f"**Recommended: {n_best} firefighters**, entering at {units.set_index('firefighters').starts[n_best]}. "
                f"{why}", icon=":material/groups:")
        st.caption("Each team size gets its own best plan (split up, best entrances). Group rule: stop adding "
                   "firefighters when one more improves both H and T by less than 10%.")
        rec = units.set_index("firefighters").loc[n_best]
        g1, g2 = st.columns(2)
        g1.plotly_chart(line_chart(units.firefighters, [("Harm H", units.H)], "Harm H", "firefighters", "H",
                                   highlight=(n_best, rec.H)), width="stretch", config=PLOT_CONFIG)
        g2.plotly_chart(line_chart(units.firefighters, [("T", units.T_s)], "Everyone out, T (s)", "firefighters",
                                   "seconds", highlight=(n_best, rec.T_s)), width="stretch", config=PLOT_CONFIG)
        ut = units.copy()
        ut["H_gain"] = (-ut.H.pct_change() * 100).round(1)
        ut["T_gain"] = (-ut.T_s.pct_change() * 100).round(1)
        st.dataframe(ut, hide_index=True, width="stretch", column_config={
            "firefighters": "Firefighters", "starts": "Best entrances",
            "H": st.column_config.NumberColumn("Harm H", format="%.3f"),
            "T_s": st.column_config.NumberColumn("T (s)", format="%.1f"),
            "H_gain": st.column_config.NumberColumn("H better than one fewer (%)", format="%.1f"),
            "T_gain": st.column_config.NumberColumn("T better than one fewer (%)", format="%.1f"),
            "method": "Method"})

# ----------------------------------------------------------------------------
# Smoke tab
# ----------------------------------------------------------------------------
with tab_smoke:
    strategies = curve = None
    if gate("smoke analysis", "comparing smoke levels"):
        with st.spinner("Planning at every smoke level for both ways of working…"):
            strategies, curve = run_smoke(building, P, firefighters, opts)
        st.caption(f"{firefighters} firefighters, split up versus together, from clear air to dense smoke. The dotted line "
                   "is the visibility set in the sidebar.")
        g1, g2 = st.columns(2)
        g1.plotly_chart(line_chart(curve.visibility_m, [("Split up", curve.H_split), ("Together", curve.H_together)],
                                   "Harm H", "visibility (m), smaller = thicker smoke", "H", mark_x=visibility),
                        width="stretch", config=PLOT_CONFIG)
        g2.plotly_chart(line_chart(curve.visibility_m, [("Split up", curve.T_split_s), ("Together", curve.T_together_s)],
                                   "Everyone out, T (s)", "visibility (m), smaller = thicker smoke", "seconds",
                                   mark_x=visibility), width="stretch", config=PLOT_CONFIG)
        st.dataframe(strategies, hide_index=True, width="stretch", column_config={
            "smoke": "Smoke", "visibility_m": st.column_config.NumberColumn("Visibility (m)", format="%g"),
            "walking_speed_m_s": st.column_config.NumberColumn("Walking speed (m/s)", format="%.2f"),
            "H_split": st.column_config.NumberColumn("H, split up", format="%.3f"),
            "T_split_s": st.column_config.NumberColumn("T, split up (s)", format="%.1f"),
            "H_together": st.column_config.NumberColumn("H, together", format="%.3f"),
            "T_together_s": st.column_config.NumberColumn("T, together (s)", format="%.1f")})

# ----------------------------------------------------------------------------
# Sensitivity tab
# ----------------------------------------------------------------------------
with tab_whatif:
    wi = None
    if gate("sensitivity analysis", "testing every parameter"):
        with st.spinner("Re-planning with each parameter at its low and high value…"):
            wi = run_what_if(building, P, edited_params, visibility, together, firefighters, opts)
        c1, c2 = st.columns([1, 3])
        metric = c1.segmented_control("Show the effect on", ["H", "T"], default="H", key="wi_metric",
                                      format_func=lambda m: "Harm H" if m == "H" else "Time T") or "H"
        c2.caption("Each parameter set to its low, then its high value, one at a time, with everything else as in the "
                   "sidebar. The longest bars are the numbers Person 1 most needs to pin down.")
        st.plotly_chart(tornado(wi, f"{metric}_change_pct",
                                f"Which parameters move {'harm H' if metric == 'H' else 'T'} most"),
                        width="stretch", config=PLOT_CONFIG)
        with st.expander("All values", icon=":material/table:"):
            st.dataframe(wi, hide_index=True, width="stretch", column_config={
                "symbol": "Symbol", "meaning": "Meaning", "setting": "Setting",
                "value": st.column_config.NumberColumn("Value", format="%g"),
                "H": st.column_config.NumberColumn("H", format="%.3f"),
                "T_s": st.column_config.NumberColumn("T (s)", format="%.1f"),
                "H_change_pct": st.column_config.NumberColumn("H change (%)", format="%+.1f"),
                "T_change_pct": st.column_config.NumberColumn("T change (%)", format="%+.1f")})

# ----------------------------------------------------------------------------
# Export tab
# ----------------------------------------------------------------------------
with tab_export:
    st.markdown("#### Export")
    st.caption("Report charts are 300 dpi PNG files in the report style. The animation is one HTML file that opens in "
               "any browser.")
    if big and (units is None or curve is None or wi is None):
        st.caption("Analyses that were not run (Team size, Smoke, Sensitivity switches) are left out of the export.")
    groups = {
        "Tables (CSV)": {
            "routes.csv": result["table"].to_csv(index=False).encode(),
            "rooms.csv": result["scenario"].room_table.to_csv(index=False).encode()},
        "Charts for the report (PNG)": {
            "route_map.png": fig_bytes(bm.plot_route_map(result)),
            "timeline.png": fig_bytes(bm.plot_timeline(result, "Who is where, and when"))},
        "Animation and building": {
            "animation.html": floor_plan(building, result, hazard=hazard, speed_ms=speed_ms)
            .to_html(include_plotlyjs=True, config=PLOT_CONFIG).encode()},
    }
    if units is not None:
        groups["Tables (CSV)"]["team_size.csv"] = units.to_csv(index=False).encode()
        groups["Charts for the report (PNG)"]["team_size.png"] = fig_bytes(bm.plot_units(units))
    if curve is not None:
        groups["Tables (CSV)"]["smoke.csv"] = strategies.to_csv(index=False).encode()
        groups["Charts for the report (PNG)"]["smoke.png"] = fig_bytes(bm.plot_smoke(curve))
    if compare is not None:
        groups["Tables (CSV)"]["blockage_comparison.csv"] = compare["summary"].to_csv(index=False).encode()
        groups["Tables (CSV)"]["blockage_rooms.csv"] = compare["rooms"].to_csv(index=False).encode()
        groups["Charts for the report (PNG)"]["route_map_original.png"] = fig_bytes(
            bm.plot_route_map(compare["base"], "Original plan (nothing blocked)"))
    if scan is not None:
        groups["Tables (CSV)"]["blockage_scan.csv"] = scan.to_csv(index=False).encode()
    if wi is not None:
        groups["Tables (CSV)"]["sensitivity.csv"] = wi.to_csv(index=False).encode()
        groups["Charts for the report (PNG)"]["sensitivity_H.png"] = fig_bytes(bm.plot_what_if(wi, "H_change_pct"))
        groups["Charts for the report (PNG)"]["sensitivity_T.png"] = fig_bytes(bm.plot_what_if(wi, "T_change_pct"))
    wb = io.BytesIO()
    bm.save_building(building, wb, with_help=True)
    groups["Animation and building"]["building.xlsx"] = wb.getvalue()
    summary = (
        f"# Sweep results\n\n"
        f"- Building: {source}; {len(room_ids)} rooms\n"
        f"- Goal: {'least harm, then fastest' if goal == 'harm' else 'fastest, then least harm'}\n"
        f"- Visibility: {visibility:g} m; hazard: {hazard_label}; sweep starts {seconds} s after the alarm\n"
        f"- Carry-out of people who can't leave: {'included (expected time)' if carry else 'not included'}\n"
        f"- Blocked hallway: {', '.join(blocked_all) if blocked_all else 'none'}"
        + (f"; rooms cut off: {', '.join(result['cut_off'])}" if result["cut_off"] else "")
        + f"; walking around the outside: {'allowed' if outside else 'not allowed'}\n"
        + (f"- Blockage verdict: {compare['verdict']}. {compare['reason']} Original plan: H = "
           f"{compare['base']['H']:.3f}, T = {compare['base']['T']:.1f} s\n" if compare is not None else "") +
        f"- Firefighters: {firefighters}, {'together' if together else 'split up'}; allowed entrances: "
        f"{', '.join(starts)}\n"
        f"- Harm H: {result['H']:.3f} (lower bound {result['bounds']['H']:.3f})\n"
        f"- Everyone out T: {result['T']:.1f} s = {mmss(result['T'])} (lower bound {result['bounds']['T']:.1f} s)\n"
        f"- Method: {result['method']}\n"
        f"- Routes: " + "; ".join(f"{n} from {s}: {' → '.join(r)}" for n, s, r in
                                  zip(result['names'], result['starts'], result['routes'])) + "\n"
        + (f"- Recommended team size: {n_best} ({why})\n" if units is not None else
           "- Recommended team size: not run (Team size tab)\n") +
        f"- Parameters (placeholders): " + ", ".join(f"{k} = {v:g}" for k, v in P.items()) + "\n")
    groups["Animation and building"]["summary.md"] = summary.encode()

    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w") as z:
        for files in groups.values():
            for name, data in files.items():
                z.writestr(name, data)
    st.download_button("Download everything (zip)", zbuf.getvalue(), "sweep_results.zip", type="primary",
                       icon=":material/folder_zip:")
    mime = {"csv": "text/csv", "png": "image/png", "html": "text/html", "md": "text/markdown",
            "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}
    cols = st.columns(len(groups))
    for col, (title, files) in zip(cols, groups.items()):
        with col.container(border=True):
            st.markdown(f"**{title}**")
            for name, data in files.items():
                st.download_button(name, data, name, mime=mime[name.rsplit('.', 1)[1]], key=f"dl-{name}",
                                   width="stretch")
    with st.expander("Results summary (Markdown, for the report writers)", icon=":material/description:"):
        st.code(summary, language="markdown")
