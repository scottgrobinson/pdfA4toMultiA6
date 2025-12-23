#!/usr/bin/env python3
# make_4up_with_corners.py
# - Reorders pages for duplex 4-up so each mini page backs onto its next page
# - Places 4 reduced originals on A4 (portrait) per side
# - Draws trim/corner marks for easy cutting
#
# Print settings: A4, duplex on, flip on short edge, scale 100% (Actual)

import sys
import math
import fitz  # PyMuPDF

# A4 portrait in points
A4_W = 595.275590551  # 210 mm
A4_H = 841.88976378   # 297 mm

def pad_to_multiple(n, m):
    return n if n % m == 0 else n + (m - (n % m))

def duplex_block_order(n_pages):
    """
    Build order in blocks of 8:
      Front: 1,3,5,7
      Back:  2,4,6,8
    Then 9..16, etc. Return zero-based indices and padded length.
    """
    padded = pad_to_multiple(n_pages, 8)
    seq = []
    for base in range(1, padded + 1, 8):
        front = [base + 0, base + 2, base + 4, base + 6]
        back  = [base + 1, base + 3, base + 5, base + 7]
        seq.extend([p - 1 for p in front])
        seq.extend([p - 1 for p in back])
    return seq, padded

def place_page_scaled(page, src_doc, src_index, rect):
    """
    Place src page content into rect on destination page, uniformly scaled.
    rect is a fitz.Rect in destination coordinates.
    """
    if src_index < 0 or src_index >= len(src_doc):
        return
    src = src_doc[src_index]
    sw, sh = src.rect.width, src.rect.height
    # Fit src into rect, preserving aspect
    scale = min(rect.width / sw, rect.height / sh)
    w = sw * scale
    h = sh * scale
    # Center within rect
    x0 = rect.x0 + (rect.width - w) / 2.0
    y0 = rect.y0 + (rect.height - h) / 2.0
    dest = fitz.Rect(x0, y0, x0 + w, y0 + h)
    page.show_pdf_page(dest, src_doc, src.number)

def draw_trim_marks(page, rect, mark_len=10, stroke=0.8, bleed_out=0):
    """
    Draw trim/corner marks around rect.
    Compatible with PyMuPDF 1.26+ (uses Shape).
    """
    shape = page.new_shape()
    x0, y0, x1, y1 = rect.x0, rect.y0, rect.x1, rect.y1

    # Top-left
    shape.draw_line(fitz.Point(x0 - mark_len - bleed_out, y0), fitz.Point(x0 - bleed_out, y0))
    shape.draw_line(fitz.Point(x0, y0 - mark_len - bleed_out), fitz.Point(x0, y0 - bleed_out))
    # Top-right
    shape.draw_line(fitz.Point(x1 + bleed_out, y0), fitz.Point(x1 + mark_len + bleed_out, y0))
    shape.draw_line(fitz.Point(x1, y0 - mark_len - bleed_out), fitz.Point(x1, y0 - bleed_out))
    # Bottom-left
    shape.draw_line(fitz.Point(x0 - mark_len - bleed_out, y1), fitz.Point(x0 - bleed_out, y1))
    shape.draw_line(fitz.Point(x0, y1 + bleed_out), fitz.Point(x0, y1 + mark_len + bleed_out))
    # Bottom-right
    shape.draw_line(fitz.Point(x1 + bleed_out, y1), fitz.Point(x1 + mark_len + bleed_out, y1))
    shape.draw_line(fitz.Point(x1, y1 + bleed_out), fitz.Point(x1, y1 + mark_len + bleed_out))

    # Finalize drawing
    shape.finish(color=(0, 0, 0), width=stroke)
    shape.commit()

def build_quadrants(margin=12):
    """
    Return the 4 rectangles for 2x2 grid on A4 portrait.
    Order: TL, TR, BL, BR
    margin applies inside each quadrant.
    """
    half_w = A4_W / 2.0
    half_h = A4_H / 2.0
    # Raw quadrants
    TL = fitz.Rect(0,         0,         half_w, half_h)
    TR = fitz.Rect(half_w,    0,         A4_W,   half_h)
    BL = fitz.Rect(0,         half_h,    half_w, A4_H)
    BR = fitz.Rect(half_w,    half_h,    A4_W,   A4_H)
    quads = [TL, TR, BL, BR]
    # Apply inner margins
    inset = []
    for r in quads:
        inset.append(fitz.Rect(r.x0 + margin, r.y0 + margin, r.x1 - margin, r.y1 - margin))
    return inset

def render_four_up_with_marks(src_path, out_path, margin=12, mark_len=10, stroke=0.8):
    src = fitz.open(src_path)
    n = len(src)

    order, padded = duplex_block_order(n)
    # Each output page uses 4 indices
    # order length is padded, but if an index >= n we treat it as blank

    out = fitz.open()
    quads = build_quadrants(margin=margin)

    # Process in groups of 4
    for i in range(0, len(order), 4):
        group = order[i:i+4]
        page = out.new_page(width=A4_W, height=A4_H)
        for slot, idx in enumerate(group):
            rect = quads[slot]
            # draw marks around the intended content area
            draw_trim_marks(page, rect, mark_len=mark_len, stroke=stroke, bleed_out=0)
            # place scaled content if valid
            if 0 <= idx < n:
                place_page_scaled(page, src, idx, rect)
            # else leave blank slot with marks only

    out.save(out_path)
    out.close()
    src.close()

def main():
    if len(sys.argv) != 3:
        print("Usage: python make_4up_with_corners.py input.pdf output.pdf")
        sys.exit(1)
    in_pdf = sys.argv[1]
    out_pdf = sys.argv[2]
    render_four_up_with_marks(in_pdf, out_pdf, margin=12, mark_len=12, stroke=0.8)
    print(f"Wrote: {out_pdf}")
    print("Print A4, duplex on, flip on short edge, scale 100% (Actual).")

if __name__ == "__main__":
    main()

