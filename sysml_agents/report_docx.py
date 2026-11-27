"""Word export of a Final Report: the report JSON becomes a .docx whitepaper (standard library only).

The page format (US Letter, Times New Roman 10 pt, title block, Virginia Tech logo header, "Page X of Y" footer, grid
tables, numbered figures with captions) and the way the OOXML package is written directly are adapted from the
nathan-whitepaper skill by its author, repository github.com/nathanconklin/skills, MIT License.

    Copyright (c) 2026 nathanconklin

    Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
    documentation files (the "Software"), to deal in the Software without restriction, including without limitation
    the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and
    to permit persons to whom the Software is furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all copies or substantial portions of
    the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO
    THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
    AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,
    TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
    SOFTWARE.

What this module leaves out compared with the skill: Markdown parsing (it reads the report JSON), code blocks, syntax
highlighting, multi-author columns, hyperlinks and the LibreOffice page count pass. The footer fields are live PAGE and
NUMPAGES fields that Word fills in when it paginates.
"""
from __future__ import annotations

import io
import os
import re
import struct
import zipfile

EMU_PER_INCH = 914400
CONTENT_WIDTH = 10080                      # twips: 12240 - 2 * 1080
MAX_FIGURE_W = 7 * EMU_PER_INCH            # 7 in, the content width
MAX_FIGURE_H = 8 * EMU_PER_INCH            # keeps a figure and its caption on one page
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
LOGO_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report_templates", "assets", "vt_logo.png")
LOGO_EMU = (1408176, 265176)               # about 1.54 in x 0.29 in
MIN_COL = 700                              # twips
MAX_WEIGHT = 80                            # characters; one very long cell does not squash the other columns

W_NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"')
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
XML_DECL = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
DOCX_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

_ILLEGAL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f￾￿]")


def _esc(text) -> str:
    t = _ILLEGAL.sub("", str(text))
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _attr(text) -> str:
    return _esc(text).replace('"', "&quot;")


# ---- fixed parts ------------------------------------------------------------------------------------------------

STYLES_XML = XML_DECL + f'<w:styles {W_NS}>' + (
    '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'
    '<w:sz w:val="22"/><w:szCs w:val="22"/><w:lang w:val="en-US" w:eastAsia="en-US" w:bidi="ar-SA"/></w:rPr></w:rPrDefault>'
    '<w:pPrDefault><w:pPr><w:spacing w:after="200" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
    '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/>'
    '<w:pPr><w:jc w:val="left"/></w:pPr>'
    '<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr></w:style>'
    '<w:style w:type="character" w:default="1" w:styleId="DefaultParagraphFont"><w:name w:val="Default Paragraph Font"/>'
    '<w:uiPriority w:val="1"/><w:semiHidden/><w:unhideWhenUsed/></w:style>'
    '<w:style w:type="table" w:default="1" w:styleId="TableNormal"><w:name w:val="Normal Table"/><w:uiPriority w:val="99"/>'
    '<w:semiHidden/><w:unhideWhenUsed/><w:tblPr><w:tblInd w:w="0" w:type="dxa"/><w:tblCellMar><w:top w:w="0" w:type="dxa"/>'
    '<w:left w:w="108" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/><w:right w:w="108" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/>'
    '<w:uiPriority w:val="10"/><w:qFormat/><w:pPr><w:jc w:val="center"/></w:pPr>'
    '<w:rPr><w:b/><w:bCs/><w:sz w:val="36"/><w:szCs w:val="36"/></w:rPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/>'
    '<w:uiPriority w:val="9"/><w:qFormat/><w:pPr><w:keepNext/><w:keepLines/><w:outlineLvl w:val="0"/></w:pPr>'
    '<w:rPr><w:b/><w:bCs/><w:sz w:val="28"/><w:szCs w:val="28"/></w:rPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/>'
    '<w:uiPriority w:val="9"/><w:unhideWhenUsed/><w:qFormat/><w:pPr><w:keepNext/><w:keepLines/><w:outlineLvl w:val="1"/></w:pPr>'
    '<w:rPr><w:b/><w:bCs/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/>'
    '<w:uiPriority w:val="9"/><w:unhideWhenUsed/><w:qFormat/><w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="200" w:after="0"/>'
    '<w:outlineLvl w:val="2"/></w:pPr><w:rPr><w:b/><w:bCs/><w:color w:val="4F81BD"/></w:rPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="BodyText"><w:name w:val="Body Text"/><w:basedOn w:val="Normal"/><w:uiPriority w:val="99"/>'
    '<w:qFormat/></w:style>'
    '<w:style w:type="paragraph" w:styleId="ListParagraph"><w:name w:val="List Paragraph"/><w:basedOn w:val="Normal"/>'
    '<w:uiPriority w:val="34"/><w:qFormat/><w:pPr><w:ind w:left="720"/><w:contextualSpacing/></w:pPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Caption"><w:name w:val="caption"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/>'
    '<w:uiPriority w:val="35"/><w:unhideWhenUsed/><w:qFormat/><w:pPr><w:keepLines/><w:jc w:val="center"/></w:pPr>'
    '<w:rPr><w:i/><w:iCs/></w:rPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Header"><w:name w:val="header"/><w:basedOn w:val="Normal"/><w:uiPriority w:val="99"/>'
    '<w:unhideWhenUsed/><w:pPr><w:tabs><w:tab w:val="center" w:pos="4680"/><w:tab w:val="right" w:pos="10080"/></w:tabs>'
    '<w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Footer"><w:name w:val="footer"/><w:basedOn w:val="Normal"/><w:uiPriority w:val="99"/>'
    '<w:unhideWhenUsed/><w:pPr><w:tabs><w:tab w:val="center" w:pos="4680"/><w:tab w:val="right" w:pos="10080"/></w:tabs>'
    '<w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr></w:style>'
    '<w:style w:type="table" w:styleId="TableGrid"><w:name w:val="Table Grid"/><w:basedOn w:val="TableNormal"/><w:uiPriority w:val="39"/>'
    '<w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr><w:tblPr><w:tblBorders>'
    '<w:top w:val="single" w:sz="4" w:space="0" w:color="auto"/><w:left w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
    '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="auto"/><w:right w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
    '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="auto"/><w:insideV w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
    '</w:tblBorders></w:tblPr></w:style>'
    '</w:styles>')

# One bullet list, one level: 0.5 in indent with a 0.25 in hanging indent (the symbol sits at 0.25 in).
NUMBERING_XML = XML_DECL + f'<w:numbering {W_NS}>' + (
    '<w:abstractNum w:abstractNumId="90"><w:multiLevelType w:val="hybridMultilevel"/>'
    '<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val=""/><w:lvlJc w:val="left"/>'
    '<w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr><w:rPr><w:rFonts w:ascii="Symbol" w:hAnsi="Symbol" w:hint="default"/></w:rPr></w:lvl>'
    '</w:abstractNum><w:num w:numId="100"><w:abstractNumId w:val="90"/></w:num></w:numbering>')

# No updateFields flag: it makes Word ask about "fields that may refer to other files" when the file opens.
SETTINGS_XML = XML_DECL + f'<w:settings {W_NS}>' + (
    '<w:zoom w:percent="100"/><w:defaultTabStop w:val="720"/><w:characterSpacingControl w:val="doNotCompress"/>'
    '<w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat>'
    '</w:settings>')

FOOTER_XML = XML_DECL + f'<w:ftr {W_NS}>' + (
    '<w:p><w:pPr><w:pStyle w:val="Footer"/><w:jc w:val="right"/></w:pPr>'
    '<w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:t xml:space="preserve">Page </w:t></w:r>'
    '<w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r>'
    '<w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
    '<w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:fldChar w:fldCharType="separate"/></w:r>'
    '<w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:t>1</w:t></w:r>'
    '<w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:fldChar w:fldCharType="end"/></w:r>'
    '<w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:t xml:space="preserve"> of </w:t></w:r>'
    '<w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r>'
    '<w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:instrText xml:space="preserve"> NUMPAGES </w:instrText></w:r>'
    '<w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:fldChar w:fldCharType="separate"/></w:r>'
    '<w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:t>1</w:t></w:r>'
    '<w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:fldChar w:fldCharType="end"/></w:r>'
    '</w:p></w:ftr>')

SECT_PR = ('<w:sectPr>'
           '<w:headerReference w:type="default" r:id="rId8"/><w:footerReference w:type="default" r:id="rId9"/>'
           '<w:headerReference w:type="first" r:id="rId10"/><w:footerReference w:type="first" r:id="rId11"/>'
           '<w:pgSz w:w="12240" w:h="15840"/>'
           '<w:pgMar w:top="1440" w:right="1080" w:bottom="1440" w:left="1080" w:header="720" w:footer="720" w:gutter="0"/>'
           '<w:cols w:space="720"/><w:titlePg/><w:docGrid w:linePitch="360"/></w:sectPr>')


def _rels(items) -> str:
    return XML_DECL + f'<Relationships xmlns="{REL_NS}">' + "".join(
        f'<Relationship Id="{i}" Type="{t}" Target="{g}"/>' for i, t, g in items) + "</Relationships>"


def _drawing(rid, cx, cy, did, name, anchor=False) -> str:
    """A picture. `anchor` gives the floating logo of the page header; otherwise an inline picture."""
    gfx = (f'<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="{A_NS}" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
           f'<a:graphic xmlns:a="{A_NS}"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
           '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
           f'<pic:nvPicPr><pic:cNvPr id="{did}" name="{_attr(name)}"/><pic:cNvPicPr/></pic:nvPicPr>'
           f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
           f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
           '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>')
    if anchor:
        return ('<w:r><w:drawing><wp:anchor distT="0" distB="0" distL="114300" distR="114300" simplePos="0" '
                'relativeHeight="251655168" behindDoc="0" locked="0" layoutInCell="1" allowOverlap="1">'
                '<wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="margin"><wp:posOffset>0</wp:posOffset></wp:positionH>'
                '<wp:positionV relativeFrom="page"><wp:posOffset>457200</wp:posOffset></wp:positionV>'
                f'<wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent l="0" t="0" r="0" b="0"/><wp:wrapNone/>'
                f'<wp:docPr id="{did}" name="{_attr(name)}"/>{gfx}</wp:anchor></w:drawing></w:r>')
    return (f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
            f'<wp:effectExtent l="0" t="0" r="0" b="0"/><wp:docPr id="{did}" name="{_attr(name)}"/>{gfx}'
            '</wp:inline></w:drawing></w:r>')


def png_size(data) -> tuple[int, int] | None:
    """(width, height) in pixels from the IHDR chunk, or None when `data` is not a readable PNG."""
    if not isinstance(data, (bytes, bytearray)) or len(data) < 33 or bytes(data[:8]) != PNG_SIGNATURE:
        return None
    if bytes(data[12:16]) != b"IHDR":
        return None
    w, h = struct.unpack(">II", bytes(data[16:24]))
    return (w, h) if w > 0 and h > 0 else None


# ---- paragraphs and tables ---------------------------------------------------------------------------------------

def _run(text, bold=False, italic=False) -> str:
    rpr = ("<w:b/><w:bCs/>" if bold else "") + ("<w:i/><w:iCs/>" if italic else "")
    return f'<w:r>{"<w:rPr>" + rpr + "</w:rPr>" if rpr else ""}<w:t xml:space="preserve">{_esc(text)}</w:t></w:r>'


def _para(runs, style=None, ppr="") -> str:
    props = (f'<w:pStyle w:val="{style}"/>' if style else "") + ppr
    return f'<w:p>{"<w:pPr>" + props + "</w:pPr>" if props else ""}{runs}</w:p>'


def _centered(text, after, italic=False, bold=False) -> str:
    return _para(_run(text, bold=bold, italic=italic) if text else "", None, f'<w:spacing w:after="{after}"/><w:jc w:val="center"/>')


def _equation(b) -> str:
    """A display equation: Office math centred on a tab stop, its number at the right margin, then the "where" list.
    Word sets letters in math runs in italics, as a paper does. An expression the reader could not parse stays as text."""
    tabs = ('<w:keepNext/>'                                      # pPr children in schema order: keepNext, tabs, spacing
            f'<w:tabs><w:tab w:val="center" w:pos="{CONTENT_WIDTH // 2}"/><w:tab w:val="right" w:pos="{CONTENT_WIDTH}"/></w:tabs>'
            '<w:spacing w:before="120" w:after="120"/>')
    text = b.get("unicode") or ""
    if text:
        math = ('<m:oMath><m:r><w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/></w:rPr>'
                f'<m:t xml:space="preserve">{_esc(text)}</m:t></m:r></m:oMath>')
    else:
        math = (f'<w:r><w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/></w:rPr>'
                f'<w:t xml:space="preserve">{_esc(b.get("source", ""))}</w:t></w:r>')
    out = [_para('<w:r><w:tab/></w:r>' + math + '<w:r><w:tab/></w:r>' + _run(f"({b.get('n')})"), None, tabs)]
    where = b.get("where") or []
    if where:
        out.append(_para(_run("where"), "BodyText", '<w:keepNext/><w:spacing w:after="40"/>'))
        for i, w in enumerate(where):
            sym = w["symbol"]
            sym_run = (_run(sym) if re.fullmatch(r"[\d.]+", sym) else _run(sym, italic=True))
            keep = "<w:keepNext/>" if i < len(where) - 1 else ""
            out.append(_para(sym_run + _run(f": {w['meaning']}"), "ListParagraph",
                             f'{keep}<w:numPr><w:ilvl w:val="0"/><w:numId w:val="100"/></w:numPr><w:spacing w:after="20"/>'))
    return "".join(out)


def _keypoints(items) -> str:
    """The "Key points" box: shaded paragraphs with one left rule, so Word joins them into one box.
    pPr children keep schema order: keepNext, numPr, pBdr, shd, spacing, ind."""
    rule = ('<w:pBdr><w:left w:val="single" w:sz="18" w:space="6" w:color="861F41"/></w:pBdr>'
            '<w:shd w:val="clear" w:color="auto" w:fill="EDEDED"/>')
    out = [_para(_run("Key points", bold=True), None,
                 '<w:keepNext/>' + rule + '<w:spacing w:before="60" w:after="40"/><w:ind w:left="170" w:right="170"/>')]
    for i, it in enumerate(items):
        last = i == len(items) - 1
        out.append(_para(_run(it), "ListParagraph",
                         ('' if last else '<w:keepNext/>') + '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="100"/></w:numPr>'
                         + rule + f'<w:spacing w:after="{"160" if last else "20"}"/>'
                         + '<w:ind w:left="530" w:right="170" w:hanging="360"/>'))
    return "".join(out)


def _widths(columns, rows) -> list[int]:
    n = len(columns)
    weights = [max(4, min(MAX_WEIGHT, max([len(str(columns[c]))] + [len(str(r[c])) for r in rows if c < len(r)])))
               for c in range(n)]
    total = sum(weights)
    widths = [max(MIN_COL, int(CONTENT_WIDTH * w / total)) for w in weights]
    widths[widths.index(max(widths))] += CONTENT_WIDTH - sum(widths)
    return widths


def _table(columns, rows) -> str:
    n = len(columns)
    widths = _widths(columns, rows)

    def row(cells, header=False):
        tcs = []
        for c in range(n):
            text = cells[c] if c < len(cells) else ""
            shd = '<w:shd w:val="clear" w:color="auto" w:fill="EDEDED"/>' if header else ""
            tcs.append(f'<w:tc><w:tcPr><w:tcW w:w="{widths[c]}" w:type="dxa"/>{shd}</w:tcPr>'
                       f'<w:p><w:pPr><w:spacing w:after="60" w:line="240" w:lineRule="auto"/></w:pPr>'
                       f'{_run(text, bold=header) if str(text) else ""}</w:p></w:tc>')
        trpr = "<w:trPr><w:cantSplit/>" + ("<w:tblHeader/>" if header else "") + "</w:trPr>"
        return f'<w:tr>{trpr}{"".join(tcs)}</w:tr>'

    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    return ('<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/>'
            f'<w:tblW w:w="{CONTENT_WIDTH}" w:type="dxa"/><w:tblLayout w:type="fixed"/>'
            '<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/>'
            f'</w:tblPr><w:tblGrid>{grid}</w:tblGrid>{row(columns, True)}{"".join(row(r) for r in rows)}</w:tbl>'
            '<w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/><w:rPr><w:sz w:val="8"/></w:rPr></w:pPr></w:p>')


# ---- the document ------------------------------------------------------------------------------------------------

class _Builder:
    def __init__(self, figures):
        self.figures = figures or {}
        self.media = []                      # (name, bytes)
        self.rels = []                       # (id, type, target)
        self.next_id = 20                    # drawing ids and relationship ids

    def figure(self, b) -> str:
        data = self.figures.get(b.get("kind"))
        size = png_size(data)
        cap = _para(_run(f"Figure {b.get('n')}: {b.get('caption', '')}"), "Caption")
        if not size:
            return cap
        self.next_id += 1
        rid, name = f"rId{self.next_id}", f"figure{len(self.media) + 1}.png"
        self.media.append((name, bytes(data)))
        self.rels.append((rid, REL_TYPE + "image", "media/" + name))
        cx = min(MAX_FIGURE_W, int(size[0] * EMU_PER_INCH / 96))
        cy = int(cx * size[1] / size[0])
        if cy > MAX_FIGURE_H:
            cx, cy = int(cx * MAX_FIGURE_H / cy), MAX_FIGURE_H
        pic = _para(_drawing(rid, max(cx, 1), max(cy, 1), self.next_id, f"Figure {b.get('n')}"), None,
                    '<w:keepNext/><w:spacing w:after="60"/><w:jc w:val="center"/>')
        return pic + cap

    def block(self, b) -> str:
        t = b.get("type")
        model = b.get("prov") == "model"
        if t == "figure":
            return self.figure(b)
        if t == "equation":
            return _equation(b)
        if t == "keypoints":
            return _keypoints(b.get("items", []))
        if t == "table":
            title = f"Table {b['letter']}. {b.get('title', '')}" if b.get("letter") else b.get("title", "")
            out = [_para(_run(title), "Heading2")]
            for tb in b.get("tables", []):
                out.append(_table(tb["columns"], tb["rows"]))
            return "".join(out)
        if t == "list":
            return "".join(_para(_run(i, italic=model), "ListParagraph",
                                 '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="100"/></w:numPr>') for i in b.get("items", []))
        return _para(_run(b.get("text", ""), italic=model), "BodyText")

    def document(self, report) -> str:
        h = report.get("header", {})
        title = h.get("title") or h.get("model_name") or "Final Report"
        parts = [_para(_run(title), "Title")]
        parts.append(_centered(h.get("subtitle", ""), 120, italic=True))
        parts.append(_centered(h.get("role_line", ""), 0))
        parts.append(_centered(h.get("meta_line", ""), 160))
        err = (report.get("checks") or {}).get("template_error")
        if err:
            parts.append(_para(_run(err, bold=True), "BodyText"))
        for s in report.get("sections", []):
            parts.append(_para(_run("Reference appendix" if s.get("appendix") else f"{s.get('number')}. {s.get('title', '')}"),
                               "Heading1"))
            parts += [self.block(b) for b in s.get("blocks", [])]
        return XML_DECL + f'<w:document {W_NS}><w:body>' + "".join(parts) + SECT_PR + "</w:body></w:document>"


def _logo() -> bytes | None:
    try:
        with open(LOGO_PATH, "rb") as f:
            data = f.read()
        return data if png_size(data) else None
    except OSError:
        return None


def _headers(report, logo) -> tuple[str, str]:
    """(default header, first page header). Page 1 shows the logo only; later pages add the running title and role."""
    h = report.get("header", {})
    pic = _drawing("rId1", LOGO_EMU[0], LOGO_EMU[1], 10, "VT logo", anchor=True) if logo else ""
    first = XML_DECL + f'<w:hdr {W_NS}>' + _para(pic, "Header") + "</w:hdr>"
    text = (_run(h.get("title") or h.get("model_name") or "") + "<w:r><w:br/></w:r>" + _run(h.get("role", "")))
    default = XML_DECL + f'<w:hdr {W_NS}>' + _para(text + pic, "Header", '<w:jc w:val="right"/>') + "</w:hdr>"
    return default, first


def build_docx(report: dict, figures: dict[str, bytes] | None = None) -> bytes:
    """The report JSON (`header`, `sections` with their `blocks`) as the bytes of a .docx file.
    `figures` maps a figure kind (a key of `report["figures"]`) to PNG bytes; a figure without a PNG keeps its caption only."""
    b = _Builder(figures)
    document = b.document(report)
    logo = _logo()
    header, header_first = _headers(report, logo)
    doc_rels = [("rId2", REL_TYPE + "styles", "styles.xml"), ("rId3", REL_TYPE + "settings", "settings.xml"),
                ("rId4", REL_TYPE + "numbering", "numbering.xml"),
                ("rId8", REL_TYPE + "header", "header1.xml"), ("rId9", REL_TYPE + "footer", "footer1.xml"),
                ("rId10", REL_TYPE + "header", "header2.xml"), ("rId11", REL_TYPE + "footer", "footer2.xml")] + b.rels
    override = "application/vnd.openxmlformats-officedocument.wordprocessingml."
    content_types = XML_DECL + ('<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'
        f'<Override PartName="/word/document.xml" ContentType="{override}document.main+xml"/>'
        f'<Override PartName="/word/styles.xml" ContentType="{override}styles+xml"/>'
        f'<Override PartName="/word/settings.xml" ContentType="{override}settings+xml"/>'
        f'<Override PartName="/word/numbering.xml" ContentType="{override}numbering+xml"/>'
        f'<Override PartName="/word/header1.xml" ContentType="{override}header+xml"/>'
        f'<Override PartName="/word/header2.xml" ContentType="{override}header+xml"/>'
        f'<Override PartName="/word/footer1.xml" ContentType="{override}footer+xml"/>'
        f'<Override PartName="/word/footer2.xml" ContentType="{override}footer+xml"/></Types>')
    parts = {"[Content_Types].xml": content_types,
             "_rels/.rels": _rels([("rId1", REL_TYPE + "officeDocument", "word/document.xml")]),
             "word/document.xml": document, "word/_rels/document.xml.rels": _rels(doc_rels),
             "word/styles.xml": STYLES_XML, "word/settings.xml": SETTINGS_XML, "word/numbering.xml": NUMBERING_XML,
             "word/header1.xml": header, "word/header2.xml": header_first,
             "word/footer1.xml": FOOTER_XML, "word/footer2.xml": FOOTER_XML}
    if logo:
        logo_rels = _rels([("rId1", REL_TYPE + "image", "media/vtlogo.png")])
        parts.update({"word/_rels/header1.xml.rels": logo_rels, "word/_rels/header2.xml.rels": logo_rels,
                      "word/media/vtlogo.png": logo})
    for name, data in b.media:
        parts["word/media/" + name] = data
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(name, data)
    return buf.getvalue()
