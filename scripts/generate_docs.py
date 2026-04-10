#!/usr/bin/env python3
"""
System Design Word Document Generator
Generates professional .docx files with architecture diagrams
for all 26 system designs and 10 fundamentals.
"""
import os, re, sys, shutil
from pathlib import Path

from docx import Document
from docx.shared import Inches, Pt, RGBColor, Cm, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml, OxmlElement

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np

# ================================================================
# PATHS & CONSTANTS
# ================================================================
BASE = Path(r'C:\Users\YS428UX\project\system-design')
DESIGNS_DIR = BASE / 'designs'
FUND_DIR = BASE / 'fundamentals'
OUT_DIR = BASE / 'docs'
TEMP_DIR = OUT_DIR / '_temp'

COMP_COLORS = {
    'client':   '#5DADE2',
    'cdn':      '#1ABC9C',
    'lb':       '#F39C12',
    'gateway':  '#F39C12',
    'service':  '#3498DB',
    'database': '#27AE60',
    'cache':    '#E74C3C',
    'queue':    '#8E44AD',
    'storage':  '#D4AC0D',
    'worker':   '#2E86C1',
    'external': '#85929E',
    'search':   '#00BCD4',
    'ws':       '#E91E63',
    'monitor':  '#FF7043',
}

HEADING_COLOR = RGBColor(0x1A, 0x5C, 0x8E)
TABLE_HEADER_COLOR = '1A5C8E'
TABLE_ALT_COLOR = 'EBF5FB'
CODE_BG = 'F4F6F7'

# ================================================================
# DIAGRAM RENDERER
# ================================================================
def _edge_pt(cx, cy, hw, hh, tx, ty):
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0:
        return cx, cy
    sx = hw / abs(dx) if dx != 0 else 1e9
    sy = hh / abs(dy) if dy != 0 else 1e9
    s = min(sx, sy)
    return cx + dx * s, cy + dy * s


def render_diagram(title, components, connections, out_path, figsize=(13, 8.5)):
    fig, ax = plt.subplots(figsize=figsize)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 10)
    ax.axis('off')
    fig.patch.set_facecolor('white')
    ax.set_facecolor('white')

    pos = {}
    for comp in components:
        cid, label, ctype = comp[0], comp[1], comp[2]
        x, y = comp[3], comp[4]
        w = comp[5] if len(comp) > 5 else 2.3
        h = comp[6] if len(comp) > 6 else 0.7
        hw, hh = w / 2, h / 2
        color = COMP_COLORS.get(ctype, '#5DADE2')

        shadow = FancyBboxPatch((x - hw + 0.06, y - hh - 0.06), w, h,
                                boxstyle='round,pad=0.12', fc='#CCCCCC',
                                ec='none', alpha=0.25, zorder=1)
        ax.add_patch(shadow)

        box = FancyBboxPatch((x - hw, y - hh), w, h,
                             boxstyle='round,pad=0.12', fc=color,
                             ec='white', lw=2, alpha=0.92, zorder=2)
        ax.add_patch(box)

        ax.text(x, y, label, ha='center', va='center', fontsize=8,
                fontweight='bold', color='white', zorder=3,
                fontfamily='sans-serif')
        pos[cid] = (x, y, hw, hh)

    for conn in connections:
        fid, tid = conn[0], conn[1]
        lbl = conn[2] if len(conn) > 2 else ''
        if fid not in pos or tid not in pos:
            continue
        fx, fy, fhw, fhh = pos[fid]
        tx, ty, thw, thh = pos[tid]
        x1, y1 = _edge_pt(fx, fy, fhw, fhh, tx, ty)
        x2, y2 = _edge_pt(tx, ty, thw, thh, fx, fy)

        ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle='->', color='#444444',
                                    lw=1.4, connectionstyle='arc3,rad=0.0'),
                    zorder=1)
        if lbl:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            ax.text(mx, my, lbl, ha='center', va='center', fontsize=6.5,
                    color='#444444', fontstyle='italic', zorder=4,
                    bbox=dict(boxstyle='round,pad=0.15', fc='white',
                              ec='#CCCCCC', alpha=0.85))

    ax.set_title(title, fontsize=13, fontweight='bold', color='#1A5C8E',
                 pad=15, fontfamily='sans-serif')
    plt.tight_layout()
    plt.savefig(str(out_path), dpi=180, bbox_inches='tight', facecolor='white')
    plt.close()


# ================================================================
# WORD DOC HELPERS
# ================================================================
def create_doc():
    doc = Document()
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Calibri'
    font.size = Pt(11)
    font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    pf = style.paragraph_format
    pf.space_after = Pt(6)
    pf.line_spacing = 1.15

    for lvl, sz, clr in [(1, 20, HEADING_COLOR), (2, 15, HEADING_COLOR),
                          (3, 12, RGBColor(0x44, 0x44, 0x44))]:
        sname = f'Heading {lvl}'
        if sname in doc.styles:
            hs = doc.styles[sname]
            hs.font.name = 'Calibri'
            hs.font.size = Pt(sz)
            hs.font.color.rgb = clr
            hs.font.bold = True
            hs.paragraph_format.space_before = Pt(14 if lvl == 1 else 10)
            hs.paragraph_format.space_after = Pt(6)
    return doc


def add_cover(doc, title, subtitle='', category=''):
    for _ in range(4):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(title)
    r.font.size = Pt(32)
    r.font.bold = True
    r.font.color.rgb = HEADING_COLOR
    r.font.name = 'Calibri'

    if subtitle:
        p2 = doc.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r2 = p2.add_run(subtitle)
        r2.font.size = Pt(16)
        r2.font.color.rgb = RGBColor(0x77, 0x77, 0x77)
        r2.font.name = 'Calibri'

    doc.add_paragraph()
    p3 = doc.add_paragraph()
    p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pPr = p3._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '12')
    bottom.set(qn('w:color'), '1A5C8E')
    bottom.set(qn('w:space'), '1')
    pBdr.append(bottom)
    pPr.append(pBdr)

    if category:
        doc.add_paragraph()
        p4 = doc.add_paragraph()
        p4.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r4 = p4.add_run(category)
        r4.font.size = Pt(12)
        r4.font.color.rgb = RGBColor(0x99, 0x99, 0x99)
        r4.font.italic = True


def add_toc(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r0 = p.add_run()
    fld1 = OxmlElement('w:fldChar')
    fld1.set(qn('w:fldCharType'), 'begin')
    r0._r.append(fld1)
    r1 = p.add_run()
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = ' TOC \\o "1-3" \\h \\z \\u '
    r1._r.append(instr)
    r2 = p.add_run()
    fld2 = OxmlElement('w:fldChar')
    fld2.set(qn('w:fldCharType'), 'separate')
    r2._r.append(fld2)
    r3 = p.add_run('[Right-click and Update Field to generate Table of Contents]')
    r3.font.color.rgb = RGBColor(0x99, 0x99, 0x99)
    r3.font.italic = True
    r3.font.size = Pt(10)
    r4 = p.add_run()
    fld3 = OxmlElement('w:fldChar')
    fld3.set(qn('w:fldCharType'), 'end')
    r4._r.append(fld3)


def add_page_numbers(doc):
    section = doc.sections[0]
    footer = section.footer
    footer.is_linked_to_previous = False
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    r.font.size = Pt(9)
    r.font.color.rgb = RGBColor(0x99, 0x99, 0x99)
    fld1 = OxmlElement('w:fldChar')
    fld1.set(qn('w:fldCharType'), 'begin')
    r._r.append(fld1)
    ri = OxmlElement('w:instrText')
    ri.text = ' PAGE '
    r._r.append(ri)
    fld2 = OxmlElement('w:fldChar')
    fld2.set(qn('w:fldCharType'), 'end')
    r._r.append(fld2)


def _cell_shade(cell, color_hex):
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), color_hex)
    cell._tc.get_or_add_tcPr().append(shd)


def add_table(doc, headers, rows):
    if not headers:
        return
    ncols = len(headers)
    tbl = doc.add_table(rows=1 + len(rows), cols=ncols)
    tbl.style = 'Table Grid'
    tbl.autofit = True
    for i, h in enumerate(headers):
        cell = tbl.rows[0].cells[i]
        cell.text = ''
        p = cell.paragraphs[0]
        r = p.add_run(h.strip())
        r.font.bold = True
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        r.font.size = Pt(10)
        r.font.name = 'Calibri'
        _cell_shade(cell, TABLE_HEADER_COLOR)
    for ri, row in enumerate(rows):
        for ci in range(min(ncols, len(row))):
            cell = tbl.rows[ri + 1].cells[ci]
            cell.text = ''
            p = cell.paragraphs[0]
            r = p.add_run(row[ci].strip())
            r.font.size = Pt(10)
            r.font.name = 'Calibri'
            if ri % 2 == 1:
                _cell_shade(cell, TABLE_ALT_COLOR)
    doc.add_paragraph()


def add_code(doc, text):
    for line in text.split('\n'):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        pPr = p._p.get_or_add_pPr()
        shd = OxmlElement('w:shd')
        shd.set(qn('w:val'), 'clear')
        shd.set(qn('w:color'), 'auto')
        shd.set(qn('w:fill'), CODE_BG)
        pPr.append(shd)
        ind = OxmlElement('w:ind')
        ind.set(qn('w:left'), '360')
        ind.set(qn('w:right'), '360')
        pPr.append(ind)
        r = p.add_run(line if line else ' ')
        r.font.name = 'Consolas'
        r.font.size = Pt(8.5)
        r.font.color.rgb = RGBColor(0x2C, 0x3E, 0x50)


def add_image(doc, path, caption='', width=Inches(5.8)):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    r.add_picture(str(path), width=width)
    if caption:
        cp = doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cr = cp.add_run(caption)
        cr.font.size = Pt(9)
        cr.font.italic = True
        cr.font.color.rgb = RGBColor(0x77, 0x77, 0x77)


# ================================================================
# MARKDOWN PARSER
# ================================================================
def _add_runs(paragraph, text):
    parts = re.split(r'(\*\*.*?\*\*|`[^`]+`|\*[^*]+\*)', text)
    for part in parts:
        if not part:
            continue
        if part.startswith('**') and part.endswith('**'):
            r = paragraph.add_run(part[2:-2])
            r.bold = True
        elif part.startswith('`') and part.endswith('`'):
            r = paragraph.add_run(part[1:-1])
            r.font.name = 'Consolas'
            r.font.size = Pt(9)
            r.font.color.rgb = RGBColor(0xC0, 0x39, 0x2B)
        elif part.startswith('*') and part.endswith('*') and len(part) > 2:
            r = paragraph.add_run(part[1:-1])
            r.italic = True
        else:
            r = paragraph.add_run(part)
        if r.font.name is None:
            r.font.name = 'Calibri'
        if r.font.size is None:
            r.font.size = Pt(11)


def parse_md(doc, content, diagram_path=None):
    lines = content.split('\n')
    i = 0
    in_code = False
    code_buf = []
    tbl_hdr = None
    tbl_rows = []
    diagram_inserted = False

    def flush_table():
        nonlocal tbl_hdr, tbl_rows
        if tbl_hdr:
            add_table(doc, tbl_hdr, tbl_rows)
        tbl_hdr = None
        tbl_rows = []

    while i < len(lines):
        line = lines[i]

        if line.strip().startswith('```'):
            if in_code:
                add_code(doc, '\n'.join(code_buf))
                code_buf = []
                in_code = False
            else:
                flush_table()
                in_code = True
            i += 1
            continue

        if in_code:
            code_buf.append(line)
            i += 1
            continue

        stripped = line.strip()

        if '|' in stripped and not stripped.startswith('#'):
            cells = [c.strip() for c in stripped.split('|')]
            if cells and cells[0] == '':
                cells = cells[1:]
            if cells and cells[-1] == '':
                cells = cells[:-1]
            if not cells:
                i += 1
                continue
            if all(set(c) <= set('-: |') for c in cells):
                i += 1
                continue
            if tbl_hdr is None:
                tbl_hdr = cells
            else:
                tbl_rows.append(cells)
            i += 1
            if i < len(lines) and '|' in lines[i]:
                continue
            else:
                flush_table()
                continue

        flush_table()

        hm = re.match(r'^(#{1,6})\s+(.*)', line)
        if hm:
            level = len(hm.group(1))
            text = hm.group(2).strip()
            clean = re.sub(r'\*\*|`', '', text)
            if level <= 3:
                doc.add_heading(clean, level=min(level, 3))
            else:
                p = doc.add_paragraph()
                r = p.add_run(clean)
                r.bold = True
                r.font.size = Pt(11)
            if diagram_path and not diagram_inserted:
                if any(k in text.lower() for k in ['high-level', 'high level', 'architecture', 'hld']):
                    add_image(doc, diagram_path, 'High-Level Architecture Diagram')
                    diagram_inserted = True
            i += 1
            continue

        if stripped.startswith(('- ', '* ')):
            txt = stripped[2:]
            p = doc.add_paragraph(style='List Bullet')
            _add_runs(p, txt)
            i += 1
            continue

        om = re.match(r'^(\d+)\.\s+(.*)', stripped)
        if om:
            txt = om.group(2)
            p = doc.add_paragraph(style='List Number')
            _add_runs(p, txt)
            i += 1
            continue

        if stripped.startswith('> '):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.5)
            _add_runs(p, stripped[2:])
            r = p.runs[0] if p.runs else p.add_run('')
            r.font.italic = True
            r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
            i += 1
            continue

        if stripped == '---' or stripped == '***':
            i += 1
            continue

        if stripped:
            p = doc.add_paragraph()
            _add_runs(p, stripped)

        i += 1

    flush_table()
    if in_code and code_buf:
        add_code(doc, '\n'.join(code_buf))

    if diagram_path and not diagram_inserted:
        add_image(doc, diagram_path, 'Architecture Diagram')


# ================================================================
# DIAGRAM CONFIGURATIONS – 26 DESIGNS
# ================================================================
DD = {
    'url_shortener': (
        'URL Shortener — High-Level Architecture',
        [('cli','Client','client',7,9.2),('cdn','CDN','cdn',7,8),
         ('lb','Load Balancer','lb',7,6.8),('api','API Servers','service',7,5.5),
         ('idgen','ID Generator\nService','service',3.2,5.5),
         ('cache','Redis Cache','cache',3.2,4),('db','NoSQL DB\n(DynamoDB)','database',10.8,4),
         ('analytics','Analytics\nService','worker',10.8,5.5)],
        [('cli','cdn',''),('cdn','lb',''),('lb','api',''),
         ('api','idgen','get ID'),('api','cache','lookup'),('api','db','read/write'),
         ('api','analytics','events')]
    ),
    'rate_limiter': (
        'Rate Limiter — High-Level Architecture',
        [('cli','Client','client',7,9.2),('lb','Load Balancer','lb',7,8),
         ('rl','Rate Limiter\nMiddleware','gateway',7,6.5),
         ('api','API Servers','service',7,5),
         ('redis','Redis\n(Counters)','cache',3.2,6.5),
         ('rules','Rules\nEngine','service',10.8,6.5),
         ('db','Database','database',7,3.5)],
        [('cli','lb',''),('lb','rl',''),('rl','api','allowed'),
         ('rl','redis','check/incr'),('rl','rules','get rules'),('api','db','')]
    ),
    'consistent_hashing': (
        'Consistent Hashing — Architecture',
        [('cli','Client','client',7,9.2),('router','Hash Router','gateway',7,7.5),
         ('n1','Node 1\n(0°–120°)','service',3,5.5),
         ('n2','Node 2\n(120°–240°)','service',7,5.5),
         ('n3','Node 3\n(240°–360°)','service',11,5.5),
         ('vn','Virtual Nodes\n(Hash Ring)','storage',7,3.5)],
        [('cli','router','key'),('router','n1',''),('router','n2',''),
         ('router','n3',''),('router','vn','hash(key)')]
    ),
    'key_value_store': (
        'Distributed Key-Value Store — Architecture',
        [('cli','Client','client',7,9.2),
         ('coord','Coordinator','gateway',7,7.5),
         ('n1','Storage\nNode 1','database',3,5.5),
         ('n2','Storage\nNode 2','database',7,5.5),
         ('n3','Storage\nNode 3','database',11,5.5),
         ('zk','ZooKeeper /\nGossip Protocol','service',7,3.5)],
        [('cli','coord','get/put'),('coord','n1','replicate'),
         ('coord','n2','replicate'),('coord','n3','replicate'),
         ('zk','n1','membership'),('zk','n2',''),('zk','n3','')]
    ),
    'unique_id_generator': (
        'Unique ID Generator — Architecture',
        [('app1','App Server 1','service',3,8),
         ('app2','App Server 2','service',7,8),
         ('app3','App Server 3','service',11,8),
         ('idgen','ID Generator\nService','gateway',7,6),
         ('zk','ZooKeeper\n(Range Alloc)','database',3,4.5),
         ('ts','Timestamp +\nWorker + Seq','storage',11,4.5)],
        [('app1','idgen','request ID'),('app2','idgen','request ID'),
         ('app3','idgen','request ID'),('idgen','zk','claim range'),
         ('idgen','ts','Snowflake\nformat')]
    ),
    'news_feed': (
        'News Feed / Twitter — High-Level Architecture',
        [('cli','Client','client',7,9.2),('cdn','CDN','cdn',11,9.2),
         ('gw','API Gateway','gateway',7,8),
         ('post','Post\nService','service',3.2,6.5),
         ('feed','Feed\nService','service',7,6.5),
         ('user','User\nService','service',10.8,6.5),
         ('postdb','Post DB\n(Cassandra)','database',3.2,5),
         ('cache','Feed Cache\n(Redis)','cache',7,5),
         ('fanout','Fan-out\nService','worker',3.2,3.5),
         ('mq','Message\nQueue','queue',7,3.5)],
        [('cli','gw',''),('gw','post','write'),('gw','feed','read'),
         ('gw','user',''),('post','postdb','store'),('feed','cache','get feed'),
         ('post','fanout','new post'),('fanout','mq',''),('fanout','cache','update'),
         ('cli','cdn','static')]
    ),
    'web_crawler': (
        'Web Crawler — High-Level Architecture',
        [('seed','URL Seed','client',2,9),
         ('frontier','URL Frontier\n(Priority Queue)','queue',2,7),
         ('fetcher','HTML\nFetcher','service',6,7),
         ('dns','DNS\nResolver','external',10,8.5),
         ('parser','Content\nParser','service',10,7),
         ('dedup','URL\nDe-duplication','service',6,5),
         ('store','Content\nStore','database',10,5),
         ('filter','URL\nFilter','service',2,5)],
        [('seed','frontier',''),('frontier','fetcher','next URL'),
         ('fetcher','dns','resolve'),('fetcher','parser','HTML'),
         ('parser','store','save'),('parser','dedup','extract URLs'),
         ('dedup','filter','new URLs'),('filter','frontier','add')]
    ),
    'notification_system': (
        'Notification System — High-Level Architecture',
        [('cli','Client / Services','client',7,9.2),
         ('api','Notification\nService','service',7,7.5),
         ('mq','Message Queue\n(Kafka)','queue',7,6),
         ('push','Push\nWorker','worker',2.5,4.5),
         ('email','Email\nWorker','worker',7,4.5),
         ('sms','SMS\nWorker','worker',11.5,4.5),
         ('apns','APNs / FCM','external',2.5,3),
         ('smtp','SMTP\nServer','external',7,3),
         ('twilio','Twilio /\nSMS Gateway','external',11.5,3),
         ('db','Template &\nPreference DB','database',11.5,7.5)],
        [('cli','api','trigger'),('api','mq','enqueue'),('api','db','get prefs'),
         ('mq','push',''),('mq','email',''),('mq','sms',''),
         ('push','apns','send'),('email','smtp','send'),('sms','twilio','send')]
    ),
    'chat_system': (
        'Chat System (WhatsApp) — High-Level Architecture',
        [('a','Client A','client',3,9.2),('b','Client B','client',11,9.2),
         ('ws','WebSocket\nServers','ws',7,7.5),
         ('presence','Presence\nService','service',11.5,6),
         ('redis','Redis\n(Connections)','cache',3,6),
         ('mq','Kafka\n(Messages)','queue',7,6),
         ('store','Message Store\n(Cassandra)','database',7,4.5),
         ('push','Push\nNotification','external',11.5,4.5)],
        [('a','ws','WebSocket'),('b','ws','WebSocket'),
         ('ws','redis','conn registry'),('ws','mq','publish'),
         ('ws','presence','heartbeat'),('mq','store','persist'),
         ('mq','push','offline users')]
    ),
    'search_autocomplete': (
        'Search Autocomplete — High-Level Architecture',
        [('cli','Client','client',7,9.2),('lb','Load Balancer','lb',7,8),
         ('api','Autocomplete\nService','service',7,6.5),
         ('trie','Trie Cache\n(Redis)','cache',3.2,5),
         ('db','Trie Data\nStore','database',10.8,5),
         ('collect','Data Collection\nService','worker',3.2,3.2),
         ('builder','Trie Builder\n(Offline)','worker',10.8,3.2),
         ('analytics','Search\nAnalytics','storage',7,3.2)],
        [('cli','lb',''),('lb','api','prefix'),('api','trie','lookup'),
         ('api','db','fallback'),('collect','analytics','log queries'),
         ('analytics','builder','aggregate'),('builder','trie','rebuild'),
         ('builder','db','persist')]
    ),
    'youtube': (
        'YouTube / Video Streaming — High-Level Architecture',
        [('cli','Client','client',7,9.2),('cdn','CDN','cdn',7,8),
         ('lb','Load Balancer','lb',7,6.8),
         ('api','API Servers','service',3.5,5.5),
         ('stream','Streaming\nService','service',7,5.5),
         ('search','Search\n(Elasticsearch)','search',10.5,5.5),
         ('db','Video Metadata\nDB (Postgres)','database',3.5,4),
         ('s3','S3 Object\nStorage','storage',7,4),
         ('queue','Transcoding\nQueue','queue',10.5,4),
         ('workers','Transcoding\nWorkers (FFmpeg)','worker',10.5,2.5)],
        [('cli','cdn','stream'),('cdn','lb','miss'),('lb','api',''),
         ('lb','stream',''),('lb','search','query'),('api','db','metadata'),
         ('stream','s3','segments'),('api','queue','upload'),
         ('queue','workers','transcode'),('workers','s3','store'),
         ('cdn','s3','origin pull')]
    ),
    'google_drive': (
        'Google Drive / Dropbox — High-Level Architecture',
        [('cli','Client\n(Desktop/Mobile)','client',7,9.2),
         ('lb','Load Balancer','lb',7,8),
         ('api','API Servers','service',3.5,6.5),
         ('block','Block\nServer','service',7,6.5),
         ('notif','Notification\nService','service',10.5,6.5),
         ('meta','Metadata DB\n(Postgres)','database',3.5,5),
         ('blocks','Block Storage\n(S3)','storage',7,5),
         ('mq','Message Queue','queue',10.5,5),
         ('sync','Sync\nService','worker',10.5,3.5)],
        [('cli','lb',''),('lb','api',''),('lb','block',''),('lb','notif',''),
         ('api','meta','metadata'),('block','blocks','chunks'),
         ('block','meta','block refs'),('notif','mq','changes'),
         ('mq','sync','propagate')]
    ),
    'google_maps': (
        'Google Maps — High-Level Architecture',
        [('cli','Client','client',7,9.2),('cdn','CDN\n(Map Tiles)','cdn',11,9.2),
         ('lb','Load Balancer','lb',7,7.8),
         ('tile','Tile\nService','service',3.5,6.2),
         ('route','Routing\nService','service',7,6.2),
         ('loc','Location\nService','service',10.5,6.2),
         ('tiledb','Tile Storage\n(Pre-rendered)','storage',3.5,4.5),
         ('graph','Road Graph\nDB','database',7,4.5),
         ('cache','Redis\nCache','cache',10.5,4.5)],
        [('cli','lb',''),('cli','cdn','tiles'),('lb','tile',''),
         ('lb','route',''),('lb','loc',''),('tile','tiledb','get tile'),
         ('route','graph','shortest path'),('loc','cache','geocode'),
         ('tile','cdn','push')]
    ),
    'nearby_friends': (
        'Nearby Friends / Proximity — High-Level Architecture',
        [('cli','Mobile\nClients','client',7,9.2),
         ('lb','Load Balancer','lb',7,8),
         ('ws','WebSocket\nServers','ws',7,6.5),
         ('loc','Location\nService','service',3.5,5),
         ('pubsub','Redis\nPub/Sub','queue',7,5),
         ('cache','Location\nCache (Redis)','cache',10.5,5),
         ('db','Location\nHistory DB','database',7,3.2)],
        [('cli','lb',''),('lb','ws',''),('ws','loc','update location'),
         ('loc','pubsub','publish'),('loc','cache','store'),
         ('pubsub','ws','notify nearby'),('loc','db','persist')]
    ),
    'uber': (
        'Uber / Ride Sharing — High-Level Architecture',
        [('rider','Rider App','client',3.5,9.2),
         ('driver','Driver App','client',10.5,9.2),
         ('lb','Load Balancer','lb',7,8),
         ('trip','Trip\nService','service',3.5,6.5),
         ('match','Matching\nService','service',7,6.5),
         ('locloc','Location\nService','service',10.5,6.5),
         ('db','Trip DB\n(Postgres)','database',3.5,5),
         ('cache','Location\nCache (Redis)','cache',10.5,5),
         ('eta','ETA\nService','worker',7,5),
         ('mq','Kafka','queue',7,3.5),
         ('payment','Payment\nService','external',3.5,3.5)],
        [('rider','lb',''),('driver','lb',''),('lb','trip',''),
         ('lb','match',''),('lb','locloc',''),('trip','db',''),
         ('locloc','cache','driver pos'),('match','locloc','find nearby'),
         ('match','eta','calc ETA'),('trip','mq','events'),
         ('mq','payment','charge')]
    ),
    'ticketmaster': (
        'Ticketmaster / Booking — High-Level Architecture',
        [('cli','Client','client',7,9.2),('cdn','CDN','cdn',11,9.2),
         ('lb','Load Balancer','lb',7,8),
         ('search','Search\nService','search',3.5,6.5),
         ('booking','Booking\nService','service',7,6.5),
         ('inv','Inventory\nService','service',10.5,6.5),
         ('db','Booking DB','database',7,5),
         ('cache','Inventory\nCache (Redis)','cache',10.5,5),
         ('mq','Payment\nQueue','queue',3.5,5),
         ('pay','Payment\nService','external',3.5,3.5)],
        [('cli','lb',''),('cli','cdn',''),('lb','search',''),
         ('lb','booking',''),('booking','inv','check/reserve'),
         ('search','cache',''),('inv','cache','lock seats'),
         ('booking','db','persist'),('booking','mq','charge'),
         ('mq','pay','process')]
    ),
    'instagram': (
        'Instagram / Photo Sharing — High-Level Architecture',
        [('cli','Client','client',7,9.2),('cdn','CDN','cdn',11.5,8),
         ('lb','Load Balancer','lb',7,8),
         ('api','API Servers','service',7,6.5),
         ('feed','Feed\nService','service',3.2,6.5),
         ('upload','Upload\nService','service',10.8,6.5),
         ('feedcache','Feed Cache\n(Redis)','cache',3.2,5),
         ('db','Post DB\n(Cassandra)','database',7,5),
         ('s3','S3 Object\nStorage','storage',10.8,5)],
        [('cli','lb',''),('lb','api',''),('api','feed','get feed'),
         ('api','upload','upload'),('feed','feedcache',''),
         ('api','db','metadata'),('upload','s3','store photo'),
         ('s3','cdn','origin'),('feed','db','post data')]
    ),
    'pastebin': (
        'Pastebin — High-Level Architecture',
        [('cli','Client','client',7,9.2),('lb','Load Balancer','lb',7,8),
         ('api','API Servers','service',7,6.5),
         ('keygen','Key Generator\nService','service',3,5),
         ('meta','Metadata DB\n(Postgres)','database',7,5),
         ('s3','Paste Storage\n(S3)','storage',11,5),
         ('cleanup','Cleanup\nService','worker',11,6.5)],
        [('cli','lb',''),('lb','api',''),('api','keygen','get key'),
         ('api','meta','store metadata'),('api','s3','store paste'),
         ('cleanup','meta','expire old'),('cleanup','s3','delete')]
    ),
    'payment_system': (
        'Payment System — High-Level Architecture',
        [('cli','Client','client',7,9.2),
         ('gw','Payment\nGateway','gateway',7,8),
         ('svc','Payment\nService','service',7,6.5),
         ('ledger','Ledger\nService','service',3,5),
         ('provider','Payment Provider\n(Stripe)','external',7,5),
         ('wallet','Wallet\nService','service',11,5),
         ('ledgerdb','Ledger DB\n(Append-only)','database',3,3.5),
         ('recon','Reconciliation\nService','worker',11,3.5)],
        [('cli','gw',''),('gw','svc',''),('svc','ledger','double-entry'),
         ('svc','provider','charge'),('svc','wallet','update'),
         ('ledger','ledgerdb','append'),('recon','provider','verify'),
         ('recon','ledgerdb','compare')]
    ),
    'ecommerce': (
        'E-Commerce (Amazon) — High-Level Architecture',
        [('cli','Client','client',7,9.2),('cdn','CDN','cdn',12,9.2),
         ('lb','API Gateway','lb',7,8),
         ('product','Product\nService','service',2.5,6.5),
         ('cart','Cart\nService','service',5.5,6.5),
         ('order','Order\nService','service',8.5,6.5),
         ('pay','Payment\nService','service',11.5,6.5),
         ('pdb','Product DB','database',2.5,5),
         ('cartdb','Cart\n(Redis)','cache',5.5,5),
         ('orderdb','Order DB','database',8.5,5),
         ('mq','Event Bus\n(Kafka)','queue',7,3.5)],
        [('cli','lb',''),('cli','cdn',''),('lb','product',''),
         ('lb','cart',''),('lb','order',''),('lb','pay',''),
         ('product','pdb',''),('cart','cartdb',''),('order','orderdb',''),
         ('order','mq','events'),('mq','pay','charge')]
    ),
    'distributed_cache': (
        'Distributed Cache — High-Level Architecture',
        [('cli','Client','client',7,9.2),
         ('hash','Consistent Hash\nRouter','gateway',7,7.5),
         ('c1','Cache Node 1','cache',3,5.5),
         ('c2','Cache Node 2','cache',7,5.5),
         ('c3','Cache Node 3','cache',11,5.5),
         ('db','Database\n(Source of Truth)','database',7,3.5)],
        [('cli','hash','get/set'),('hash','c1',''),('hash','c2',''),
         ('hash','c3',''),('c1','db','cache miss'),('c2','db',''),('c3','db','')]
    ),
    'distributed_message_queue': (
        'Distributed Message Queue (Kafka) — Architecture',
        [('p1','Producer 1','client',2,8.5),('p2','Producer 2','client',2,7),
         ('b1','Broker 1\n(Partitions)','queue',7,8.5),
         ('b2','Broker 2\n(Partitions)','queue',7,7),
         ('b3','Broker 3\n(Partitions)','queue',7,5.5),
         ('c1','Consumer\nGroup A','worker',12,8),
         ('c2','Consumer\nGroup B','worker',12,6.5),
         ('zk','ZooKeeper /\nController','service',7,3.5)],
        [('p1','b1','publish'),('p1','b2',''),('p2','b2','publish'),
         ('p2','b3',''),('b1','c1','consume'),('b2','c1',''),
         ('b2','c2','consume'),('b3','c2',''),('zk','b1','coordinate'),
         ('zk','b2',''),('zk','b3','')]
    ),
    'search_engine': (
        'Search Engine — High-Level Architecture',
        [('user','User','client',7,9.2),
         ('lb','Load Balancer','lb',7,8),
         ('query','Query\nService','service',10,6.5),
         ('ranker','Ranking\nService','service',10,5),
         ('index','Inverted Index\n(Distributed)','database',10,3.5),
         ('crawler','Web\nCrawler','worker',3.5,6.5),
         ('indexer','Indexer\nService','service',3.5,5),
         ('store','Document\nStore','storage',3.5,3.5)],
        [('user','lb','search query'),('lb','query',''),
         ('query','ranker','candidates'),('ranker','index','lookup'),
         ('crawler','store','save HTML'),('crawler','indexer','extracted text'),
         ('indexer','index','build index'),('indexer','store','doc refs')]
    ),
    'metrics_logging': (
        'Metrics & Logging System — High-Level Architecture',
        [('svc1','Service A','client',2,9),('svc2','Service B','client',5,9),
         ('svc3','Service C','client',8,9),
         ('agent','Collection\nAgents','service',5,7.5),
         ('kafka','Kafka\n(Log Stream)','queue',5,6),
         ('proc','Stream\nProcessor','worker',9,6),
         ('tsdb','Time-Series DB\n(InfluxDB)','database',9,4.5),
         ('alert','Alert\nService','service',12,6),
         ('dash','Dashboard\n(Grafana)','service',5,4.5)],
        [('svc1','agent','emit'),('svc2','agent','emit'),('svc3','agent','emit'),
         ('agent','kafka','ingest'),('kafka','proc','consume'),
         ('proc','tsdb','write'),('proc','alert','trigger'),
         ('tsdb','dash','query'),('alert','dash','display')]
    ),
    'stock_exchange': (
        'Stock Exchange / Trading — High-Level Architecture',
        [('t1','Trader 1','client',2,9),('t2','Trader 2','client',5,9),
         ('gw','Gateway\n(Validation)','gateway',3.5,7.5),
         ('seq','Sequencer','service',7,7.5),
         ('match','Matching\nEngine','service',10.5,7.5),
         ('trade','Trade\nProcessor','worker',10.5,5.5),
         ('mdata','Market Data\nPublisher','service',7,5.5),
         ('risk','Risk\nManagement','service',3.5,5.5),
         ('subs','Market Data\nSubscribers','external',7,3.5)],
        [('t1','gw','order'),('t2','gw','order'),('gw','seq','validated'),
         ('gw','risk','pre-trade check'),('seq','match','sequenced'),
         ('match','trade','trade exec'),('match','mdata','book update'),
         ('mdata','subs','publish'),('trade','mdata','confirm')]
    ),
    'load_balancer': (
        'Load Balancer — High-Level Architecture',
        [('cli','Clients','client',7,9.2),
         ('l4','L4 Load Balancer\n(Transport)','lb',7,7.8),
         ('l7a','L7 LB (HTTP)\nNode A','gateway',4,6.2),
         ('l7b','L7 LB (HTTP)\nNode B','gateway',10,6.2),
         ('s1','Server 1','service',2.5,4.5),
         ('s2','Server 2','service',5.5,4.5),
         ('s3','Server 3','service',8.5,4.5),
         ('s4','Server 4','service',11.5,4.5),
         ('hc','Health\nChecker','monitor',7,3)],
        [('cli','l4',''),('l4','l7a',''),('l4','l7b',''),
         ('l7a','s1',''),('l7a','s2',''),('l7b','s3',''),('l7b','s4',''),
         ('hc','s1','ping'),('hc','s2',''),('hc','s3',''),('hc','s4','')]
    ),
}

# ================================================================
# DIAGRAM CONFIGURATIONS – 10 FUNDAMENTALS
# ================================================================
FD = {
    'networking': (
        'Web Architecture — Network Layers',
        [('cli','Client\n(Browser)','client',2,8.5),
         ('dns','DNS\nResolver','external',2,6.5),
         ('cdn','CDN Edge\nServer','cdn',6,8.5),
         ('lb','Load Balancer\n(Reverse Proxy)','lb',10,8.5),
         ('app1','App Server 1','service',8,6.5),
         ('app2','App Server 2','service',12,6.5),
         ('cache','Redis\nCache','cache',8,4.8),
         ('db','Database','database',12,4.8)],
        [('cli','dns','resolve'),('cli','cdn','static'),('cli','lb','dynamic'),
         ('lb','app1',''),('lb','app2',''),('app1','cache',''),
         ('app1','db',''),('app2','cache',''),('app2','db','')]
    ),
    'databases': (
        'Database Replication & Sharding',
        [('app','Application','client',7,9),
         ('primary','Primary\n(Leader)','database',7,7),
         ('r1','Read Replica 1','database',3,5.5),
         ('r2','Read Replica 2','database',7,5.5),
         ('s1','Shard 1\n(Users A-M)','storage',3,3.5),
         ('s2','Shard 2\n(Users N-Z)','storage',7,3.5),
         ('s3','Shard 3\n(Overflow)','storage',11,3.5),
         ('router','Shard\nRouter','gateway',11,5.5)],
        [('app','primary','write'),('primary','r1','replicate'),
         ('primary','r2','replicate'),('app','r1','read'),('app','r2','read'),
         ('app','router','sharded query'),('router','s1',''),
         ('router','s2',''),('router','s3','')]
    ),
    'caching': (
        'Cache Hierarchy & Patterns',
        [('cli','Client\n(Browser Cache)','client',7,9),
         ('cdn','CDN\n(Edge Cache)','cdn',7,7.5),
         ('app','Application\nServer','service',7,6),
         ('l1','L1 In-Process\nCache','cache',3,4.5),
         ('redis','Redis Distributed\nCache','cache',7,4.5),
         ('db','Database','database',11,4.5),
         ('wb','Write-Behind\n(Async)','worker',11,6)],
        [('cli','cdn','request'),('cdn','app','miss'),
         ('app','l1','check local'),('app','redis','check dist'),
         ('redis','db','miss → fetch'),('app','wb','write'),
         ('wb','db','batch write')]
    ),
    'load_balancing': (
        'Load Balancing Architecture',
        [('cli','Clients','client',7,9.2),
         ('dns','DNS-Based\nLoad Balancing','external',2.5,7.5),
         ('l4','L4 Load Balancer\n(TCP/UDP)','lb',7,7.5),
         ('l7','L7 Load Balancer\n(HTTP/HTTPS)','gateway',7,6),
         ('s1','Server 1','service',3,4.5),
         ('s2','Server 2','service',7,4.5),
         ('s3','Server 3','service',11,4.5),
         ('hc','Health\nChecker','monitor',11.5,7.5)],
        [('cli','dns','DNS round-robin'),('cli','l4',''),
         ('l4','l7',''),('l7','s1',''),('l7','s2',''),('l7','s3',''),
         ('hc','s1','health check'),('hc','s2',''),('hc','s3','')]
    ),
    'message_queues': (
        'Message Queue Architecture (Kafka)',
        [('p1','Producer A','client',2,8.5),('p2','Producer B','client',2,7),
         ('broker','Kafka Broker\nCluster','queue',7,7.5),
         ('t1','Topic 1\n(Partitioned)','storage',7,5.5),
         ('cg1','Consumer\nGroup 1','worker',12,8),
         ('cg2','Consumer\nGroup 2','worker',12,6.5),
         ('zk','ZooKeeper','service',7,3.5)],
        [('p1','broker','publish'),('p2','broker','publish'),
         ('broker','t1','store'),('broker','cg1','consume'),
         ('broker','cg2','consume'),('zk','broker','coordinate')]
    ),
    'storage': (
        'Storage Types & Hierarchy',
        [('app','Application','client',7,9),
         ('block','Block Storage\n(EBS/SAN)','storage',3,7),
         ('file','File Storage\n(NFS/EFS)','storage',7,7),
         ('obj','Object Storage\n(S3)','storage',11,7),
         ('ssd','SSD\n(Low Latency)','database',3,5),
         ('hdd','HDD\n(High Capacity)','database',7,5),
         ('tape','Cold Storage\n(Glacier)','external',11,5)],
        [('app','block','structured'),('app','file','shared files'),
         ('app','obj','blobs/media'),('block','ssd',''),
         ('file','hdd',''),('obj','tape','archive')]
    ),
    'scaling': (
        'Horizontal vs Vertical Scaling',
        [('cli','Client Traffic','client',7,9.2),
         ('lb','Load Balancer','lb',7,7.5),
         ('s1','Instance 1','service',3,6),
         ('s2','Instance 2','service',7,6),
         ('s3','Instance 3\n(auto-scaled)','service',11,6),
         ('cache','Shared Cache\n(Redis)','cache',3,4),
         ('db','Database\n(Sharded)','database',7,4),
         ('queue','Task Queue','queue',11,4)],
        [('cli','lb',''),('lb','s1',''),('lb','s2',''),('lb','s3',''),
         ('s1','cache',''),('s2','cache',''),('s1','db',''),
         ('s2','db',''),('s3','db',''),('s3','queue','async')]
    ),
    'consistency_availability': (
        'CAP Theorem & Consistency Models',
        [('cli','Client','client',7,9.2),
         ('leader','Leader\nNode','service',7,7),
         ('f1','Follower 1','database',3,5.5),
         ('f2','Follower 2','database',7,5.5),
         ('f3','Follower 3','database',11,5.5),
         ('quorum','Quorum: W+R > N\n(Consistency)','monitor',7,3.5)],
        [('cli','leader','write'),('leader','f1','sync replicate'),
         ('leader','f2','sync replicate'),('leader','f3','async replicate'),
         ('cli','f1','read'),('cli','f2','read')]
    ),
    'api_design': (
        'API Architecture Patterns',
        [('mobile','Mobile\nClient','client',2,9),
         ('web','Web\nClient','client',7,9),
         ('svc','3rd Party\nService','client',12,9),
         ('gw','API Gateway','gateway',7,7),
         ('rest','REST API\nService','service',3,5.5),
         ('grpc','gRPC\nService','service',7,5.5),
         ('gql','GraphQL\nService','service',11,5.5),
         ('db','Database','database',7,3.5)],
        [('mobile','gw',''),('web','gw',''),('svc','gw',''),
         ('gw','rest','CRUD'),('gw','grpc','internal'),
         ('gw','gql','flexible'),('rest','db',''),('grpc','db',''),
         ('gql','db','')]
    ),
    'estimation': (
        'System Capacity Estimation Flow',
        [('reqs','Requirements\n(DAU, Features)','client',7,9),
         ('qps','QPS\nCalculation','service',3.5,7),
         ('storage','Storage\nEstimation','service',7,7),
         ('bw','Bandwidth\nEstimation','service',10.5,7),
         ('servers','Server Count','worker',3.5,5),
         ('dbsize','Database\nSize (5yr)','storage',7,5),
         ('cache','Cache Size\n(80/20 rule)','cache',10.5,5)],
        [('reqs','qps','DAU × actions'),('reqs','storage','writes × size'),
         ('reqs','bw','QPS × payload'),('qps','servers','QPS / capacity'),
         ('storage','dbsize','daily × 1825'),('bw','cache','hot data 20%')]
    ),
}

# ================================================================
# ADDITIONAL CONTENT PER DESIGN
# ================================================================
EXTRA = {
    'url_shortener': {
        'monitoring': ['Redirect latency (p50/p95/p99) — target < 50ms',
                       'Cache hit rate — target > 90%', 'URL generation rate & error rate',
                       'Database read/write latency', '404 rate for expired/invalid URLs'],
        'security': ['Scan URLs against malware/phishing databases before storing',
                     'Rate limit URL creation per IP/user to prevent spam',
                     'Implement URL expiration to limit long-term exposure',
                     'Block redirect loops and self-referencing URLs'],
    },
    'rate_limiter': {
        'monitoring': ['Request rejection rate per rule', 'Redis counter latency',
                       'False positive rate (legitimate users blocked)',
                       'Rule evaluation latency'],
        'security': ['Protect Redis counters from direct access',
                     'Implement distributed rate limiting for multi-region',
                     'Avoid leaking rate limit headers to attackers'],
    },
    'chat_system': {
        'monitoring': ['Message delivery latency (end-to-end)',
                       'WebSocket connection count & reconnection rate',
                       'Message queue lag (Kafka consumer offset)',
                       'Presence service accuracy'],
        'security': ['End-to-end encryption (Signal Protocol)',
                     'Message authentication to prevent spoofing',
                     'WebSocket connection authentication with JWT',
                     'Content moderation for group chats'],
    },
    'payment_system': {
        'monitoring': ['Transaction success/failure rate',
                       'Payment processing latency', 'Reconciliation mismatch rate',
                       'Provider API error rate & circuit breaker state'],
        'security': ['PCI DSS compliance — never store card numbers',
                     'Idempotency keys to prevent double charges',
                     'Encrypt all data at rest and in transit (TLS 1.3)',
                     'Fraud detection with ML-based anomaly scoring',
                     'Audit trail — immutable append-only ledger'],
    },
    'stock_exchange': {
        'monitoring': ['Order-to-trade latency (target < 1ms)',
                       'Order book depth per symbol', 'Matching engine throughput (orders/sec)',
                       'Market data distribution latency'],
        'security': ['Pre-trade risk checks (position limits, price collars)',
                     'Fair access — FIFO ordering enforced by sequencer',
                     'Audit trail for regulatory compliance',
                     'Network isolation for matching engine'],
    },
}

# Generic fallback for designs without specific content
DEF_EXTRA = {
    'monitoring': ['Request latency (p50, p95, p99)', 'Error rate (4xx, 5xx)',
                   'QPS / throughput', 'CPU/Memory/Disk utilization',
                   'Cache hit rate', 'Queue depth and consumer lag'],
    'security': ['Authentication (JWT/OAuth2) on all endpoints',
                 'Rate limiting to prevent abuse', 'Encrypt data at rest and in transit',
                 'Input validation and sanitization',
                 'Audit logging for sensitive operations'],
}

# ================================================================
# DESIGN CATEGORIES
# ================================================================
CATEGORIES = {
    'url_shortener': 'Storage & Hashing', 'rate_limiter': 'API Infrastructure',
    'consistent_hashing': 'Distributed Systems', 'key_value_store': 'Databases',
    'unique_id_generator': 'Distributed Systems', 'news_feed': 'Social & Feeds',
    'web_crawler': 'Data Ingestion', 'notification_system': 'Messaging',
    'chat_system': 'Real-Time Communication', 'search_autocomplete': 'Search',
    'youtube': 'Media & Streaming', 'google_drive': 'File Storage & Sync',
    'google_maps': 'Geospatial', 'nearby_friends': 'Geospatial',
    'uber': 'Real-Time Location', 'ticketmaster': 'Inventory & Concurrency',
    'instagram': 'Social & Media', 'pastebin': 'Storage',
    'payment_system': 'Fintech & Reliability', 'ecommerce': 'Full-Stack Design',
    'distributed_cache': 'Caching', 'distributed_message_queue': 'Messaging Infrastructure',
    'search_engine': 'Search & Indexing', 'metrics_logging': 'Observability',
    'stock_exchange': 'Low Latency', 'load_balancer': 'Networking Infrastructure',
}


# ================================================================
# GENERATION FUNCTIONS
# ================================================================
def gen_design(dirname, design_dir, out_dir, tmp):
    parts = dirname.split('_', 1)
    num = parts[0]
    key = parts[1] if len(parts) > 1 else dirname

    md_path = design_dir / 'design.md'
    if not md_path.exists():
        print(f'  SKIP {dirname}: no design.md')
        return

    content = md_path.read_text(encoding='utf-8', errors='replace')
    title_match = re.search(r'^#\s+Design:\s*(.+)', content, re.MULTILINE)
    title = title_match.group(1).strip() if title_match else key.replace('_', ' ').title()

    doc = create_doc()
    add_page_numbers(doc)
    category = CATEGORIES.get(key, 'System Design')
    add_cover(doc, title, 'System Design Document', category)
    doc.add_page_break()

    toc_heading = doc.add_heading('Table of Contents', level=1)
    add_toc(doc)
    doc.add_page_break()

    diag_path = None
    if key in DD:
        dtitle, comps, conns = DD[key]
        diag_path = tmp / f'{key}_hld.png'
        try:
            render_diagram(dtitle, comps, conns, diag_path)
        except Exception as e:
            print(f'  WARN diagram failed for {key}: {e}')
            diag_path = None

    parse_md(doc, content, diag_path)

    doc.add_page_break()
    doc.add_heading('Monitoring & Observability', level=1)
    extra = EXTRA.get(key, DEF_EXTRA)
    metrics = extra.get('monitoring', DEF_EXTRA['monitoring'])
    p = doc.add_paragraph('Key metrics to track for this system:')
    for m in metrics:
        lp = doc.add_paragraph(style='List Bullet')
        _add_runs(lp, m)

    doc.add_heading('Security Considerations', level=1)
    secs = extra.get('security', DEF_EXTRA['security'])
    p = doc.add_paragraph('Critical security measures:')
    for s in secs:
        lp = doc.add_paragraph(style='List Bullet')
        _add_runs(lp, s)

    out_name = f'{num}_{title.replace("/", "-").replace(" ", "_")}.docx'
    out_path = out_dir / out_name
    doc.save(str(out_path))
    print(f'  OK  {out_name}')


def gen_fundamental(dirname, fund_dir, out_dir, tmp):
    parts = dirname.split('_', 1)
    num = parts[0]
    key = parts[1] if len(parts) > 1 else dirname
    nice = key.replace('_', ' ').title()

    doc = create_doc()
    add_page_numbers(doc)
    add_cover(doc, nice, 'System Design Fundamentals', 'Core Concepts')
    doc.add_page_break()

    toc_heading = doc.add_heading('Table of Contents', level=1)
    add_toc(doc)
    doc.add_page_break()

    diag_path = None
    if key in FD:
        dtitle, comps, conns = FD[key]
        diag_path = tmp / f'fund_{key}_diagram.png'
        try:
            render_diagram(dtitle, comps, conns, diag_path)
        except Exception as e:
            print(f'  WARN diagram failed for {key}: {e}')
            diag_path = None

    file_order = ['concepts.md', 'patterns.md', 'cheatsheet.md']
    section_names = {'concepts.md': 'Concepts', 'patterns.md': 'Patterns',
                     'cheatsheet.md': 'Quick Reference Cheatsheet'}

    for fname in file_order:
        fpath = fund_dir / fname
        if not fpath.exists():
            continue
        content = fpath.read_text(encoding='utf-8', errors='replace')
        sname = section_names.get(fname, fname.replace('.md', '').title())
        doc.add_heading(sname, level=1)

        if fname == 'concepts.md' and diag_path:
            add_image(doc, diag_path, f'{nice} — Architecture Overview')
            doc.add_paragraph()

        parse_md(doc, content, None)
        doc.add_page_break()

    out_name = f'{num}_{nice.replace(" ", "_")}.docx'
    out_path = out_dir / out_name
    doc.save(str(out_path))
    print(f'  OK  {out_name}')


# ================================================================
# MAIN
# ================================================================
def main():
    out_designs = OUT_DIR / 'designs'
    out_funds = OUT_DIR / 'fundamentals'
    out_designs.mkdir(parents=True, exist_ok=True)
    out_funds.mkdir(parents=True, exist_ok=True)
    TEMP_DIR.mkdir(parents=True, exist_ok=True)

    print('=== Generating Design Documents ===')
    for d in sorted(DESIGNS_DIR.iterdir()):
        if d.is_dir():
            print(f'  Processing: {d.name}')
            try:
                gen_design(d.name, d, out_designs, TEMP_DIR)
            except Exception as e:
                print(f'  ERROR {d.name}: {e}')

    print('\n=== Generating Fundamental Documents ===')
    for d in sorted(FUND_DIR.iterdir()):
        if d.is_dir():
            print(f'  Processing: {d.name}')
            try:
                gen_fundamental(d.name, d, out_funds, TEMP_DIR)
            except Exception as e:
                print(f'  ERROR {d.name}: {e}')

    if TEMP_DIR.exists():
        shutil.rmtree(str(TEMP_DIR), ignore_errors=True)

    print(f'\nDone! Documents saved to: {OUT_DIR}')


if __name__ == '__main__':
    main()
