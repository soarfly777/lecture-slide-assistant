from pptx import Presentation
from pptx.util import Cm

from lsa.template_lib import resize_table


def test_resize_table_grows_and_shrinks(tmp_path):
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    frame = slide.shapes.add_table(3, 3, Cm(1), Cm(1), Cm(9), Cm(3))
    resize_table(frame, 5, 4)
    assert len(frame.table.rows) == 5
    assert len(frame.table.columns) == 4
    assert all(len(row.cells) == 4 for row in frame.table.rows)
    resize_table(frame, 2, 2)
    assert len(frame.table.rows) == 2
    assert all(len(row.cells) == 2 for row in frame.table.rows)
    out = tmp_path / "t.pptx"
    prs.save(str(out))
    assert len(Presentation(str(out)).slides) == 1
    