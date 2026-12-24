import copy

from pptx import Presentation

_R_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_OFFSET_XPATH = "./p:spPr/a:xfrm/a:off | ./p:grpSpPr/a:xfrm/a:off | ./p:xfrm/a:off"


def remove_slide(prs, index: int) -> None:
    slide_ids = prs.slides._sldIdLst
    items = list(slide_ids)
    item = items[index]
    prs.part.drop_rel(item.rId)
    slide_ids.remove(item)


def remove_shape(shape) -> None:
    element = shape._element
    element.getparent().remove(element)


def set_shape_text(shape, text: str) -> None:
    frame = shape.text_frame
    paragraphs = list(frame.paragraphs)
    first = paragraphs[0]
    for extra in paragraphs[1:]:
        extra._p.getparent().remove(extra._p)
    runs = list(first.runs)
    if runs:
        runs[0].text = text
        for extra in runs[1:]:
            extra._r.getparent().remove(extra._r)
    else:
        first.add_run().text = text


def clone_shape(slide, element, dx: int = 0, dy: int = 0):
    clone = copy.deepcopy(element)
    for node in clone.iter("*"):
        for key in node.attrib:
            if key.startswith(_R_NS):
                raise ValueError("関係(画像・リンク)を持つ図形は複製できません")
    tree = slide.shapes._spTree
    used = [int(value) for value in tree.xpath("//p:cNvPr/@id")]
    next_id = max(used, default=1) + 1
    for offset, node in enumerate(clone.xpath(".//p:cNvPr")):
        node.set("id", str(next_id + offset))
    if dx or dy:
        nodes = clone.xpath(_OFFSET_XPATH)
        if nodes:
            nodes[0].set("x", str(int(nodes[0].get("x")) + dx))
            nodes[0].set("y", str(int(nodes[0].get("y")) + dy))
    tree.insert_element_before(clone, "p:extLst")
    for shape in slide.shapes:
        if shape._element is clone:
            return shape
    raise RuntimeError("複製した図形を見つけられません")


class TemplateLibrary:
    def __init__(self, path) -> None:
        self.prs = Presentation(str(path))
        self.sample_count = len(self.prs.slides)
        self._components: dict[tuple[int, str], object] = {}
        for number, slide in enumerate(self.prs.slides, start=1):
            for shape in slide.shapes:
                self._components[(number, shape.name)] = copy.deepcopy(shape._element)

    def layout(self, name: str):
        for layout in self.prs.slide_layouts:
            if layout.name == name:
                return layout
        raise KeyError(f"レイアウトがありません: {name}")

    def component(self, slide_no: int, name: str):
        key = (slide_no, name)
        if key not in self._components:
            raise KeyError(f"部品がありません: スライド{slide_no} {name}")
        return copy.deepcopy(self._components[key])

    def remove_samples(self) -> None:
        for _ in range(self.sample_count):
            remove_slide(self.prs, 0)



def _strip_ext(element) -> None:
    for ext in element.xpath("./a:extLst"):
        element.remove(ext)


def resize_table(frame, rows: int, cols: int) -> None:
    tables = frame._element.xpath(".//a:tbl")
    tbl = tables[0]
    grids = tbl.xpath("./a:tblGrid")
    grid = grids[0]
    while len(grid.xpath("./a:gridCol")) < cols:
        columns = grid.xpath("./a:gridCol")
        extra = copy.deepcopy(columns[-1])
        _strip_ext(extra)
        columns[-1].addnext(extra)
        for tr in tbl.xpath("./a:tr"):
            cells = tr.xpath("./a:tc")
            cells[-1].addnext(copy.deepcopy(cells[-1]))
    while len(grid.xpath("./a:gridCol")) > cols:
        columns = grid.xpath("./a:gridCol")
        grid.remove(columns[-1])
        for tr in tbl.xpath("./a:tr"):
            cells = tr.xpath("./a:tc")
            tr.remove(cells[-1])
    while len(tbl.xpath("./a:tr")) < rows:
        trs = tbl.xpath("./a:tr")
        extra = copy.deepcopy(trs[-1])
        _strip_ext(extra)
        trs[-1].addnext(extra)
    while len(tbl.xpath("./a:tr")) > rows:
        trs = tbl.xpath("./a:tr")
        tbl.remove(trs[-1])

def set_shape_lines(shape, lines: list[str]) -> None:
    set_shape_text(shape, lines[0])
    paragraph = shape.text_frame.paragraphs[0]
    first = paragraph.runs[0]
    props = first._r.rPr
    for line in lines[1:]:
        paragraph.add_line_break()
        run = paragraph.add_run()
        run.text = line
        if props is not None:
            old = run._r.rPr
            if old is not None:
                run._r.remove(old)
            run._r.insert(0, copy.deepcopy(props))
            breaks = paragraph._p.xpath("./a:br")
            last_break = breaks[-1]
            last_break.insert(0, copy.deepcopy(props))
