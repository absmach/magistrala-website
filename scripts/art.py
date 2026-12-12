"""Animated page illustrations (inline SVG + SMIL), used as {{art:name}} in pages.

They share the look of the home hero flow: flat cards with an icon tile,
thin curved wires and small pulses, ink and cobalt. Colours come from
`ax-*` classes in styles.css, so a drawing follows the light/dark theme.
"""

from __future__ import annotations

import re


def window(dur: float, a: float, b: float, fade: float = 0.12) -> str:
    """values/keyTimes for an opacity that is 1 between a and b seconds of a `dur` cycle."""
    def k(s: float) -> str:
        return f"{min(max(s / dur, 0), 1):.4f}"
    return (f'values="0;0;1;1;0;0" keyTimes="0;{k(a)};{k(a + fade)};{k(b - fade)};{k(b)};1" '
            f'dur="{dur}s" repeatCount="indefinite"')


def atom_hub() -> str:
    """Every part of the platform asks Atom before it acts; Atom answers allow or deny."""
    W, H = 560, 440
    dur, slot = 8.0, 2.0
    cw, ch = 214, 62
    ax, ay, aw, ah = 160, 168, 240, 104  # the Atom card
    callers = [  # x, y, icon, name, question, allowed, where the wire meets Atom
        (0, 18, "network", "FluxMQ", "may meter-114 publish?", True, (ax + 56, ay)),
        (W - cw, 18, "layout-dashboard", "Console &amp; APIs", "may alice edit this?", True, (ax + aw - 56, ay)),
        (0, H - 80, "bell", "Alarms &amp; reports", "what may she see?", True, (ax + 56, ay + ah)),
        (W - cw, H - 80, "bot", "AI agent · MCP", "delete meter-114?", False, (ax + aw - 56, ay + ah)),
    ]
    wires, cards, moving, halos = [], [], [], []
    for i, (x, y, ic, name, q, ok, (ex, ey)) in enumerate(callers):
        t0 = i * slot
        sx, sy = x + cw / 2, (y + ch) if y < ay else y
        mid = (sy + ey) / 2
        pid = f"axw{i}"
        wires.append(f'<path id="{pid}" d="M{sx},{sy} C{sx},{mid} {ex},{mid} {ex},{ey}"/>')
        deny = "" if ok else " is-deny"
        cards.append(
            f'<g class="ax-card" transform="translate({x} {y})"><rect class="ax-card-bg" width="{cw}" height="{ch}" rx="14"/>'
            f'<rect class="ax-card-hl{deny}" width="{cw}" height="{ch}" rx="14" opacity="0"><animate attributeName="opacity" {window(dur, t0, t0 + 1.95, 0.1)}/></rect>'
            f'<rect class="ax-ic-bg" x="12" y="13" width="36" height="36" rx="9"/>'
            f'<use class="ax-ic" href="#i-{ic}" x="21" y="22" width="18" height="18"/>'
            f'<text class="ax-name" x="60" y="28">{name}</text><text class="ax-sub" x="60" y="46">{q}</text></g>')
        k = lambda s: f"{s / dur:.4f}"  # noqa: E731
        moving.append(  # the question: a pulse from the caller to Atom
            f'<circle class="ax-pulse" r="4.5" opacity="0"><animateMotion dur="{dur}s" repeatCount="indefinite" calcMode="linear" '
            f'keyPoints="0;0;1;1" keyTimes="0;{k(t0)};{k(t0 + 0.7)};1"><mpath href="#{pid}"/></animateMotion>'
            f'<animate attributeName="opacity" {window(dur, t0, t0 + 0.72, 0.04)}/></circle>')
        moving.append(  # the answer: a labelled pill back to the caller
            f'<g class="ax-ans{deny}" opacity="0"><rect x="-32" y="-12" width="64" height="24" rx="12"/>'
            f'<text y="4.5" text-anchor="middle">{"✓ allow" if ok else "✕ deny"}</text>'
            f'<animateMotion dur="{dur}s" repeatCount="indefinite" calcMode="linear" '
            f'keyPoints="1;1;0;0" keyTimes="0;{k(t0 + 0.95)};{k(t0 + 1.75)};1"><mpath href="#{pid}"/></animateMotion>'
            f'<animate attributeName="opacity" {window(dur, t0 + 0.9, t0 + 1.95, 0.08)}/></g>')
        halos.append(
            f'<rect class="ax-halo" x="{ax - 7}" y="{ay - 7}" width="{aw + 14}" height="{ah + 14}" rx="25" opacity="0">'
            f'<animate attributeName="opacity" {window(dur, t0 + 0.68, t0 + 1.1, 0.06)}/></rect>')
    out = [f'<svg class="ax" viewBox="0 0 {W} {H}" role="img" aria-label="FluxMQ, the console and APIs, alarms and reports, '
           'and an AI agent each ask Atom before they act. Atom answers allow to the first three and deny to the agent.">']
    out.append('<g class="ax-wires">' + "".join(wires) + "</g>")
    out += halos
    out.append(f'<g class="ax-atom"><rect class="ax-atom-bg" x="{ax}" y="{ay}" width="{aw}" height="{ah}" rx="20"/>'
               f'<rect class="ax-atom-ic" x="{ax + 18}" y="{ay + 18}" width="40" height="40" rx="10"/>'
               f'<use href="#i-shield-check" x="{ax + 27}" y="{ay + 27}" width="22" height="22"/>'
               f'<text class="ax-atom-name" x="{ax + 70}" y="{ay + 38}">Atom</text>'
               f'<text class="ax-atom-sub" x="{ax + 70}" y="{ay + 56}">checks every request</text>'
               f'<text class="ax-atom-sub is-dim" x="{ax + 18}" y="{ay + 86}">identity · policy · PKI</text></g>')
    out += cards
    out += moving
    out.append("</svg>")
    return "\n".join(out)


def cluster() -> str:
    """A FluxMQ cluster scales out by one node, then does a rolling upgrade without dropping sessions."""
    W, H = 600, 366
    dur = 16.0
    nx = [90, 230, 370, 510]           # node centres
    ny, nw, nh = 168, 120, 74          # node cards: top, width, height
    cy = 46                            # client row
    cx = [44 + i * 57 for i in range(10)]

    def k(s: float) -> str:
        return f"{s / dur:.4f}"

    def wire(c: int, n: int) -> str:
        return f"M{cx[c]},{cy + 7} C{cx[c]},{(cy + ny) / 2 + 6} {nx[n]},{(cy + ny) / 2 - 6} {nx[n]},{ny}"

    # (client, [(time, node)], appears_at)
    plan = [(0, [(0, 0)], 0), (1, [(0, 0)], 0), (2, [(0, 0)], 0),
            (3, [(0, 1), (9.0, 0)], 0), (4, [(0, 1), (9.2, 2)], 0), (5, [(0, 1), (9.4, 2)], 0),
            (6, [(0, 2)], 0), (7, [(0, 2)], 0),
            (8, [(0, 3)], 5.0), (9, [(0, 3)], 5.3)]
    out = [f'<svg class="ax ax-cluster" viewBox="0 0 {W} {H}" role="img" aria-label="A FluxMQ cluster serving devices. '
           'A fourth node joins and new connections land on it. Then node 2 is drained for an upgrade: its sessions move to '
           'the other nodes with their subscriptions and in-flight messages, and it comes back on the new version.">']
    # cluster fabric under the nodes
    out.append(f'<g class="ax-fabric"><rect x="24" y="{ny + nh + 40}" width="{W - 48}" height="44" rx="12"/>'
               f'<text x="{W / 2}" y="{ny + nh + 67}" text-anchor="middle">embedded etcd · gRPC routing over mTLS · session ownership</text>'
               + "".join(f'<path d="M{x},{ny + nh} V{ny + nh + 40}"/>' for x in nx) + "</g>")
    # clients and their wires
    dyn = []
    for c, moves, at in plan:
        ds, kt = [], []
        for i, (tm, n) in enumerate(moves):
            if i == 0:
                ds.append(wire(c, n)); kt.append(0.0)
            else:
                ds += [wire(c, moves[i - 1][1]), wire(c, n)]; kt += [tm, tm + 0.7]
        ds.append(ds[-1]); kt.append(dur)
        anim = (f'<animate attributeName="d" dur="{dur}s" repeatCount="indefinite" values="{";".join(ds)}" '
                f'keyTimes="{";".join(k(x) for x in kt)}"/>') if len(moves) > 1 else ""
        show = (f'<animate attributeName="opacity" {window(dur, at, dur - 0.5, 0.3)}/>') if at else ""
        hidden = ' opacity="0"' if at else ""
        dyn.append(f'<g{hidden}>{show}<path class="ax-link" d="{ds[0]}">{anim}'
                   f'<animate attributeName="stroke-dashoffset" values="0;-18" dur="0.9s" repeatCount="indefinite"/></path>'
                   f'<circle class="ax-client" cx="{cx[c]}" cy="{cy}" r="7"/></g>')
    out.append(f'<g class="ax-clients"><animate attributeName="opacity" {window(dur, 0, dur - 0.1, 0.35)}/>' + "".join(dyn) + "</g>")
    out.append(f'<text class="ax-tag" x="24" y="{cy - 22}">devices · gateways · apps</text>')

    # nodes: name, status pill and session count change over time
    def states(n: int):  # (from, to, status, css, sessions)
        return {
            0: [(0, 9.1, "ready", "", "3 sessions"), (9.1, dur, "ready", "", "4 sessions")],
            1: [(0, 8.4, "ready", "", "3 sessions"), (8.4, 10.2, "draining", "is-warn", "handing over"),
                (10.2, 12.6, "upgrading", "is-off", "0 sessions"), (12.6, dur, "ready · v1.0.1", "", "0 sessions")],
            2: [(0, 9.5, "ready", "", "2 sessions"), (9.5, dur, "ready", "", "4 sessions")],
            3: [(4.0, 4.9, "joining", "is-off", "0 sessions"), (4.9, 5.3, "ready", "", "0 sessions"),
                (5.3, 5.6, "ready", "", "1 session"), (5.6, dur, "ready", "", "2 sessions")],
        }[n]
    for n, x in enumerate(nx):
        x0 = x - nw / 2
        body = (f'<rect class="ax-node-bg" x="{x0}" y="{ny}" width="{nw}" height="{nh}" rx="14"/>'
                f'<text class="ax-node-name" x="{x0 + 14}" y="{ny + 26}">fluxmq-{n + 1}</text>')
        for a, b, label, css, sess in states(n):
            fade = 0.15 if a else 0
            body += (f'<g opacity="0"><animate attributeName="opacity" {window(dur, a, b, fade)}/>'
                     f'<circle class="ax-dot {css}" cx="{x0 + 18}" cy="{ny + 47}" r="4"/>'
                     f'<text class="ax-state {css}" x="{x0 + 28}" y="{ny + 51}">{label}</text>'
                     f'<text class="ax-count" x="{x0 + 14}" y="{ny + 66}">{sess}</text></g>')
        if n == 1:  # outline while draining
            body += (f'<rect class="ax-node-warn" x="{x0}" y="{ny}" width="{nw}" height="{nh}" rx="14" opacity="0">'
                     f'<animate attributeName="opacity" {window(dur, 8.4, 10.2, 0.15)}/></rect>')
        if n == 3:  # the slot is empty until the node joins
            out.append(f'<rect class="ax-slot" x="{x0}" y="{ny}" width="{nw}" height="{nh}" rx="14"/>'
                       f'<text class="ax-slot-t" x="{x}" y="{ny + 42}" text-anchor="middle">+ node</text>')
            body = (f'<g opacity="0"><animate attributeName="opacity" {window(dur, 4.0, dur - 0.4, 0.4)}/>' + body + "</g>")
        out.append(f'<g class="ax-node">{body}</g>')

    # captions for each phase
    caps = [(0.2, 4.0, "Steady state: three nodes share the load"),
            (4.0, 8.3, "Scale out: add a node, new connections land on it"),
            (8.3, 12.5, "Rolling upgrade: sessions move with their subscriptions and in-flight messages"),
            (12.5, 15.6, "Back in service on the new version. No client lost its session.")]
    for a, b, text in caps:
        out.append(f'<text class="ax-cap" x="{W / 2}" y="{H - 8}" text-anchor="middle" opacity="0">{text}'
                   f'<animate attributeName="opacity" {window(dur, a, b, 0.3)}/></text>')
    out.append("</svg>")
    return "\n".join(out)


def _mini(label: str, body: str) -> str:
    # A delayed pulse would sit at the SVG origin until it starts: keep it hidden until then.
    body = re.sub(r'<circle class="(ax-pulse[^"]*)" r="([\d.]+)"><animateMotion ([^>]*?)begin="([\d.]+)s"',
                  lambda m: (f'<circle class="{m[1]}" r="{m[2]}"' + (f' opacity="0"><set attributeName="opacity" to="1" begin="{m[4]}s"/>'
                             if float(m[4]) > 0 else '>') + f'<animateMotion {m[3]}begin="{m[4]}s"'), body)
    return (f'<svg class="ax ax-mini" viewBox="0 0 260 150" role="img" aria-label="{label}">{body}</svg>')


def deploy_compose() -> str:
    """One machine; the services come up one by one."""
    dur = 6.0
    svcs = ["fluxmq", "atom", "rules", "alarms", "ui", "db"]
    body = ('<rect class="ax-node-bg" x="30" y="14" width="200" height="122" rx="14"/>'
            '<text class="ax-term" x="46" y="38">$ docker compose up</text>')
    for i, s in enumerate(svcs):
        x, y = 46 + (i % 3) * 58, 56 + (i // 3) * 36
        a = 0.4 + i * 0.35
        body += (f'<g opacity="0"><animate attributeName="opacity" {window(dur, a, dur - 0.3, 0.2)}/>'
                 f'<rect class="ax-chip" x="{x}" y="{y}" width="52" height="26" rx="7"/>'
                 f'<circle class="ax-dot" cx="{x + 9}" cy="{y + 13}" r="3"/>'
                 f'<text class="ax-chip-t" x="{x + 16}" y="{y + 17}">{s}</text></g>')
    return _mini("One machine running every Magistrala service with Docker Compose.", body)


def deploy_k8s() -> str:
    """A cluster scales its replicas out, then back."""
    dur = 7.0
    body = ('<rect class="ax-frame" x="14" y="14" width="232" height="122" rx="14"/>'
            '<text class="ax-term" x="28" y="36">kubernetes</text>')
    for n in range(3):
        x = 28 + n * 74
        body += f'<rect class="ax-node-bg" x="{x}" y="48" width="64" height="74" rx="10"/>'
        for p in range(4):
            px, py = x + 10 + (p % 2) * 24, 58 + (p // 2) * 30
            extra = p >= 2
            if extra:
                a = 1.6 + n * 0.25 + (p - 2) * 0.2
                body += (f'<rect class="ax-pod is-new" x="{px}" y="{py}" width="20" height="22" rx="5" opacity="0">'
                         f'<animate attributeName="opacity" {window(dur, a, 5.6, 0.25)}/></rect>')
            else:
                body += f'<rect class="ax-pod" x="{px}" y="{py}" width="20" height="22" rx="5"/>'
    body += (f'<text class="ax-count" x="232" y="36" text-anchor="end" opacity="1">replicas 6'
             f'<animate attributeName="opacity" values="1;1;0;0;1;1" keyTimes="0;{1.5 / dur:.3f};{1.6 / dur:.3f};{5.7 / dur:.3f};{5.8 / dur:.3f};1" dur="{dur}s" repeatCount="indefinite"/></text>'
             f'<text class="ax-count is-on" x="232" y="36" text-anchor="end" opacity="0">replicas 12'
             f'<animate attributeName="opacity" {window(dur, 1.6, 5.7, 0.1)}/></text>')
    return _mini("A Kubernetes cluster scaling Magistrala's stateless services from six replicas to twelve.", body)


def deploy_edge() -> str:
    """Sensors report to a gateway running at the site."""
    dur = 3.0
    gx, gy = 130, 84
    sens = [(34, 34), (34, 120), (226, 34), (226, 120), (130, 22)]
    body = ""
    for i, (x, y) in enumerate(sens):
        pid = f"axe{i}"
        body += f'<path id="{pid}" class="ax-wire-s" d="M{x},{y} L{gx},{gy}"/>'
        body += (f'<circle class="ax-pulse" r="3.2"><animateMotion dur="{dur}s" begin="{i * 0.55:.2f}s" repeatCount="indefinite">'
                 f'<mpath href="#{pid}"/></animateMotion></circle>')
        body += f'<circle class="ax-client" cx="{x}" cy="{y}" r="7"/>'
    body += (f'<rect class="ax-node-bg" x="{gx - 52}" y="{gy - 24}" width="104" height="48" rx="12"/>'
             f'<use class="ax-ic" href="#i-cpu" x="{gx - 42}" y="{gy - 9}" width="18" height="18"/>'
             f'<text class="ax-chip-t is-lg" x="{gx - 18}" y="{gy - 2}">edge</text>'
             f'<text class="ax-count" x="{gx - 18}" y="{gy + 12}">gateway</text>')
    return _mini("Sensors at a site reporting to an edge gateway close to the machines.", body)


def deploy_hybrid() -> str:
    """Edge sites stream into one central cluster."""
    dur = 2.4
    cx, cy = 196, 75
    sites = [(52, 34), (52, 75), (52, 116)]
    body = ""
    for i, (x, y) in enumerate(sites):
        pid = f"axh{i}"
        body += f'<path id="{pid}" class="ax-wire-s" d="M{x + 30},{y} C{x + 70},{y} {cx - 80},{cy} {cx - 42},{cy}"/>'
        body += (f'<circle class="ax-pulse" r="3.2"><animateMotion dur="{dur}s" begin="{i * 0.8:.2f}s" repeatCount="indefinite">'
                 f'<mpath href="#{pid}"/></animateMotion></circle>')
        body += (f'<rect class="ax-node-bg" x="{x - 30}" y="{y - 14}" width="60" height="28" rx="8"/>'
                 f'<text class="ax-chip-t" x="{x}" y="{y + 4}" text-anchor="middle">site {i + 1}</text>')
    body += (f'<rect class="ax-core" x="{cx - 42}" y="{cy - 46}" width="84" height="92" rx="16"/>'
             f'<use href="#i-globe" class="ax-core-ic" x="{cx - 11}" y="{cy - 30}" width="22" height="22"/>'
             f'<text class="ax-core-t" x="{cx}" y="{cy + 14}" text-anchor="middle">central</text>'
             f'<text class="ax-core-t" x="{cx}" y="{cy + 29}" text-anchor="middle">cluster</text>')
    return _mini("Several edge sites streaming data into one central Magistrala cluster in any cloud or data center.", body)


# ------------------------------------------------------------ security: safe by default
def _row_t(x: float, y: float, text: str, cls: str = "ax-chip-t") -> str:
    return f'<text class="{cls}" x="{x}" y="{y}">{text}</text>'


def safe_keys() -> str:
    """Rotation: a new key becomes primary, the old primary keeps verifying as standby, the oldest retires."""
    dur = 9.0
    r = 3.2  # the rotation
    body = ('<rect class="ax-node-bg" x="22" y="12" width="216" height="128" rx="14"/>'
            '<text class="ax-term" x="38" y="34">/.well-known/jwks.json</text>'
            f'<g opacity="0"><animate attributeName="opacity" {window(dur, r - 0.4, r + 0.9, 0.15)}/>'
            '<rect class="ax-chip is-on" x="160" y="22" width="66" height="18" rx="9"/>'
            '<text class="ax-chip-t" x="193" y="35" text-anchor="middle">rotate</text></g>')
    keys = [  # y, kid, states, visible window
        (46, "kid K3", [(r, dur, "primary · signs", "")], (r, dur)),
        (76, "kid K2", [(0, r, "primary · signs", ""), (r, dur, "standby · verifies", "is-off")], (0, dur)),
        (106, "kid K1", [(0, r, "standby · verifies", "is-off"), (r, 5.8, "retired", "is-bad")], (0, 5.8)),
    ]
    for y, kid, states, (a, b) in keys:
        inner = (f'<rect class="ax-chip" x="34" y="{y}" width="192" height="26" rx="8"/>'
                 f'<use class="ax-ic" href="#i-key-round" x="42" y="{y + 6}" width="14" height="14"/>'
                 + _row_t(62, y + 17, kid))
        for sa, sb, label, css in states:
            inner += (f'<g opacity="0"><animate attributeName="opacity" {window(dur, sa, sb, 0.2)}/>'
                      f'<circle class="ax-dot {css}" cx="118" cy="{y + 13}" r="3.5"/>'
                      f'<text class="ax-state {css}" x="126" y="{y + 17}">{label}</text></g>')
        if a or b < dur:
            inner = f'<g opacity="0"><animate attributeName="opacity" {window(dur, a, b, 0.4)}/>{inner}</g>'
        body += inner
    return _mini("Key rotation in Atom's JWKS: a new key becomes primary, the previous primary stays published as standby to verify older tokens, and the oldest key is retired.", body)


def safe_sandbox() -> str:
    """A rule script runs line by line; the forbidden call is stopped at the sandbox wall."""
    dur = 6.0
    lines = ['local v = msg.payload.flow', 'if v > 40 then', '  alarm("leak", v)', 'os.execute("curl …")']
    body = ('<rect class="ax-frame" x="12" y="12" width="236" height="126" rx="14"/>'
            '<text class="ax-term" x="26" y="31">sandbox · lua</text>')
    for i, ln in enumerate(lines):
        y = 50 + i * 22
        a = 0.6 + i * 0.9
        bad = i == 3
        body += (f'<rect class="{"ax-hl-bad" if bad else "ax-hl"}" x="22" y="{y - 13}" width="216" height="19" rx="5" opacity="0">'
                 f'<animate attributeName="opacity" {window(dur, a, a + (2.2 if bad else 0.8), 0.1)}/></rect>')
        body += _row_t(30, y, ln, "ax-code" + (" is-bad" if bad else ""))
        mark = "✕ blocked" if bad else "✓"
        body += (f'<text class="ax-state {"is-bad" if bad else ""}" x="232" y="{y}" text-anchor="end" opacity="0">{mark}'
                 f'<animate attributeName="opacity" {window(dur, a + 0.3, dur - 0.3, 0.15)}/></text>')
    return _mini("A Lua rule runs inside the sandbox: reading the payload and raising an alarm work, a call to run a system command is blocked.", body)


def safe_trust() -> str:
    """A client tries to forge the sender; the broker strips it and stamps the verified identity."""
    dur = 7.0
    body = ('<rect class="ax-node-bg" x="22" y="14" width="216" height="122" rx="14"/>'
            '<text class="ax-term" x="38" y="37">publish · channel/zone-7</text>'
            + _row_t(38, 60, '{"flow": 41.2}', "ax-code"))
    body += (f'<g opacity="0"><animate attributeName="opacity" {window(dur, 0.3, 2.6, 0.2)}/>'
             f'<rect class="ax-hl-bad" x="32" y="70" width="196" height="20" rx="5"/>'
             f'<text class="ax-code is-bad" x="38" y="84">_flux.client_id=admin</text>'
             f'<line class="ax-strike" x1="36" y1="80" x2="172" y2="80" opacity="0"><animate attributeName="opacity" {window(dur, 1.4, 2.6, 0.1)}/></line>'
             f'<text class="ax-state is-bad" x="224" y="84" text-anchor="end">stripped</text></g>')
    for i, (k, v) in enumerate([("client_id", "meter-114"), ("protocol", "mqtt")]):
        y = 74 + i * 26
        a = 2.9 + i * 0.5
        body += (f'<g opacity="0"><animate attributeName="opacity" {window(dur, a, dur - 0.3, 0.2)}/>'
                 f'<rect class="ax-chip is-on" x="32" y="{y - 4}" width="196" height="22" rx="6"/>'
                 f'<use class="ax-ic" href="#i-badge-check" x="38" y="{y}" width="13" height="13"/>'
                 f'<text class="ax-chip-t" x="56" y="{y + 11}">{k} = {v}</text></g>')
    return _mini("A message arrives with a forged reserved property. The broker strips it and records the verified client and protocol instead.", body)


def safe_audit() -> str:
    """Audit entries append one by one."""
    dur = 8.0
    rows = [("09:41", "alice", "role.assign"), ("09:42", "admin", "member.remove"), ("09:43", "ci-bot", "token.create"),
            ("09:44", "atom", "key.rotate"), ("09:45", "alice", "policy.update")]
    body = ('<rect class="ax-node-bg" x="22" y="12" width="216" height="126" rx="14"/>'
            '<text class="ax-term" x="38" y="34">audit · northbank-water</text>')
    for i, (tm, who, act) in enumerate(rows):
        y = 54 + i * 18
        a = 0.4 + i * 1.1
        body += (f'<g opacity="0"><animate attributeName="opacity" {window(dur, a, dur - 0.3, 0.2)}/>'
                 f'<rect class="ax-hl" x="30" y="{y - 12}" width="200" height="16" rx="4" opacity="0">'
                 f'<animate attributeName="opacity" {window(dur, a, a + 0.9, 0.1)}/></rect>'
                 f'<text class="ax-code" x="38" y="{y}"><tspan class="is-dim">{tm}</tspan>  {who}  <tspan class="is-acc">{act}</tspan></text></g>')
    return _mini("An audit trail recording who changed what: role assignments, membership, tokens, key rotation and policy updates.", body)


def safe_rate() -> str:
    """Traffic hits a limit: most passes, the excess from one noisy client is turned away."""
    dur = 3.0
    gx = 150
    body = (f'<rect class="ax-gate" x="{gx - 3}" y="22" width="6" height="106" rx="3"/>'
            f'<text class="ax-term" x="{gx}" y="16" text-anchor="middle">limit · per client</text>'
            '<circle class="ax-client" cx="28" cy="48" r="8"/><circle class="ax-client" cx="28" cy="102" r="8"/>'
            '<text class="ax-count" x="20" y="142">noisy</text><text class="ax-count" x="20" y="30">normal</text>'
            '<rect class="ax-node-bg" x="196" y="50" width="52" height="50" rx="12"/>'
            '<use class="ax-ic" href="#i-network" x="212" y="66" width="20" height="20"/>')
    for i in range(3):  # normal client: always through
        body += (f'<circle class="ax-pulse" r="3.4"><animateMotion dur="{dur}s" begin="{i:.2f}s" repeatCount="indefinite" '
                 f'path="M36,48 C90,48 120,70 196,72"/></circle>')
    for i in range(6):  # noisy client: every other one rejected
        ok = i % 3 == 0
        path = "M36,102 C90,102 120,80 196,78" if ok else f"M36,102 L{gx - 7},102 Q{gx - 12},106 {gx - 14},138"
        body += (f'<circle class="ax-pulse{"" if ok else " is-bad"}" r="3.4"><animateMotion dur="{dur / 2}s" begin="{i * 0.25:.2f}s" '
                 f'repeatCount="indefinite" path="{path}"/></circle>')
    return _mini("Messages from a normal client pass the rate limit; most messages from a noisy client are turned away.", body)


def safe_own() -> str:
    """Everything runs inside your boundary: platform, database and certificate authority."""
    dur = 4.0
    blocks = [(56, "magistrala", "layout-dashboard"), (130, "postgres", "database"), (204, "your CA", "file-key")]
    s = 40  # block size
    body = ('<rect class="ax-frame is-ink" x="16" y="22" width="228" height="114" rx="16"/>'
            '<rect class="ax-label-bg" x="28" y="14" width="156" height="18" rx="5"/>'
            '<text class="ax-term" x="38" y="27">your infrastructure</text>')
    for i in range(2):
        x1, x2 = blocks[i][0] + s / 2, blocks[i + 1][0] - s / 2
        pid = f"axo{i}"
        body += f'<path id="{pid}" class="ax-wire-s" d="M{x1},74 L{x2},74"/>'
        body += (f'<circle class="ax-pulse" r="3"><animateMotion dur="{dur / 2}s" begin="{i * 0.5}s" repeatCount="indefinite">'
                 f'<mpath href="#{pid}"/></animateMotion></circle>')
    for x, name, ic in blocks:
        body += (f'<rect class="ax-node-bg" x="{x - s / 2}" y="54" width="{s}" height="{s}" rx="10"/>'
                 f'<use class="ax-ic" href="#i-{ic}" x="{x - 9}" y="65" width="18" height="18"/>'
                 f'<text class="ax-count" x="{x}" y="114" text-anchor="middle" font-size="10.5">{name}</text>')
    return _mini("Magistrala, its database and your own certificate authority all run inside your infrastructure.", body)

def observe() -> str:
    """One message traced end to end, with a live metric and the event stream beside it."""
    W, H, dur = 560, 420, 10.0
    x0, x1 = 232, 520          # timeline
    s0, s1 = 0.6, 4.2          # cursor sweep (seconds)
    out = [f'<svg class="ax ax-obs" viewBox="0 0 {W} {H}" role="img" aria-label="A trace of one message: FluxMQ receives the publish, '
           'fluxmq-auth authorizes it, the rules engine and the TimescaleDB writer handle it in parallel, and the alarms service raises an alarm. '
           'Below, a live message-rate metric and a stream of platform events.">']
    # ---- trace card
    out.append('<rect class="ax-node-bg" x="10" y="10" width="540" height="226" rx="16"/>')
    out.append('<text class="ax-term" x="30" y="38">trace · publish meter-114 → channel/zone-7</text>')
    out.append('<rect class="ax-chip is-on" x="420" y="24" width="112" height="20" rx="10"/>'
               '<text class="ax-chip-t" x="476" y="38" text-anchor="middle">OpenTelemetry</text>')
    for k in range(5):
        gx = x0 + (x1 - x0) * k / 4
        out.append(f'<line class="ax-grid" x1="{gx}" y1="58" x2="{gx}" y2="220"/>')
    spans = [("fluxmq", "publish", 0.0, 1.0, "is-root"), ("fluxmq-auth", "authorize", 0.03, 0.2, ""),
             ("rules_engine", "handle", 0.24, 0.62, ""), ("timescaledb-writer", "store", 0.24, 0.8, ""),
             ("alarms", "create", 0.66, 0.94, "is-warn")]
    def at(f: float) -> float:
        return s0 + (s1 - s0) * f
    for i, (svc, op, a, b, css) in enumerate(spans):
        y = 72 + i * 30
        indent = 0 if i == 0 else 12
        ta, tb = at(a), at(b)
        w = (x1 - x0) * (b - a)
        kt = lambda s: f"{min(max(s / dur, 0), 1):.4f}"
        out.append(f'<g opacity="0"><animate attributeName="opacity" {window(dur, ta, dur - 0.4, 0.15)}/>'
                   f'<text class="ax-code" x="{30 + indent}" y="{y + 4}"><tspan class="is-acc">{svc}</tspan> <tspan class="is-dim">· {op}</tspan></text>'
                   f'<rect class="ax-bar {css}" x="{x0 + (x1 - x0) * a:.1f}" y="{y - 8}" height="16" rx="4" width="0">'
                   f'<animate attributeName="width" values="0;0;{w:.1f};{w:.1f}" keyTimes="0;{kt(ta)};{kt(tb)};1" dur="{dur}s" repeatCount="indefinite"/></rect></g>')
    # sweeping cursor
    out.append(f'<g opacity="0"><animate attributeName="opacity" {window(dur, s0, s1 + 0.3, 0.1)}/>'
               f'<line class="ax-cursor" x1="0" y1="58" x2="0" y2="222"/>'
               f'<animateTransform attributeName="transform" type="translate" values="{x0},0;{x0},0;{x1},0;{x1},0" '
               f'keyTimes="0;{s0 / dur:.4f};{s1 / dur:.4f};1" dur="{dur}s" repeatCount="indefinite"/></g>')
    # ---- metrics tile
    out.append('<rect class="ax-node-bg" x="10" y="250" width="262" height="160" rx="16"/>'
               '<text class="ax-term" x="28" y="276">GET /metrics</text>'
               '<text class="ax-code" x="28" y="296"><tspan class="is-dim">mqtt.messages.received.total</tspan></text>')
    pts = [(28, 372), (52, 360), (76, 366), (100, 344), (124, 352), (148, 330), (172, 338), (196, 316), (220, 324), (252, 306)]
    d = "M" + " L".join(f"{x},{y}" for x, y in pts)
    out.append(f'<line class="ax-grid" x1="28" y1="390" x2="254" y2="390"/>'
               f'<path class="ax-spark-fill" d="{d} L252,390 L28,390 Z" opacity="0"><animate attributeName="opacity" {window(dur, 4.3, dur - 0.2, 0.5)}/></path>'
               f'<path class="ax-spark" d="{d}" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1">'
               f'<animate attributeName="stroke-dashoffset" values="1;0;0" keyTimes="0;0.45;1" dur="{dur}s" repeatCount="indefinite"/></path>'
               f'<circle class="ax-pulse" cx="252" cy="306" r="4" opacity="0"><animate attributeName="opacity" {window(dur, 4.4, dur - 0.2, 0.2)}/></circle>')
    # ---- event stream tile
    out.append('<rect class="ax-node-bg" x="288" y="250" width="262" height="160" rx="16"/>'
               '<text class="ax-term" x="306" y="276">events · audit</text>')
    ev = [("alice", "role.update"), ("ops", "group.update"), ("ci-bot", "rule.update"), ("alice", "rule.enable")]
    for i, (who, what) in enumerate(ev):
        y = 304 + i * 24
        a = 1.0 + i * 1.7
        out.append(f'<g opacity="0"><animate attributeName="opacity" {window(dur, a, dur - 0.3, 0.2)}/>'
                   f'<rect class="ax-hl" x="298" y="{y - 14}" width="242" height="20" rx="5" opacity="0">'
                   f'<animate attributeName="opacity" {window(dur, a, a + 1.0, 0.1)}/></rect>'
                   f'<circle class="ax-dot" cx="310" cy="{y - 4}" r="3"/>'
                   f'<text class="ax-code" x="322" y="{y}">{who}  <tspan class="is-acc">{what}</tspan></text></g>')
    out.append('</svg>')
    return "\n".join(out)


def glue() -> str:
    """Separate tools, each with its own security, held together by glue code; then one platform with one access model."""
    W, H, dur = 480, 330, 10.0
    a0, a1 = 0.0, 4.8      # the glued tools
    b0, b1 = 5.2, 9.8      # one platform
    out = [f'<svg class="ax ax-glue" viewBox="0 0 {W} {H}" role="img" aria-label="Four separate tools, a broker, a database, a rules service '
           'and a dashboard tool, each with its own security model and joined by glue code; then one platform with a single access model.">']
    boxes = [(30, 30, "MQTT broker", "network"), (290, 30, "database", "database"),
             (30, 188, "rules service", "workflow"), (290, 188, "dashboard tool", "layout-dashboard")]
    bw, bh = 160, 70
    g = f'<g opacity="0"><animate attributeName="opacity" {window(dur, a0, a1, 0.5)}/>'
    wires = [((190, 65), (290, 65)), ((110, 100), (110, 188)), ((370, 100), (370, 188)), ((190, 223), (290, 223)), ((190, 100), (290, 188))]
    for i, ((x1, y1), (x2, y2)) in enumerate(wires):
        g += f'<path class="ax-glue-w" d="M{x1},{y1} L{x2},{y2}"><animate attributeName="stroke-dashoffset" values="0;-24" dur="1.2s" repeatCount="indefinite"/></path>'
    for i, (lx, ly, lab) in enumerate([(240, 58, "sync.sh"), (110, 146, "glue.py"), (370, 146, "cron"), (240, 216, "webhook")]):
        g += (f'<rect class="ax-glue-t" x="{lx - 30}" y="{ly - 10}" width="60" height="18" rx="9"/>'
              f'<text class="ax-chip-t" x="{lx}" y="{ly + 3}" text-anchor="middle">{lab}</text>')
    for k, (x, y, lab, ic) in enumerate(boxes):
        g += (f'<rect class="ax-node-bg" x="{x}" y="{y}" width="{bw}" height="{bh}" rx="12"/>'
              f'<use class="ax-ic" href="#i-{ic}" x="{x + 16}" y="{y + 25}" width="20" height="20"/>'
              f'<text class="ax-node-name" x="{x + 46}" y="{y + 40}">{lab}</text>'
              f'<g class="ax-lock-{k % 4}"><rect class="ax-lock-bg" x="{x + bw - 30}" y="{y - 10}" width="24" height="24" rx="7"/>'
              f'<use class="ax-ic-lock" href="#i-lock" x="{x + bw - 25}" y="{y - 5}" width="14" height="14"/></g>')
    g += '<text class="ax-cap" x="240" y="312" text-anchor="middle">four tools · four security models · glue in between</text></g>'
    out.append(g)
    # one platform
    cx, cy, cw, ch = 70, 70, 340, 190
    p = f'<g opacity="0"><animate attributeName="opacity" {window(dur, b0, b1, 0.5)}/>'
    p += (f'<rect class="ax-core" x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="18"/>'
          f'<text class="ax-gl-t" x="{cx + 26}" y="{cy + 42}">Magistrala</text>'
          f'<text class="ax-gl-s" x="{cx + 26}" y="{cy + 62}">one model for devices, people and data</text>')
    for k, (lab, ic) in enumerate([("messaging", "network"), ("storage", "database"), ("rules", "workflow"), ("dashboards", "layout-dashboard")]):
        x = cx + 26 + (k % 2) * 150
        y = cy + 84 + (k // 2) * 44
        p += (f'<g opacity="0"><animate attributeName="opacity" {window(dur, b0 + 0.3 + k * 0.25, b1, 0.3)}/>'
              f'<rect class="ax-core-chip" x="{x}" y="{y}" width="138" height="34" rx="9"/>'
              f'<use class="ax-core-ic" href="#i-{ic}" x="{x + 12}" y="{y + 9}" width="16" height="16"/>'
              f'<text class="ax-core-ct" x="{x + 36}" y="{y + 22}">{lab}</text></g>')
    p += (f'<g opacity="0"><animate attributeName="opacity" {window(dur, b0 + 1.4, b1, 0.3)}/>'
          f'<rect class="ax-shield-bg" x="{cx + cw - 52}" y="{cy + 20}" width="34" height="34" rx="10"/>'
          f'<use class="ax-shield" href="#i-shield-check" x="{cx + cw - 44}" y="{cy + 28}" width="18" height="18"/></g>')
    p += '<text class="ax-cap" x="240" y="312" text-anchor="middle">one platform · one access check for everything</text></g>'
    out.append(p)
    out.append('</svg>')
    return "\n".join(out)


def pillar_connect() -> str:
    """Five protocols, one channel: the same credentials and topic for all of them."""
    protos = ["MQTT", "CoAP", "HTTP", "WebSocket", "AMQP"]
    body = ('<rect class="ax-node-bg" x="168" y="46" width="80" height="58" rx="12"/>'
            '<use class="ax-ic" href="#i-messages-square" x="178" y="66" width="16" height="16"/>'
            '<text class="ax-term" x="200" y="80">zone-7</text>'
            '<text class="ax-count" x="208" y="38" text-anchor="middle">channel</text>')
    for i, pr in enumerate(protos):
        y = 18 + i * 25
        body += (f'<rect class="ax-chip" x="12" y="{y}" width="76" height="19" rx="9.5"/>'
                 f'<text class="ax-chip-t" x="50" y="{y + 13}" text-anchor="middle">{pr}</text>'
                 f'<path id="pc{i}" class="ax-wire-s" d="M88,{y + 9.5} C128,{y + 9.5} 130,75 168,75"/>'
                 f'<circle class="ax-pulse" r="3" opacity="0"><set attributeName="opacity" to="1" begin="{i * 0.45:.2f}s"/>'
                 f'<animateMotion dur="2.25s" begin="{i * 0.45:.2f}s" repeatCount="indefinite"><mpath href="#pc{i}"/></animateMotion></circle>')
    return _mini("MQTT, CoAP, HTTP, WebSocket and AMQP clients all publish to the same channel with the same credentials.", body)


def pillar_access() -> str:
    """Atom checks each request in turn; most are allowed, one is denied."""
    dur = 7.5
    reqs = [("alice", "read", "meter-114", True), ("ops-bot", "publish", "zone-7", True),
            ("guest", "delete", "meter-114", False), ("alice", "update", "rule-12", True)]
    body = ('<rect class="ax-node-bg" x="14" y="12" width="232" height="126" rx="14"/>'
            '<use class="ax-ic" href="#i-shield-check" x="28" y="22" width="15" height="15"/>'
            '<text class="ax-term" x="48" y="34">atom · every request</text>')
    for i, (who, act, obj, ok) in enumerate(reqs):
        y = 58 + i * 21
        a = 0.6 + i * 1.6
        state = "allow" if ok else "deny"
        body += (f'<rect class="{"ax-hl" if ok else "ax-hl-bad"}" x="22" y="{y - 13}" width="216" height="19" rx="5" opacity="0">'
                 f'<animate attributeName="opacity" {window(dur, a, a + 1.2, 0.15)}/></rect>'
                 f'<text class="ax-code" x="30" y="{y}">{who} <tspan class="is-dim">{act}</tspan> {obj}</text>'
                 f'<g opacity="0"><animate attributeName="opacity" {window(dur, a + 0.45, dur - 0.2, 0.15)}/>'
                 f'<circle class="ax-dot{"" if ok else " is-bad"}" cx="196" cy="{y - 4}" r="3"/>'
                 f'<text class="ax-state{"" if ok else " is-bad"}" x="204" y="{y}">{state}</text></g>')
    return _mini("Atom checks every request in turn: reads, publishes and updates are allowed, a guest deleting a device is denied.", body)


def pillar_own() -> str:
    """The same platform and your data move between on-prem, cloud and edge."""
    dur = 9.0
    spots = [(48, "on-prem", "server"), (130, "cloud", "globe"), (212, "edge", "cpu")]
    body = ''
    for x, lab, ic in spots:
        body += (f'<rect class="ax-frame" x="{x - 36}" y="14" width="72" height="122" rx="12"/>'
                 f'<use class="ax-ic" href="#i-{ic}" x="{x - 8}" y="24" width="16" height="16"/>'
                 f'<text class="ax-count" x="{x}" y="56" text-anchor="middle">{lab}</text>')
    xs = [s[0] - 48 for s in spots]
    vals = ";".join(f"{x},0;{x},0" for x in xs) + f";{xs[0]},0"
    n = len(xs)
    kts = []
    for i in range(n):
        kts += [i / n, (i + 0.8) / n]
    kts.append(1)
    kt = ";".join(f"{k:.3f}" for k in kts)
    body += (f'<g><animateTransform attributeName="transform" type="translate" values="{vals}" keyTimes="{kt}" dur="{dur}s" repeatCount="indefinite"/>'
             '<rect class="ax-core" x="18" y="68" width="60" height="26" rx="8"/>'
             '<text class="ax-own-t" x="48" y="85" text-anchor="middle">magistrala</text>'
             '<line class="ax-wire-s" x1="48" y1="94" x2="48" y2="104"/>'
             '<rect class="ax-node-bg" x="26" y="104" width="44" height="24" rx="7"/>'
             '<use class="ax-ic" href="#i-database" x="40" y="109" width="14" height="14"/></g>')
    return _mini("The same Magistrala and your database run on-premises, in your cloud or at the edge.", body)


GENERATORS = {"atom-hub": atom_hub, "pillar-connect": pillar_connect, "pillar-access": pillar_access, "pillar-own": pillar_own, "glue": glue, "observe": observe, "cluster": cluster, "deploy-compose": deploy_compose,
              "deploy-k8s": deploy_k8s, "deploy-edge": deploy_edge, "deploy-hybrid": deploy_hybrid,
              "safe-keys": safe_keys, "safe-sandbox": safe_sandbox, "safe-trust": safe_trust,
              "safe-audit": safe_audit, "safe-rate": safe_rate, "safe-own": safe_own}


def render(name: str) -> str:
    return GENERATORS[name]()
