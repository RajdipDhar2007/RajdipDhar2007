"""README teaser for the playable game: a scripted mini playfield next to the pitch."""
from __future__ import annotations
from .common import PAL, doc, screen, typo
from .lettering import solid
from .solid import darken, lighten, mix, slab

GAME_URL = "https://rajdipdhar2007.github.io/RajdipDhar2007/"


def arcade_card(mode: str) -> str:
    """README teaser for the playable game: a looping mini playfield next to the pitch and a PLAY button."""
    import random
    c = screen(mode)
    W, H = 860, 356
    page_c, c = c, dict(PAL["dark"], card="#0A0D30")           # the playfield is a dark screen in both themes
    field = c["card"]
    mf = typo.font(typo.MONO_B)
    rr = random.Random(12)
    fx, fy, fw, fh = 26, 26, 262, 278
    # ---- mini playfield
    stars = "".join(f'<circle class="st" cx="{fx + rr.randint(4, fw - 4)}" cy="{fy + rr.randint(0, fh)}" r="{rr.choice([.8, 1.1, 1.5])}" fill="{c["ink"]}" style="animation-duration:{rr.randint(3, 7)}s;animation-delay:-{rr.uniform(0, 6):.1f}s"/>' for _ in range(34))

    # ---- a scripted fight that follows the real game's rules: bullets kill bugs, kills drop pickups (H shield, R rapid fire),
    #      the rocket catches them and the effect shows on the rocket (shield ring, doubled fire rate, HUD chips, combo, score)
    import math as _m
    T, SHIP_T, VB, V = 13.2, 4.4, 209.0, 48.0                 # loop, ship sweep, bullet speed, bug speed (px/s)
    cxf, Y0, YTOP = fx + fw / 2, fy + fh - 52, fy - 14
    SHIP_Y = fy + fh - 22

    def shipx(t):
        return cxf - 70 * _m.cos(2 * _m.pi * t / SHIP_T)

    def P(t):
        return f"{max(0.0, min(100.0, t / T * 100)):.3f}%"
    plan = [(5, 80, c["leaf"]), (14, 125, c["leaf"]), (24, 95, c["ink"]), (33, 140, c["leaf"]), (43, 85, c["leaf"]), (52, 118, c["ink"])]
    DROPS = {1: "H", 3: "R"}                                  # which kills drop a pickup

    def fight_for(fires):
        out = []
        for n, yh, col in plan:
            bxp = shipx(n * .22)
            s0 = n * .22 + (Y0 - (yh + 10)) / VB - (yh - YTOP) / V
            best = None
            for m_, tf in enumerate(fires):                   # the first bullet that really meets this bug
                if abs(shipx(tf) - bxp) > 13:
                    continue
                t = (Y0 - YTOP - 10 + VB * tf + V * s0) / (VB + V)
                if t >= max(tf, s0) and t < T and (best is None or t < best[0]):
                    best = (t, m_)
            tc, m_ = best
            out.append(dict(x=bxp, s=s0, tc=tc, yc=YTOP + V * (tc - s0), m=m_, col=col))
        return out

    def arrival(xb, tc, yc):
        """First time after the drop starts falling when the ship is under x = xb (pickups fall at 55 to 110 px/s)."""
        u = max(-1.0, min(1.0, -(xb - cxf) / 70))
        base = _m.acos(u) * SHIP_T / (2 * _m.pi)
        need = (SHIP_Y - 6 - yc) / 110
        for t in sorted(t for k in range(0, 5) for t in (base + SHIP_T * k, -base + SHIP_T * k)):
            if t >= tc + need:
                return t

    fires = [n * .22 for n in range(60)]
    fight = fight_for(fires)
    arr = {i: arrival(fight[i]["x"], fight[i]["tc"], fight[i]["yc"]) for i in DROPS}
    t_rapid = arr[[i for i, k in DROPS.items() if k == "R"][0]]
    fires = sorted(fires + [n * .22 + .11 for n in range(60) if n * .22 + .11 >= t_rapid and n * .22 + .11 < T - .3])   # rapid fire = twice the shots
    fight = fight_for(fires)
    arr = {i: arrival(fight[i]["x"], fight[i]["tc"], fight[i]["yc"]) for i in DROPS}
    WIN = {"H": 4.4, "R": 3.4}
    fcss, bugs, booms, pickups, ship_fx, hud_fx = "", "", "", "", "", ""
    for i, f_ in enumerate(fight):
        x_, y_, s0, tc, col = f_["x"], f_["yc"], f_["s"], f_["tc"], f_["col"]
        fcss += (f"@keyframes bg{i}{{0%,{P(s0)}{{opacity:0;transform:translate({x_:.1f}px,{YTOP}px)}}{P(s0 + .03)}{{opacity:1;transform:translate({x_:.1f}px,{YTOP}px)}}"
                 f"{P(tc)}{{opacity:1;transform:translate({x_:.1f}px,{y_:.1f}px)}}{P(tc + .03)},100%{{opacity:0;transform:translate({x_:.1f}px,{y_:.1f}px)}}}}.bg{i}{{opacity:0;animation:bg{i} {T}s linear infinite}}")
        fcss += (f"@keyframes bm{i}{{0%,{P(tc)}{{r:3;opacity:0}}{P(tc + .03)}{{r:3;opacity:1}}{P(tc + .55)},100%{{r:30;opacity:0}}}}.bm{i}{{opacity:0;animation:bm{i} {T}s ease-out infinite}}"
                 f"@keyframes sd{i}{{0%,{P(tc)}{{opacity:0;transform:translate(0,0)}}{P(tc + .03)}{{opacity:1;transform:translate(0,0)}}{P(tc + .5)},100%{{opacity:0;transform:translate(var(--dx),var(--dy))}}}}.sd{i}{{opacity:0;animation:sd{i} {T}s ease-out infinite}}"
                 f"@keyframes pt{i}{{0%,{P(tc)}{{opacity:0;transform:translateY(0)}}{P(tc + .05)}{{opacity:1;transform:translateY(0)}}{P(tc + .9)},100%{{opacity:0;transform:translateY(-26px)}}}}.pt{i}{{opacity:0;animation:pt{i} {T}s ease-out infinite}}")
        bugs += (f'<g class="bg{i}"><g class="wob" style="animation-delay:-{i * .13:.2f}s"><ellipse cx="0" cy="2" rx="11" ry="13" fill="{c["card"]}" stroke="{col}" stroke-width="2"/>'
                 f'<path d="M-11 -4 l-7 -3 M-11 3 l-8 1 M-11 9 l-7 5 M11 -4 l7 -3 M11 3 l8 1 M11 9 l7 5 M-3 -13 l-4 -7 M3 -13 l4 -7" stroke="{col}" stroke-width="2" stroke-linecap="round"/>'
                 f'<circle cx="-4" cy="-4" r="2.4" fill="#fff"/><circle cx="4" cy="-4" r="2.4" fill="#fff"/></g></g>')
        shards = "".join(f'<circle class="sd{i}" cx="{x_:.1f}" cy="{y_:.1f}" r="2.4" fill="{[col, c["saffron"], "#fff"][k % 3]}" style="--dx:{22 * _m.cos(k * _m.pi / 3):.0f}px;--dy:{22 * _m.sin(k * _m.pi / 3):.0f}px"/>' for k in range(6))
        booms += (f'<circle class="bm{i}" cx="{x_:.1f}" cy="{y_:.1f}" r="3" fill="none" stroke="{col}" stroke-width="3"/>{shards}'
                  f'<path class="pt{i}" d="{mf.path("+100", 11, x_ - 14, y_ - 10, 1)[0]}" fill="{c["leaf"]}"/>')
        if i in DROPS:                                                # the kill drops a pickup that the rocket catches
            kind, ta = DROPS[i], arr[i]
            pc = c["leaf"] if kind == "H" else c["saffron"]
            fcss += (f"@keyframes pk{i}{{0%,{P(tc + .05)}{{opacity:0;transform:translate({x_:.1f}px,{y_:.1f}px)}}{P(tc + .12)}{{opacity:1;transform:translate({x_:.1f}px,{y_:.1f}px)}}"
                     f"{P(ta)}{{opacity:1;transform:translate({x_:.1f}px,{SHIP_Y - 6}px)}}{P(ta + .03)},100%{{opacity:0;transform:translate({x_:.1f}px,{SHIP_Y - 6}px)}}}}.pk{i}{{opacity:0;animation:pk{i} {T}s linear infinite}}")
            pickups += (f'<g class="pk{i}"><circle class="pwh" r="14" fill="{pc}"/><circle class="pwsp" r="13" fill="none" stroke="{pc}" stroke-width="2" stroke-dasharray="4 5" stroke-linecap="round"/>'
                        f'<circle r="10" fill="{c["card"]}" stroke="{pc}" stroke-width="2"/><path d="{mf.path(kind, 11, -3.6, 4)[0]}" fill="{pc}"/></g>')
            word = "SHIELD" if kind == "H" else "RAPID FIRE"
            wd, ww = mf.path(word, 9, 0, 0, 1)
            tx = max(fx + 8, min(fx + fw - 8 - ww, x_ - ww / 2))
            fcss += (f"@keyframes ft{i}{{0%,{P(ta)}{{opacity:0;transform:translateY(0)}}{P(ta + .05)}{{opacity:1;transform:translateY(0)}}{P(ta + 1.1)},100%{{opacity:0;transform:translateY(-30px)}}}}.ft{i}{{opacity:0;animation:ft{i} {T}s ease-out infinite}}"
                     f"@keyframes cb{i}{{0%,{P(ta)}{{r:6;opacity:0}}{P(ta + .03)}{{r:6;opacity:1}}{P(ta + .5)},100%{{r:38;opacity:0}}}}.cb{i}{{opacity:0;animation:cb{i} {T}s ease-out infinite}}"
                     f"@keyframes fx{kind}{{0%,{P(ta)}{{opacity:0}}{P(ta + .08)}{{opacity:1}}{P(min(ta + WIN[kind], T - .05) - .15)}{{opacity:1}}{P(min(ta + WIN[kind], T - .05))},100%{{opacity:0}}}}.fx{kind}{{opacity:0;animation:fx{kind} {T}s linear infinite}}"
                     f"@keyframes tm{kind}{{0%,{P(ta)}{{opacity:0;transform:scaleX(1)}}{P(ta + .05)}{{opacity:1;transform:scaleX(1)}}{P(min(ta + WIN[kind], T - .05))}{{opacity:1;transform:scaleX(0)}}{P(min(ta + WIN[kind], T - .05) + .01)},100%{{opacity:0;transform:scaleX(0)}}}}.tm{kind}{{opacity:0;transform-box:fill-box;transform-origin:left;animation:tm{kind} {T}s linear infinite}}")
            booms += f'<g class="ft{i}"><path d="{wd}" transform="translate({tx:.1f} {SHIP_Y - 26})" fill="{pc}"/></g>'
            ship_fx += f'<circle class="cb{i}" cx="0" cy="0" r="6" fill="none" stroke="{pc}" stroke-width="3"/>'
            if kind == "H":
                ship_fx += f'<g class="fxH"><circle class="shr" r="27" fill="{c["leaf"]}" fill-opacity=".12" stroke="{c["leaf"]}" stroke-width="2.4"/></g>'
            else:
                ship_fx += (f'<g class="fxR"><circle class="pwsp" r="21" fill="none" stroke="{c["saffron"]}" stroke-width="2" stroke-dasharray="3 5" stroke-linecap="round"/>'
                            f'<path class="fl" d="M-6 9 Q-9 30 -3 9Z M6 9 Q9 30 3 9Z" fill="{c["saffron"]}"/></g>')
            cxh = fx + 12 + (0 if kind == "H" else 40)
            hud_fx += (f'<g class="fx{kind}"><rect x="{cxh}" y="{fy + 30}" width="34" height="16" rx="8" fill="none" stroke="{pc}" stroke-width="1.6"/>'
                       f'<path d="{mf.path(kind, 9, cxh + 5, fy + 42, 0)[0]}" fill="{pc}"/><rect class="tm{kind}" x="{cxh + 16}" y="{fy + 36}" width="14" height="4" rx="2" fill="{pc}"/></g>')
    bullets = ""
    hit = {f_["m"]: f_["tc"] for f_ in fight}
    for m_, tf in enumerate(fires):
        if m_ in hit:
            dt_ = hit[m_] - tf
            fcss += (f"@keyframes bh{m_}{{0%{{opacity:0;transform:translateY(0)}}.01%{{opacity:1;transform:translateY(0)}}{P(dt_)}{{opacity:1;transform:translateY({-VB * dt_:.1f}px)}}{P(dt_ + .02)},100%{{opacity:0;transform:translateY({-VB * dt_:.1f}px)}}}}"
                     f".bh{m_}{{opacity:0;animation:bh{m_} {T}s linear infinite both}}")
            cls = f"bh{m_}"
        else:
            cls = "bl"
        bullets += f'<rect class="{cls}" x="{shipx(tf) - 2:.1f}" y="{Y0}" width="4" height="14" rx="2" fill="{c["saffron"]}" style="animation-delay:{tf:.2f}s"/>'
    fcss += (f"@keyframes bl{{0%{{opacity:0;transform:translateY(0)}}.01%{{opacity:1;transform:translateY(0)}}{P(1.06)}{{opacity:.25;transform:translateY(-222px)}}{P(1.08)},100%{{opacity:0;transform:translateY(-222px)}}}}"
             f".bl{{opacity:0;animation:bl {T}s linear infinite both}}"
             "@keyframes shr{0%,100%{opacity:.7;transform:scale(1)}50%{opacity:1;transform:scale(1.07)}}.shr{animation:shr .5s ease-in-out infinite}")
    # score counts up with every kill; combo shows when kills come quickly (as in the game)
    order = sorted(f_["tc"] for f_ in fight)
    marks = [0.0] + order + [T]
    hud = ""
    for k in range(len(marks) - 1):
        t0, t1 = marks[k], marks[k + 1]
        fcss += (f"@keyframes sc{k}{{0%,{P(t0)}{{opacity:{1 if k == 0 else 0}}}{P(t0 + .001)}{{opacity:1}}{P(t1)}{{opacity:1}}{P(t1 + .001)},100%{{opacity:0}}}}"
                 f".sc{k}{{opacity:{1 if k == 0 else 0};animation:sc{k} {T}s linear infinite}}")
        hud += f'<path class="sc{k}" d="{mf.path(f"SCORE {4200 + 100 * k:06d}", 10, fx + 12, fy + 20, 1)[0]}" fill="{c["saffron"]}"/>'
    combo = 0
    for k, tk in enumerate(order):
        combo = combo + 1 if k and tk - order[k - 1] < 1.7 else 1
        if combo >= 2:
            end = order[k + 1] if k + 1 < len(order) and order[k + 1] - tk < 1.7 else tk + 1.7
            fcss += (f"@keyframes cm{k}{{0%,{P(tk)}{{opacity:0}}{P(tk + .001)}{{opacity:1}}{P(end)}{{opacity:1}}{P(end + .001)},100%{{opacity:0}}}}.cm{k}{{opacity:0;animation:cm{k} {T}s linear infinite}}")
            hud += f'<path class="cm{k}" d="{mf.path(f"COMBO x{combo}", 10, fx + fw - 12 - mf.width(f"COMBO x{combo}", 10, 1), fy + 38, 1)[0]}" fill="{c["saffron"]}"/>'
    hud += f'<path d="{mf.path("WAVE 3", 10, fx + fw - 62, fy + 20, 1)[0]}" fill="{c["muted"]}"/>'
    hud += "".join(f'<path d="M{fx + fw - 18 - i * 14} {fy + 54} l4 -10 l4 10 l-4 -3z" fill="{c["leaf"]}"/>' for i in range(3)) + hud_fx
    ship = (f'<g transform="translate({cxf} {SHIP_Y})"><g class="sh">{ship_fx}<path d="M0 -16 L11 12 L0 6 L-11 12Z" fill="{c["ink"]}"/>'
            f'<path class="fl" d="M-3 9 Q0 24 3 9Z" fill="{c["leaf"]}"/></g></g>')
    # ---- right side copy
    from .hero import text
    c = page_c
    tx = 336
    title, _ = solid("BUG HUNTER", tx, 58, 44, c, 9, .18, .14, sweep=True)
    lines = ["A small space shooter that runs in the browser.", "Shoot the bugs, dodge what they throw back,", "and try to get past the SEGFAULT boss."]
    copy = "".join(text(ln, tx, 152 + k * 26, 17, c["ink"], typo.MEDIUM) for k, ln in enumerate(lines))
    bx, by, bw, bh, dp = tx, 242, 184, 52, 9
    ink = "#0B0E33"
    base = "".join(f'<rect x="{bx + k * .5}" y="{by + k}" width="{bw}" height="{bh}" rx="16" fill="{darken(c["saffron"], .3 + .35 * k / dp)}"/>' for k in range(dp, 0, -1))
    play = (f'{base}<g class="prs"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="16" fill="url(#btn)"/><path class="tri" d="M{bx + 28} {by + 16} v20 l17 -10Z" fill="{ink}"/>'
            f'{text("Play it", bx + 64, by + 33, 19, ink, typo.HEAD)}</g>')
    # the playfield is the glass of a monitor turned slightly towards the text
    turn = "matrix(.95 .055 0 .97 16 4)"
    shell = "".join(f'<rect x="{fx - 9 + k}" y="{fy - 9 + k * .4:.1f}" width="{fw + 18}" height="{fh + 18}" rx="20" fill="{mix(page_c["side"], page_c["deep"], k / 16)}"/>' for k in range(16, 0, -1))
    css = fcss + ("@keyframes wob{0%,100%{transform:rotate(-7deg)}50%{transform:rotate(7deg)}}.wob{transform-box:fill-box;transform-origin:center;animation:wob 1.4s ease-in-out infinite}"
           "@keyframes pwh{0%,100%{opacity:.3;transform:scale(1)}50%{opacity:.8;transform:scale(1.5)}}.pwh{transform-box:fill-box;transform-origin:center;animation:pwh 1s ease-in-out infinite}"
           "@keyframes pwsp{to{transform:rotate(360deg)}}.pwsp{transform-box:fill-box;transform-origin:center;animation:pwsp 2.4s linear infinite}"
           "@keyframes prs{0%,84%,100%{transform:translateY(0)}92%{transform:translateY(6px)}}.prs{animation:prs 3s ease-in-out infinite}"
           "@keyframes sh{" + "".join(f"{k * 2.5:g}%{{transform:translateX({-70 * _m.cos(2 * _m.pi * k / 40):.1f}px)}}" for k in range(41)) + "}.sh{animation:sh 4.4s linear infinite}"
           "@keyframes st{0%{transform:translateY(0);opacity:.2}50%{opacity:1}100%{transform:translateY(40px);opacity:.2}}.st{animation:st 5s linear infinite}"
           "@keyframes fl{0%,100%{transform:scaleY(1)}50%{transform:scaleY(1.7)}}.fl{transform-box:fill-box;transform-origin:top;animation:fl .8s ease-in-out infinite}"
           "@keyframes tri{0%,100%{transform:translateX(0)}50%{transform:translateX(4px)}}.tri{animation:tri 1.1s ease-in-out infinite}")
    body = (f'{slab(0, 0, W, H, c, 12, 24, side=c["saffron"])}<clipPath id="pf"><rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="13"/></clipPath>'
            f'<g transform="{turn}">{shell}<rect x="{fx - 9}" y="{fy - 9}" width="{fw + 18}" height="{fh + 18}" rx="20" fill="{c["cap"]}" stroke="{c["rim"]}" stroke-width="1.5"/>'
            f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="13" fill="url(#glass)"/>'
            f'<g clip-path="url(#pf)">{stars}{bugs}{booms}{bullets}{pickups}{ship}{hud}<path d="M{fx} {fy} h150 l-120 {fh} h-30Z" fill="#fff" opacity=".035"/></g></g>{title}{copy}{play}')
    defs = (f'<linearGradient id="glass" x1="0" y1="0" x2=".4" y2="1"><stop offset="0" stop-color="{field}"/><stop offset="1" stop-color="#2B31B4"/></linearGradient>'
            f'<linearGradient id="btn" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{lighten(c["saffron"], .28)}"/><stop offset="1" stop-color="{c["saffron"]}"/></linearGradient>')
    return doc(W, H, body, css, defs, "Bug Hunter, a playable arcade shooter. Click to play.")

