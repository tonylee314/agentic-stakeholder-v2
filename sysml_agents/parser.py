"""Tolerant parser for the SysML v2 textual notation.

There is no maintained pure-Python SysML v2 parser, so this one covers the
constructs that carry most of a model's meaning (packages, definitions and
usages, typing/specialization, connections, flows, requirements with
satisfy/verify, constraints/calcs, actions with successions, states with
transitions, use cases) and keeps everything else as kind "other" with a
warning, so nothing is silently dropped.

The resulting ModelIndex is the ground truth the validator checks agent
output against: an agent may only cite element ids that exist here.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict

# ==========================================================================
# vocabulary
# ==========================================================================

MODIFIERS = {"abstract", "variation", "variant", "ref", "in", "out", "inout",
             "public", "private", "protected", "readonly", "derived", "end",
             "individual", "snapshot", "timeslice", "standard", "nonunique",
             "ordered", "constant"}

# longest phrases first so "part def" wins over "part"
KEYWORDS = sorted([
    "library package", "package",
    "part def", "port def", "attribute def", "item def", "connection def",
    "interface def", "flow def", "requirement def", "constraint def", "calc def",
    "action def", "state def", "use case def", "analysis def", "verification def",
    "concern def", "view def", "viewpoint def", "allocation def", "enum def",
    "occurrence def", "metadata def", "case def", "rendering def",
    "part", "port", "attribute", "item", "connection", "interface", "message",
    "requirement", "constraint", "calc", "action", "state", "use case",
    "analysis", "verification", "concern", "view", "viewpoint", "allocation",
    "enum", "occurrence", "rendering", "case",
    "subject", "actor", "stakeholder", "objective", "frame",
    "assert constraint", "assume constraint", "require constraint",
    "assert", "assume", "require",
    "exhibit state", "exhibit", "perform action", "perform",
    "include use case", "include", "extend use case", "extend",
    "event occurrence",
    "satisfy requirement", "satisfy", "verify requirement", "verify",
    "entry action", "exit action", "do action", "entry", "exit", "do",
    "transition", "succession flow", "succession", "flow", "first", "then",
    "accept", "send", "connect", "bind", "allocate", "import", "alias",
    "dependency", "comment", "doc", "return", "merge", "decide", "fork", "join",
    "if", "else", "while", "for", "loop", "metadata", "variant",
], key=len, reverse=True)

DEF_KIND = {k: k for k in KEYWORDS if k.endswith(" def")}

# normalized element kinds produced from usage keywords
USAGE_KIND = {
    "assert constraint": "constraint", "assume constraint": "constraint",
    "require constraint": "constraint", "assert": "constraint", "assume": "constraint",
    "require": "constraint", "exhibit state": "state", "exhibit": "state",
    "perform action": "action", "perform": "action", "include use case": "use case",
    "include": "use case", "extend use case": "use case", "extend": "use case",
    "event occurrence": "event", "entry action": "action", "exit action": "action",
    "do action": "action", "entry": "action", "exit": "action", "do": "action",
    "library package": "package", "succession flow": "flow", "message": "flow",
}

PILLARS = ("requirements", "structure", "behavior", "packages")

CONTROL_KIND = {"decide": "decision", "merge": "merge", "fork": "fork", "join": "join"}
# scopes in which `start` and `done` mean the standard start and done nodes of an action
ACTION_SCOPES = {"action def", "action", "use case def", "use case", "case def", "case",
                 "analysis def", "analysis", "verification def", "verification"}

REQ_KINDS = {"requirement def", "requirement", "concern def", "concern",
             "verification def", "verification", "subject", "stakeholder",
             "objective", "frame"}
BEH_KINDS = {"action def", "action", "state def", "state", "use case def",
             "use case", "actor", "transition", "succession", "message",
             "occurrence def", "occurrence", "case def", "case", "event",
             "decision", "merge", "fork", "join", "done"}
PKG_KINDS = {"package", "view def", "view", "viewpoint def", "viewpoint",
             "metadata def", "rendering def", "rendering", "comment", "alias",
             "dependency"}
FEATURE_KINDS = {"attribute", "item", "port", "constraint", "calc", "other", "flow"}

# kinds an agent is expected to explain (attributes are allowed to be cited
# but not required, or coverage would be dominated by low-level values)
KEY_KINDS = {"package", "part def", "part", "port def", "port", "item def",
             "connection def", "connection", "interface def", "interface",
             "flow def", "requirement def", "requirement", "concern def", "concern",
             "constraint def", "constraint", "calc def", "calc", "action def",
             "action", "state def", "state", "use case def", "use case", "actor",
             "verification def", "verification", "analysis def", "analysis",
             "enum def", "allocation def", "allocation", "attribute def", "stakeholder"}

IDENT = r"(?:'[^']*'|[A-Za-z_][\w]*)"
QNAME = rf"{IDENT}(?:\s*(?:::|\.)\s*{IDENT})*"


@dataclass
class Element:
    id: str
    kind: str
    name: str
    parent: str | None
    line: int
    type: str | None = None          # raw text of `: T` / `defined by T`
    supers: list = field(default_factory=list)   # raw `:>` / `specializes`
    redefines: str | None = None
    multiplicity: str | None = None
    value: str | None = None         # `= expr` / `default expr`
    direction: str | None = None     # in / out / inout
    conjugated: bool = False         # port typed by ~PortDef
    doc: str = ""
    short: str | None = None         # `<'REQ-1'>` short name
    modifiers: list = field(default_factory=list)
    pillar: str = "structure"
    children: list = field(default_factory=list)


@dataclass
class Relation:
    src: str
    dst: str
    kind: str
    line: int
    resolved: bool = True
    label: str = ""
    src_part: str | None = None      # connect/flow/bind/message: the part that owns the end (port or event) when the
    dst_part: str | None = None      # end path names it (`a.b.p` gives `a.b`); None when the end is a part itself
    effect: str = ""                 # transition: the `do` effect (`do action x` gives `x`)
    order: int = 0                   # message: position among the messages of its scope, in source order
    scope: str | None = None         # the element whose body holds the statement (for connect: the assembly)


@dataclass
class ModelIndex:
    source: str
    elements: dict
    relations: list
    warnings: list

    # ---- lookup ---------------------------------------------------------------
    def resolve_id(self, cited: str) -> str | None:
        """Map an id an agent wrote to a canonical id: exact, then unique
        qualified-suffix, then unique short name (quotes and spacing ignored)."""
        if not isinstance(cited, str):
            return None
        c = re.sub(r"\s*::\s*", "::", cited.strip().strip("`").replace("'", ""))
        c = c.replace(".", "::")
        if c in self.elements:
            return c
        if not hasattr(self, "_norm"):
            # build both tables locally, then publish: pillar threads may call this at the same time,
            # and `_norm` is the flag, so it must be set last
            norm = {k.replace("'", ""): k for k in self.elements}
            short = {}
            for k, e in self.elements.items():
                short.setdefault(e.name.replace("'", ""), []).append(k)
            self._short = short
            self._norm = norm
        if c in self._norm:
            return self._norm[c]
        tail = [k for n, k in self._norm.items() if n.endswith("::" + c)]
        if len(tail) == 1:
            return tail[0]
        short = self._short.get(c.split("::")[-1], [])
        if len(short) == 1:
            return short[0]
        if tail:                          # ambiguous suffix: prefer shallowest
            return min(tail, key=lambda k: k.count("::"))
        return None

    def pillar_ids(self, pillar: str, key_only=False) -> list[str]:
        return [k for k, e in self.elements.items() if e.pillar == pillar
                and (not key_only or e.kind in KEY_KINDS) and not e.name.startswith("<")]

    def to_dict(self) -> dict:
        return {"elements": {k: asdict(e) for k, e in self.elements.items()},
                "relations": [asdict(r) for r in self.relations],
                "warnings": self.warnings,
                "stats": self.stats()}

    def stats(self) -> dict:
        out = {p: len(self.pillar_ids(p)) for p in PILLARS}
        out["elements"] = len(self.elements)
        out["relations"] = len(self.relations)
        out["unresolved"] = sum(1 for r in self.relations if not r.resolved
                                and r.kind != "import"
                                and not (r.kind == "typed_by" and _is_library_type(r.dst)))
        return out


# ==========================================================================
# scanner: split the text into header/statement chunks with brace depth
# ==========================================================================

def _scan(text: str):
    """Yield ("open", header, line) / ("stmt", text, line) / ("close", "", line)
    / ("doc", body, line) / ("comment", body, line). Strings and comments are respected."""
    i, n, line = 0, len(text), 1
    buf, buf_line = [], 1
    while i < n:
        ch = text[i]
        if ch == "\n":
            line += 1
        if text.startswith("//", i):                     # line comment
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        if text.startswith("/*", i):                     # block comment / doc body
            j = text.find("*/", i + 2)
            j = n if j < 0 else j
            body = text[i + 2:j]
            head = "".join(buf).strip()
            if head == "":                               # a bare block comment is a comment, not the owner's doc
                yield ("comment", _clean_doc(body), line)
            elif re.fullmatch(r"doc(\s+\S+)?(\s+about\s+.*)?", head, re.S):
                yield ("doc", _clean_doc(body), buf_line)
                buf = []
            elif re.fullmatch(r"comment(\s+\S+)?(\s+about\s+.*)?", head, re.S):
                yield ("comment", _clean_doc(body), buf_line)
                buf = []
            line += body.count("\n")
            i = j + 2
            continue
        if ch in "'\"":                                  # quoted name / string
            j = text.find(ch, i + 1)
            j = n if j < 0 else j
            if not "".join(buf).strip():
                buf_line = line
            buf.append(text[i:j + 1])
            line += text[i:j + 1].count("\n")
            i = j + 1
            continue
        if ch in "{;}":
            chunk = " ".join("".join(buf).split())
            if ch == "{":
                yield ("open", chunk, buf_line)
            elif ch == ";":
                if chunk:
                    yield ("stmt", chunk, buf_line)
            else:
                if chunk:
                    yield ("stmt", chunk, buf_line)
                yield ("close", "", line)
            buf, buf_line = [], line
            i += 1
            continue
        if not "".join(buf).strip() and not ch.isspace():
            buf_line = line
        buf.append(ch)
        i += 1


def _clean_doc(body: str) -> str:
    lines = [re.sub(r"^\s*\*\s?", "", l).strip() for l in body.splitlines()]
    return " ".join(l for l in lines if l).strip()


# ==========================================================================
# declaration parsing
# ==========================================================================

def _strip_modifiers(s: str):
    mods = []
    s = re.sub(r"^(#\w+\s+)+", "", s)                    # metadata prefixes
    while True:
        m = re.match(r"(\w+)\s+(?=\S)", s)
        if not (m and m.group(1) in MODIFIERS):
            return s, mods
        mods.append(m.group(1))
        s = s[m.end():]


def _keyword_at(s: str):
    for k in KEYWORDS:
        if s == k or (s.startswith(k) and not (s[len(k)].isalnum() or s[len(k)] == "_")):
            return k
    return None


def _parse_decl(rest: str) -> dict:
    """Parse `<short> name [mult] : T :> S :>> R = v` (any part optional)."""
    d = {"name": None, "type": None, "supers": [], "redefines": None,
         "multiplicity": None, "value": None, "conjugated": False, "short": None}
    s = rest.strip()
    if re.search(r":\s*~", s):
        d["conjugated"] = True
        s = re.sub(r":\s*~", ": ", s)
    sm = re.match(r"<\s*'?([^>']*)'?\s*>\s*", s)                # short name
    if sm:
        d["short"] = sm.group(1).strip()
        s = s[sm.end():]
    m = re.match(rf"({IDENT})", s)
    if m and m.group(1) not in ("defined", "specializes", "subsets", "redefines",
                                "by", "to", "from", "of", "about", "connect"):
        d["name"] = m.group(1).strip("'")
        s = s[m.end():].strip()
    mm = re.match(r"\[([^\]]*)\]", s)
    if mm:
        d["multiplicity"] = mm.group(1).strip()
        s = s[mm.end():].strip()
    vm = re.search(r"(?:(?<![:=<>!])=(?!=)|:=|\bdefault\b)(.*)$", s)
    if vm:
        d["value"] = vm.group(1).strip().lstrip("=").strip()
        s = s[:vm.start()].strip()
    for op, val in re.findall(rf"(:>>|:>|:(?!:)|\bdefined by\b|\bspecializes\b|\bsubsets\b|\bredefines\b|\btyped by\b)\s*({QNAME}(?:\s*,\s*{QNAME})*)", s):
        vals = [v.strip() for v in val.split(",")]
        if op in (":", "defined by", "typed by"):
            d["type"] = vals[0]
        elif op in (":>>", "redefines"):
            d["redefines"] = vals[0]
            if not d["name"]:
                d["name"] = vals[0].split("::")[-1].split(".")[-1].strip("'")
        else:
            d["supers"].extend(vals)
        mm = re.search(r"\[([^\]]*)\]", s)
        if mm and not d["multiplicity"]:
            d["multiplicity"] = mm.group(1).strip()
    return d


class _Builder:
    def __init__(self, source: str):
        self.source = source
        self.elements: dict[str, Element] = {}
        self.raw_rel: list[tuple] = []           # (src_id, raw_dst, kind, line, scope_id, label)
        self.warnings: list[str] = []
        self.stack: list[str | None] = [None]    # element ids (None = anonymous scope)
        self.anon = 0
        self.last_in_scope: dict = {}            # scope -> last action/state id (for `then`)
        self.last_decision: dict = {}            # scope -> last decision node (target of `if g then x;`)
        self.msg_count: dict = {}                # scope -> messages seen so far (their order)
        self.ncomment = 0

    # -- helpers -------------------------------------------------------------
    @property
    def scope(self):
        for s in reversed(self.stack):
            if s is not None:
                return s
        return None

    def _add(self, kind, name, line, decl=None, mods=None, anonymous_label=None):
        parent = self.scope
        if not name:
            self.anon += 1
            name = f"<{anonymous_label or kind}#{self.anon}>"
        base = f"{parent}::{name}" if parent else name
        eid, k = base, 2
        while eid in self.elements:
            eid, k = f"{base}~{k}", k + 1
        e = Element(id=eid, kind=kind, name=name, parent=parent, line=line,
                    modifiers=mods or [])
        if decl:
            e.type, e.supers, e.redefines = decl["type"], decl["supers"], decl["redefines"]
            e.multiplicity, e.value = decl["multiplicity"], decl["value"]
            e.conjugated = decl.get("conjugated", False)
            e.short = decl.get("short")
        e.direction = next((m for m in (mods or []) if m in ("in", "out", "inout")), None)
        e.pillar = self._pillar(kind, parent)
        self.elements[eid] = e
        if parent:
            self.elements[parent].children.append(eid)
        if e.type:
            self.raw_rel.append((eid, e.type, "typed_by", line, parent, ""))
        for s in e.supers:
            self.raw_rel.append((eid, s, "specializes" if kind.endswith("def") else "subsets",
                                 line, parent, ""))
        if e.redefines:
            self.raw_rel.append((eid, e.redefines, "redefines", line, parent, ""))
        return eid

    def _pillar(self, kind, parent):
        if kind == "subject" and parent and self.elements[parent].pillar == "behavior":
            return "behavior"
        if kind in REQ_KINDS:
            return "requirements"
        if kind in BEH_KINDS:
            return "behavior"
        if kind in PKG_KINDS:
            return "packages"
        if kind in FEATURE_KINDS and parent:
            pp = self.elements[parent].pillar
            if pp in ("requirements", "behavior"):
                return pp
        return "structure"

    def add_comment(self, text, line):
        """A block comment that is not a `doc`: kept as its own element, never as the owner's doc."""
        self.ncomment += 1
        eid = self._add("comment", f"<comment#{self.ncomment}>", line)
        self.elements[eid].doc = text
        return eid

    def rel(self, src, raw, kind, line, label=""):
        if src and raw:
            self.raw_rel.append((src, raw.strip(), kind, line, self.scope, label))

    # -- statements ------------------------------------------------------------
    def handle(self, text: str, line: int, opens: bool):
        s, mods = _strip_modifiers(text)
        kw = _keyword_at(s)
        if kw is None:
            # `:>> mass = 5`, `ref x : T`, bare `x : T` features
            if s.startswith((":>>", ":>", ":")) or re.match(rf"{IDENT}\s*(\[|:)", s):
                d = _parse_decl(s)
                kind = "attribute" if self.scope and self.elements[self.scope].kind != "package" else "other"
                return self._add(kind, d["name"], line, d, mods)
            if opens or s:
                if not re.match(r"^[\w\s.()+\-*/<>=!&|,'\"\[\]^%]*$", s) or opens:
                    self.warnings.append(f"line {line}: unrecognised construct kept as 'other': {s[:80]}")
                if opens:
                    return self._add("other", None, line, mods=mods, anonymous_label="block")
            return None
        rest = s[len(kw):].strip()
        sc = self.scope

        if kw == "import":
            self.rel(sc, re.sub(r"::\*+$", "", rest.split()[0] if rest else ""), "import", line)
            return None
        if kw == "alias":
            m = re.match(rf"({IDENT})\s+for\s+({QNAME})", rest)
            if m:
                eid = self._add("alias", m.group(1).strip("'"), line, mods=mods)
                self.rel(eid, m.group(2), "alias_of", line)
            return None
        if kw == "dependency":
            m = re.search(rf"from\s+({QNAME})\s+to\s+({QNAME})", rest)
            if m:
                tag = " ".join(re.findall(r"#(\w+)", text[:text.find("dependency")]))   # `#derive dependency ...`
                self.raw_rel.append((None, m.group(2), "dependency", line, sc, m.group(1), {"tag": tag}))
            return None
        if kw in ("satisfy requirement", "satisfy"):
            m = re.match(rf"({QNAME})(?:\s*:\s*{QNAME})?(?:\s+by\s+({QNAME}))?", rest)
            if m:
                who = m.group(2)
                self.raw_rel.append(("@" + who if who else sc, m.group(1), "satisfy", line, sc, ""))
            return None
        if kw in ("verify requirement", "verify"):
            m = re.match(rf"({QNAME})", rest)
            owner = sc
            while owner and "verification" not in self.elements[owner].kind \
                    and self.elements[owner].parent:
                owner = self.elements[owner].parent
            if not owner or "verification" not in self.elements[owner].kind:
                owner = sc
            if m:
                self.rel(owner, m.group(1), "verify", line)
            return None
        if kw == "allocate":
            m = re.match(rf"({QNAME})\s+to\s+({QNAME})", rest)
            if m:
                self.raw_rel.append(("@" + m.group(1), m.group(2), "allocate", line, sc, ""))
            return None
        if kw == "bind":
            m = re.match(rf"({QNAME})\s*=\s*({QNAME})", rest)
            if m:
                self.raw_rel.append(("@" + m.group(1), m.group(2), "bind", line, sc, ""))
            return None
        if kw == "connect":
            self._connect(None, rest, line)
            return None
        if kw in ("first", "succession", "then", "transition", "accept", "succession flow") \
                and not (kw == "accept" and opens):
            return self._succession(kw, rest, line, opens)
        if kw in ("flow", "message"):
            m = re.search(rf"(?:of\s+({QNAME}(?:\s*:\s*{QNAME})?)\s+)?from\s+({QNAME})\s+to\s+({QNAME})", rest) \
                or re.search(rf"(?:of\s+({QNAME})\s+)?(?:from\s+)?({QNAME})\s+to\s+({QNAME})", rest)
            name = None
            nm = re.match(rf"({IDENT})\s+(?:of|from|:)", rest)
            if nm:
                name = nm.group(1).strip("'")
            eid = self._add("flow", name, line, mods=mods, anonymous_label="flow")
            if m:
                self.raw_rel.append(("@" + m.group(2), m.group(3), "flow", line, sc,
                                     (m.group(1) or "").strip()))
                if kw == "message":      # also keep the message in source order, for a sequence diagram
                    self.msg_count[sc] = n = self.msg_count.get(sc, 0) + 1
                    self.raw_rel.append(("@" + m.group(2), m.group(3), "message", line, sc,
                                         name or (m.group(1) or "").strip(), {"order": n}))
            return eid
        if kw in ("doc", "comment"):
            return None
        if kw == "return" and rest:
            d = _parse_decl(rest)
            if d["name"]:
                return self._add("attribute", d["name"], line, d, mods + ["out"])
            return None
        if kw in ("return", "merge", "decide", "fork", "join", "if", "else", "while",
                  "for", "loop", "send", "metadata", "variant", "objective", "frame"):
            if kw in CONTROL_KIND:
                d = _parse_decl(rest)
                eid = self._add(CONTROL_KIND[kw], d["name"] or kw, line, d, mods)
                self.last_in_scope[sc] = eid
                if kw == "decide":
                    self.last_decision[sc] = eid
                return eid
            if kw in ("if", "else") and not opens and self.last_decision.get(sc):
                # `if guard then target;` and `else target;` leave the last decision node
                pat = rf"(.+?)\s+then\s+({QNAME})\s*$" if kw == "if" else rf"()({QNAME})\s*$"
                gm = re.match(pat, rest)
                if gm:
                    guard = f"[{gm.group(1).strip()}]" if kw == "if" else "[else]"
                    self.raw_rel.append((self.last_decision[sc], gm.group(2), "succession", line, sc, guard))
                return None
            if kw == "objective":
                return self._add("objective", _parse_decl(rest)["name"] or "objective", line)
            if opens:
                return self._add("other", None, line, anonymous_label=kw)
            return None

        kind = DEF_KIND.get(kw) or USAGE_KIND.get(kw, kw)
        conn_m = re.search(r"\bconnect\b(.*)$", rest)
        decl_text = rest[:conn_m.start()] if conn_m else rest
        if kw in ("entry", "exit", "do", "entry action", "exit action", "do action") \
                and not decl_text.strip():
            if kw == "entry" and not opens:
                return None          # bare `entry;` marks the initial pseudo-state
            decl_text = kw.split()[0]
        d = _parse_decl(decl_text)
        if kw in ("perform action", "perform", "exhibit state", "exhibit",
                  "include use case", "include", "extend use case", "extend") and d["name"] and not d["type"]:
            # `perform x.y;` references an existing action
            self.rel(sc, decl_text.split()[0] if decl_text else d["name"],
                     {"perform": "performs", "perform action": "performs",
                      "exhibit": "exhibits", "exhibit state": "exhibits",
                      "extend": "extends", "extend use case": "extends"}.get(kw, "includes"), line)
            if "." in decl_text.split()[0] or "::" in decl_text.split()[0]:
                return None
        if kw.startswith(("entry", "exit", "do")):
            mods = mods + [kw.split()[0]]               # a state's entry / do / exit action keeps which one it is
        eid = self._add(kind, d["name"], line, d, mods)
        if kind in ("action", "state") and not kw.startswith(("entry", "exit", "do")):
            self.last_in_scope[sc] = eid
        if conn_m:
            self._connect(eid, conn_m.group(1), line)
        if kw in ("subject", "actor", "stakeholder") and d["type"]:
            self.rel(sc, d["type"], kw, line)
        return eid

    def _connect(self, eid, rest, line):
        m = re.match(rf"\s*(?:\(\s*)?({QNAME})\s*(?:to|,)\s*({QNAME})", rest)
        if m:
            label = self.elements[eid].name if eid else ""
            self.raw_rel.append(("@" + m.group(1), m.group(2), "connect", line, self.scope, label))
        else:
            self.warnings.append(f"line {line}: could not read connect ends: {rest[:60]}")

    def _marker(self, sc, name, line):
        """`start` and `done` inside an action: one node of each per scope, made when first named.
        Returns its id, or None when `name` is something else (or the scope is not an action)."""
        if not sc or name not in ("start", "done") or self.elements[sc].kind not in ACTION_SCOPES:
            return None
        if f"{sc}::{name}" in self.elements:         # an action the model really calls `start` or `done`
            return None
        mid = f"{sc}::<{name}>"
        if mid not in self.elements:
            self.elements[mid] = Element(mid, name, f"<{name}>", sc, line, pillar="behavior")
        return mid

    def _advance(self, sc, src, new):
        """After `then x`, the next `then` starts at x. After a fork it still starts at the fork, so each
        branch leaves the fork."""
        if src in self.elements and self.elements[src].kind == "fork" \
                and self.elements.get(new, Element("", "", "", None, 0)).kind not in ("join", "merge"):
            return
        self.last_in_scope[sc] = new

    def _succession(self, kw, rest, line, opens):
        sc = self.scope
        name = None
        if kw in ("transition", "succession"):
            nm = re.match(rf"({IDENT})\s+(?=first|accept|if|do|then)", rest)
            if nm:
                name = nm.group(1).strip("'")
                rest = rest[nm.end():]
            if rest.startswith("first"):
                rest = rest[5:].strip()
            elif kw == "transition" and not rest.startswith(("accept", "if", "do", "then")):
                pass
        if kw == "then":
            src = self.last_in_scope.get(sc)
            # `then action x { }` / `then state s;` declare and link in one go
            k2 = _keyword_at(rest)
            if k2 == "message":
                return self.handle(rest, line, opens)    # keeps the messages in source order
            if k2 in ("action", "state", "merge", "decide", "fork", "join", "accept", "send"):
                d = _parse_decl(rest[len(k2):])
                kind = CONTROL_KIND.get(k2) or ("state" if k2 == "state" else "action")
                eid = self._add(kind, d["name"] or k2, line, d)
                if src:
                    self.raw_rel.append((src, eid, "succession", line, sc, ""))
                self._advance(sc, src, eid)
                if k2 == "decide":
                    self.last_decision[sc] = eid
                return eid
            tgt = rest.split()[0] if rest else ""
            mid = self._marker(sc, tgt, line)
            if mid and tgt == "start":
                tgt = ""                                  # `then start` names the start node: nothing to link
            if src and tgt:
                self.raw_rel.append((src, mid or tgt, "succession", line, sc, ""))
            elif tgt:
                self.raw_rel.append(("@<start>", mid or tgt, "initial", line, sc, ""))
            if tgt and sc:
                self._advance(sc, src, mid or "@" + tgt)
            return None
        # forms: `A then B`, `A accept S [if g] [do e] then B`, `accept S then B`
        src = None
        m = re.match(rf"({QNAME})\s*(.*)$", rest)
        if m and not rest.startswith(("accept", "if", "do", "then")):
            src, rest = m.group(1), m.group(2)
        trig = re.search(rf"\baccept\s+((?:{IDENT}\s*:\s*)?{QNAME}(?:\s+via\s+{QNAME})?)", rest)
        guard = re.search(r"\bif\s+(.+?)(?=\s+do\b|\s+then\b|$)", rest)
        effect = re.search(r"\bdo\s+(?:action\s+)?(.+?)(?=\s+then\b|$)", rest)
        tgt = re.search(rf"\bthen\s+({QNAME})", rest)
        label = " ".join(x for x in [trig and trig.group(1), guard and f"[{guard.group(1)}]"] if x)
        src_marker = self._marker(sc, src, line) if src else None
        if src_marker:
            src = src_marker                              # `first start then x`
        if src is None:
            last = self.last_in_scope.get(sc)
            src = last if last else None
        if tgt:
            kind = "transition" if (kw in ("transition", "accept") or trig or guard
                                    or self.elements.get(sc, Element("", "", "", None, 0)).kind
                                    in ("state def", "state")) else "succession"
            s_ref = src if (src and src in self.elements) else ("@" + src.lstrip("@") if src else "@<start>")
            dst = self._marker(sc, tgt.group(1), line) or tgt.group(1)
            extra = {"effect": effect.group(1).strip()} if effect and kind == "transition" else {}
            self.raw_rel.append((s_ref, dst, kind, line, sc, label or name or "", extra))
        elif kw == "first" and src and not opens and not (trig or guard or effect):
            # `first x;` or `first start;`: the next `then` continues from here
            self.last_in_scope[sc] = src if src in self.elements else "@" + src.lstrip("@")
        else:
            self.warnings.append(f"line {line}: {kw} without a 'then' target: {rest[:60]}")
        if opens:
            return self._add("other", name, line, anonymous_label=kw)
        return None

    # -- reference resolution (second pass) -----------------------------------
    def _lookup(self, raw: str, scope: str | None):
        raw = raw.strip().replace("'", "")
        if raw.startswith("<"):
            return None
        parts = [p for p in re.split(r"\s*(?:::|\.)\s*", raw) if p]
        if not parts:
            return None
        head = parts[0]
        cand = None
        s = scope
        while True:                         # lexical: innermost scope outward
            base = f"{s}::{head}" if s else head
            hit = self._find(base)
            if hit:
                cand = hit
                break
            if s and self.elements[s].type:  # features inherited from the scope's type
                t = self._lookup(self.elements[s].type, self.elements[s].parent)
                if t:
                    hit = self._child(t, head)
                    if hit:
                        cand = hit
                        break
            if s is None:
                break
            s = self.elements[s].parent
        if cand is None:
            names = self._by_name().get(head, [])
            if len(names) == 1:
                cand = names[0]
            elif names:
                cand = min(names, key=lambda k: k.count("::"))
        for p in parts[1:]:
            if cand is None:
                return None
            cand = self._child(cand, p)
        return cand

    def _head(self, raw, scope):
        """For `a.b.c`, the element `a` resolves to (the usage the path enters)."""
        parts = [p for p in re.split(r"\s*\.\s*", raw.strip()) if p]
        return self._lookup(parts[0], scope) if len(parts) > 1 else None

    def _tables(self):
        """Quote-free id -> id and name -> ids, rebuilt only when elements were added (lookups run once
        per reference, so scanning every element each time made big files quadratic)."""
        n = len(self.elements)
        if getattr(self, "_tables_n", -1) != n:
            norm, names = {}, {}
            for k, e in self.elements.items():
                norm.setdefault(k.replace("'", ""), k)
                names.setdefault(e.name.replace("'", ""), []).append(k)
            self._norm_ids, self._name_ids, self._tables_n = norm, names, n
        return self._norm_ids, self._name_ids

    def _by_name(self):
        return self._tables()[1]

    def _find(self, qid):
        if qid in self.elements:
            return qid
        return self._tables()[0].get(qid.replace("'", ""))

    def _child(self, eid, name, depth=0):
        if depth > 6 or eid not in self.elements:
            return None
        e = self.elements[eid]
        for c in e.children:
            if self.elements[c].name.replace("'", "") == name:
                return c
        for t in ([e.type] if e.type else []) + list(e.supers):
            tid = self._lookup_shallow(t, e.parent)
            if tid and tid != eid:
                hit = self._child(tid, name, depth + 1)
                if hit:
                    return hit
        return None

    def _lookup_shallow(self, raw, scope):
        if not hasattr(self, "_shallow_guard"):
            self._shallow_guard = set()
        key = (raw, scope)
        if key in self._shallow_guard:
            return None
        self._shallow_guard.add(key)
        try:
            return self._lookup(raw, scope)
        finally:
            self._shallow_guard.discard(key)

    def _end_owner(self, raw, scope, end_id):
        """The part that owns the end of a path like `a.b.port`: the element `a.b`. None when the path has one
        segment (the end is a part itself, or a port of the enclosing part) or the end is a part."""
        parts = [p for p in re.split(r"\s*\.\s*", raw.strip()) if p]
        if len(parts) < 2 or (end_id in self.elements and self.elements[end_id].kind == "part"):
            return None
        return self._lookup(".".join(parts[:-1]), scope)

    def _lookup_redefined(self, eid, raw):
        """What `:>> x` / `redefines x` points at: a feature of the owner's type or supertypes (or of the
        owner's own supertypes), never the redefining element itself."""
        e = self.elements[eid]
        owner = self.elements.get(e.parent) if e.parent else None
        parts = [p for p in re.split(r"\s*(?:::|\.)\s*", raw.replace("'", "")) if p]
        if owner and parts:
            for t in ([owner.type] if owner.type else []) + list(owner.supers):
                tid = self._lookup_shallow(t, owner.parent)
                hit = self._child(tid, parts[0]) if tid and tid != owner.id else None
                for p in parts[1:]:
                    hit = self._child(hit, p) if hit else None
                if hit and hit != eid:
                    return hit
        hit = self._lookup(raw, e.parent)
        if hit == eid:                         # found itself: look outward from the owner's scope
            hit = self._lookup(raw, owner.parent) if owner else None
        return None if hit == eid else hit

    def finish(self) -> ModelIndex:
        rels, seen = [], set()
        for item in self.raw_rel:
            src, raw, kind, line, scope, label = item[:6]
            extra = item[6] if len(item) > 6 else {}
            if kind == "dependency":
                src, label = "@" + label, extra.get("tag", "")
            if isinstance(src, str) and src.startswith("@"):
                s_raw = src[1:]
                if s_raw == "<start>":
                    s_id = f"{scope}::<start>" if scope else "<start>"
                    if s_id not in self.elements and scope:
                        self.elements[s_id] = Element(s_id, "start", "<start>", scope, line,
                                                      pillar="behavior")
                else:
                    s_id = self._lookup(s_raw, scope)
            else:
                s_id = src
            if raw in self.elements:
                d_id = raw
            elif kind == "redefines" and src in self.elements:
                d_id = self._lookup_redefined(src, raw)
            else:
                d_id = self._lookup(raw, scope if kind not in ("typed_by", "specializes", "subsets", "redefines")
                                    else (self.elements[src].parent if src in self.elements else scope))
            ok = bool(s_id and d_id)
            r = Relation(src=s_id or (src[1:] if isinstance(src, str) else str(src)),
                         dst=d_id or raw, kind=kind, line=line, resolved=ok, label=label,
                         effect=extra.get("effect", ""), order=extra.get("order", 0), scope=scope)
            if kind in ("connect", "flow", "bind", "allocate", "message"):
                if isinstance(src, str) and src.startswith("@"):
                    r.src_part = self._end_owner(src[1:], scope, s_id)
                r.dst_part = self._end_owner(raw, scope, d_id)
            key = (r.src, r.dst, r.kind, r.label, r.order)
            if key in seen:
                continue
            seen.add(key)
            rels.append(r)
            if not ok and kind not in ("import", "typed_by", "specializes", "subsets", "redefines"):
                self.warnings.append(f"line {line}: unresolved {kind} reference '{raw}'")
            if not ok and kind == "typed_by" and not _is_library_type(raw):
                self.warnings.append(f"line {line}: type '{raw}' not defined in this file")
        return ModelIndex(self.source, self.elements, rels, self.warnings)


LIBRARY_TYPES = {"Real", "Integer", "Boolean", "String", "Natural", "Positive",
                 "Anything", "ScalarValues", "Time", "Duration"}


def _is_library_type(raw: str) -> bool:
    t = raw.split("::")[-1]
    return t in LIBRARY_TYPES or "ISQ" in raw or "SI" in raw.split("::")[0] or \
        t.endswith("Value") or t[:1].islower()


# ==========================================================================
# public entry point
# ==========================================================================

def parse_sysml(text: str) -> ModelIndex:
    b = _Builder(text)
    pending_doc = None
    for kind, chunk, line in _scan(text):
        if kind == "doc":
            target = b.scope
            if target and not b.elements[target].doc:
                b.elements[target].doc = chunk
            elif target:
                b.elements[target].doc += " " + chunk
            else:
                pending_doc = chunk
        elif kind == "comment":
            b.add_comment(chunk, line)
        elif kind == "open":
            eid = b.handle(chunk, line, opens=True)
            b.stack.append(eid)
            if eid and pending_doc:
                b.elements[eid].doc, pending_doc = pending_doc, None
        elif kind == "stmt":
            b.handle(chunk, line, opens=False)
        elif kind == "close":
            if len(b.stack) > 1:
                b.stack.pop()
            else:
                b.warnings.append(f"line {line}: unmatched '}}'")
    if len(b.stack) > 1:
        b.warnings.append("file ends with unclosed '{' blocks")
    idx = b.finish()
    if not idx.elements:
        idx.warnings.append("no SysML v2 elements found — is this a textual .sysml file?")
    return idx
