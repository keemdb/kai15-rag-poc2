import pymupdf

from rag.tables import ruled_rows


def test_centred_group_label_applies_to_every_row_of_its_group():
    doc = pymupdf.open()
    page = doc.new_page()
    for x in (50, 110, 170, 230):
        page.draw_line((x, 80), (x, 200))
    for y in (80, 100, 150, 200):  # header, group M, group F
        page.draw_line((50, y), (230, y))
    cells = [(60, 93, "sex"), (120, 93, "age"), (180, 93, "mg"),
             (60, 128, "M"), (120, 113, "9-11"), (180, 113, "800"), (120, 128, "19-29"), (180, 128, "650"),
             (120, 143, "30-49"), (180, 143, "640"),
             (60, 178, "F"), (120, 163, "9-11"), (180, 163, "700"), (120, 193, "19-29"), (180, 193, "500")]
    for x, y, text in cells:
        page.insert_text((x, y), text)

    rows = ruled_rows(page, (50, 80, 230, 200))

    assert rows[0] == ["sex", "age", "mg"]
    assert rows[1:] == [["M", "9-11", "800"], ["M", "19-29", "650"], ["M", "30-49", "640"],
                        ["F", "9-11", "700"], ["F", "19-29", "500"]]
