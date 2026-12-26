"""Rebuild table rows from ruling lines: vertical lines bound columns (and header spans),
horizontal lines bound the row groups that a centred label such as '남자' belongs to."""
import pymupdf

TOLERANCE = 1.5


def _ruling_lines(drawings, bbox):
    vertical, horizontal = [], []  # (x, y0, y1), (y, x0, x1)
    area = pymupdf.Rect(bbox) + (-2, -2, 2, 2)
    for drawing in drawings:
        for item in drawing["items"]:
            if item[0] == "l":
                a, b = item[1], item[2]
                rect = pymupdf.Rect(min(a.x, b.x), min(a.y, b.y), max(a.x, b.x), max(a.y, b.y))
            elif item[0] == "re":
                rect = item[1]
            else:
                continue
            # ruling lines may overshoot the detected table box, so clip instead of requiring containment
            if rect.x1 < area.x0 or rect.x0 > area.x1 or rect.y1 < area.y0 or rect.y0 > area.y1:
                continue
            if rect.width <= TOLERANCE < rect.height:
                vertical.append((rect.x0, rect.y0, rect.y1))
            elif rect.height <= TOLERANCE < rect.width:
                horizontal.append((rect.y0, rect.x0, rect.x1))
    return vertical, horizontal


def _merge(values):
    merged = []
    for v in sorted(values):
        if not merged or v - merged[-1] > 3:
            merged.append(v)
    return merged


def _text_lines(words):
    lines = []  # [(y_center, [word])]
    for w in sorted(words, key=lambda w: ((w[1] + w[3]) / 2, w[0])):
        y = (w[1] + w[3]) / 2
        if lines and y - lines[-1][0] < 4:
            lines[-1][1].append(w)
        else:
            lines.append((y, [w]))
    return lines


def ruled_rows(page, bbox, drawings=None):
    """Rows of cell strings, or None when the table has too few ruling lines to trust."""
    vertical, horizontal = _ruling_lines(page.get_drawings() if drawings is None else drawings, bbox)
    box = pymupdf.Rect(bbox)
    edges = _merge([box.x0, box.x1] + [x for x, _, _ in vertical])
    if len(edges) < 4:
        return None
    columns = list(zip(edges, edges[1:]))
    words = [w for w in page.get_text("words") if box.contains(pymupdf.Point((w[0] + w[2]) / 2, (w[1] + w[3]) / 2))]
    words = [w for w in words if w[4] not in ("보건복지부,", "2025")]  # publisher stamp inside table boxes
    rows, ys = [], []
    for y, line in _text_lines(words):
        borders = [edges[0]] + [e for e in edges[1:-1] if any(abs(x - e) <= 3 and a - 1 <= y <= b + 1 for x, a, b in vertical)] + [edges[-1]]
        row = [""] * len(columns)
        for left, right in zip(borders, borders[1:]):
            text = " ".join(w[4] for w in sorted(line, key=lambda w: w[0]) if left <= (w[0] + w[2]) / 2 < right)
            for j, (x0, x1) in enumerate(columns):
                if text and left <= (x0 + x1) / 2 < right:
                    row[j] = text
        rows.append(row)
        ys.append(y)
    # a label in the first column applies to every line between the horizontal lines around it
    centre = sum(columns[0]) / 2
    separators = sorted(y for y, x0, x1 in horizontal if x0 <= centre <= x1)
    groups = [sum(s < y for s in separators) for y in ys]
    labels = {}
    for row, group in zip(rows, groups):
        if row[0]:
            labels.setdefault(group, []).append(row[0])
    for row, group in zip(rows, groups):
        row[0] = " ".join(dict.fromkeys(labels.get(group, [])))
    rows = [r for r in rows if any(r[1:])]  # lines that held only a group label
    # a stray ruling line can split one column into two identical ones
    keep = [j for j in range(len(columns)) if j == 0 or any(r[j] != r[j - 1] for r in rows)]
    return [[r[j] for j in keep] for r in rows] or None
