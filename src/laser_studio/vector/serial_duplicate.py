"""Series duplication in the vector editor: pure logic (without Qt), testable alone.

A "copy" is the list of selected objects (cutting contour, engraving, text...). Copy 0 is the original, the
others are clones of it. Each copy can receive its own text (a first name), then the copies are arranged in a
grid (see `layout_grid`) or by automatic nesting (see vector/nesting_apply.py and controllers/layout.py,
open_serial_duplicate).

The functions receive `clone(obj)` and `bounds(obj)` as parameters: `bounds` returns the world bounding rectangle
(xmin, ymin, xmax, ymax), Y upwards, or None if the object has no path.
"""
import math

from laser_studio.vector import text_fields

MAX_COPIES = 500
_EPS = 0.01          # tolérance (mm) pour décider qu'un texte dépasse du contour


def parse_names(text):
    """One line = one copy. Empty lines are ignored, leading / trailing spaces removed.

    Args:
        text: one name per line, None accepted.

    Returns:
        The list of names.
    """
    return [line.strip() for line in str(text or "").splitlines() if line.strip()]


def copy_count(names, count):
    """Number of copies: that of the name list if it is not empty, otherwise `count`.

    Args:
        names: name list.
        count: requested number.

    Returns:
        Number of copies, within 1..`MAX_COPIES`.
    """
    n = len(names) if names else int(count)
    return max(1, min(n, MAX_COPIES))


def default_columns(n):
    """Columns of a roughly square grid.

    Args:
        n: number of copies.

    Returns:
        Number of columns.
    """
    return max(1, int(math.ceil(math.sqrt(max(1, n)))))


def union_bounds(boxes):
    """Bounding rectangle of several rectangles (Nones are ignored); None if there is none.

    Args:
        boxes: (xmin, ymin, xmax, ymax) rectangles or None.

    Returns:
        The common rectangle, or None.
    """
    boxes = [b for b in boxes if b is not None]
    if not boxes:
        return None
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))


def grid_extent(n, cols, cell_w, cell_h, gap_x, gap_y):
    """(width, height) taken by `n` cells arranged in `cols` columns.

    Args:
        n: number of cells.
        cols: number of columns.
        cell_w: cell width.
        cell_h: cell height.
        gap_x: horizontal space.
        gap_y: vertical space.

    Returns:
        (width, height).
    """
    cols = max(1, min(int(cols), n))
    rows = int(math.ceil(n / cols))
    return (cols * cell_w + (cols - 1) * gap_x, rows * cell_h + (rows - 1) * gap_y)


def text_at(copy, index):
    """(text, groups containing it, from the highest to the closest): `index` is the position of the text in the
    copy, or a path (position, position in the group, ...) for a text stored in a group (a library model arrives
    as "Cut" and "Engrave" groups).

    Args:
        copy: objects of a copy.
        index: position, or path of positions, of the text.

    Returns:
        (text object, groups).
    """
    path = index if isinstance(index, (tuple, list)) else (index,)
    parents = []
    obj = copy[path[0]]
    for i in path[1:]:
        parents.append(obj)
        obj = obj.children[i]
    return obj, parents


def set_text(obj, text, bounds, keep_center=True):
    """Replace the text of `obj`. With keep_center, the centre of the text stays in place (the text is anchored by
    its bottom left corner: without this, a longer name would overflow to the right).

    Args:
        obj: text object, modified in place.
        text: new text.
        bounds: function giving the rectangle of an object.
        keep_center: keep the centre in place.
    """
    before = bounds(obj)
    obj.text = text
    if not keep_center or before is None:
        return
    after = bounds(obj)
    if after is None:
        return
    obj.x_mm += (before[0] + before[2]) / 2.0 - (after[0] + after[2]) / 2.0
    obj.y_mm += (before[1] + before[3]) / 2.0 - (after[1] + after[3]) / 2.0


def build_copies(objects, count, *, clone, bounds, text_index=None, names=None, keep_center=True):
    """List of copies; `copies[0]` is the list of original objects (the text is modified in place).

    text_index : position, in `objects`, of the text to personalize (None = no personalization).
    names      : one text per copy (see parse_names). Without names, a text containing {n} is numbered
    (vector/text_fields.py): "N° {n}" becomes "N° 1", "N° 2"…

    Args:
        objects: original objects.
        count: number of copies.
        clone: function copying an object.
        bounds: function giving the rectangle of an object.
        text_index: position of the text to personalize, or None.
        names: one text per copy, or None.
        keep_center: keep the centre of the text in place.

    Returns:
        The list of copies.
    """
    objects = list(objects)
    names = list(names or [])
    if text_index is None:
        names = []
    elif not names and text_fields.has_number(text_at(objects, text_index)[0].text):
        template = text_at(objects, text_index)[0].text
        names = [text_fields.expand(template, number=i + 1) for i in range(copy_count([], count))]
    copies = [objects]
    for _ in range(copy_count(names, count) - 1):
        copies.append([clone(o) for o in objects])
    for copy, name in zip(copies, names):
        obj, parents = text_at(copy, text_index)
        set_text(obj, name, bounds, keep_center)              # dans le repère du groupe : le centre y reste
        for group in parents:
            group.invalidate()
    return copies


def copy_bounds(copy, bounds):
    """Bounding rectangle of a copy; `bounds` gives that of an object.

    Args:
        copy: objects of a copy.
        bounds: function giving the rectangle of an object.

    Returns:
        The rectangle, or None.
    """
    return union_bounds([bounds(o) for o in copy])


def layout_grid(copies, bounds, cols, gap_x, gap_y, upward=True):
    """Arrange the copies in a grid, read left to right. The first one stays in place; the following rows go upwards
    (increasing Y) or downwards. Each cell has the size of the largest copy. Moves the objects (x_mm, y_mm) and
    returns the (width, height) taken.

    Args:
        copies: list of copies, moved in place.
        bounds: function giving the rectangle of an object.
        cols: number of columns.
        gap_x: horizontal space in mm.
        gap_y: vertical space in mm.
        upward: following rows go up.

    Returns:
        (width, height) in mm.
    """
    boxes = [copy_bounds(c, bounds) for c in copies]
    sized = [b for b in boxes if b is not None]
    if not sized:
        return (0.0, 0.0)
    cell_w = max(b[2] - b[0] for b in sized)
    cell_h = max(b[3] - b[1] for b in sized)
    x0, y0 = boxes[0][0], boxes[0][1]
    n = len(copies)
    cols = max(1, min(int(cols), n))
    for i, (copy, box) in enumerate(zip(copies, boxes)):
        if box is None:
            continue
        row, col = divmod(i, cols)
        target_x = x0 + col * (cell_w + gap_x)
        target_y = y0 + (row if upward else -row) * (cell_h + gap_y)
        dx, dy = target_x - box[0], target_y - box[1]
        for obj in copy:
            obj.x_mm += dx
            obj.y_mm += dy
    return grid_extent(n, cols, cell_w, cell_h, gap_x, gap_y)


def overflowing(copies, text_index, bounds, nested_bounds=None):
    """Indices of the copies whose text goes beyond the rest of the design (typically the contour). Without any
    other object than the text, nothing to compare: empty list. `nested_bounds(text, groups)`: world rectangle of
    a text stored in groups (see text_at).

    Args:
        copies: list of copies.
        text_index: position of the text.
        bounds: function giving the rectangle of an object.
        nested_bounds: same for a text stored in groups, or None.

    Returns:
        Indices of the copies.
    """
    top = text_index[0] if isinstance(text_index, (tuple, list)) else text_index
    result = []
    for i, copy in enumerate(copies):
        frame = union_bounds([bounds(o) for j, o in enumerate(copy) if j != top])
        obj, parents = text_at(copy, text_index)
        text = nested_bounds(obj, parents) if parents and nested_bounds else bounds(obj)
        if frame is None or text is None:
            continue
        if (text[0] < frame[0] - _EPS or text[1] < frame[1] - _EPS
                or text[2] > frame[2] + _EPS or text[3] > frame[3] + _EPS):
            result.append(i)
    return result
