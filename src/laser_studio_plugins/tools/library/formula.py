"""Formulas of the models described by a file (see drawing.py): "min(height_front, height_back) - 2 * thickness".

The library can be downloaded: a formula is read by the small analyser below, never run as code. It knows numbers, names
(settings and values of the model), + - * /, brackets, comparisons (1 if true, otherwise 0) and FUNCTIONS; nothing
else exists. No power, no text, no attribute: the cost of a formula only depends on its length, which is bounded.
Without Qt.
"""
import math
import operator
import re

MAX_LENGTH = 300             # characters of a formula
MAX_DEPTH = 20               # nested brackets, calls or signs

_TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d+)?)|([A-Za-z_][A-Za-z0-9_]*)|(<=|>=|==|!=|[-+*/(),<>]))", re.ASCII)
NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,39}", re.ASCII)

# name -> (calculation, fewest arguments, most arguments). Angles in degrees.
FUNCTIONS = {
    "min": (min, 2, 10),
    "max": (max, 2, 10),
    "round": (round, 1, 1),
    "floor": (math.floor, 1, 1),
    "ceil": (math.ceil, 1, 1),
    "abs": (abs, 1, 1),
    "sqrt": (math.sqrt, 1, 1),
    "sin": (lambda angle: math.sin(math.radians(angle)), 1, 1),
    "cos": (lambda angle: math.cos(math.radians(angle)), 1, 1),
}
_COMPARISONS = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge, "==": operator.eq,
                "!=": operator.ne}
_ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv}


class DrawingError(ValueError):
    """The description of a model is wrong. `code`: reason, translated by "library.drawing.err.<code>"; `detail`: where,
    and what (fills {detail}).
    """

    def __init__(self, code, detail):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = str(detail)


class NewerToolError(DrawingError):
    """The description uses a tool or a function this version does not have: the model is more recent."""

    def __init__(self, detail):
        super().__init__("newer", detail)


class Formula:
    """A formula read once, computed for each set of values. `cost`: number of operations of a calculation."""

    def __init__(self, source, names, where):
        """Read a formula.

        Args:
            source: number, or text of the formula.
            names: names which may be used.
            where: place in the description, for the messages.

        Raises:
            DrawingError: "formula" (cannot be read), "name" (unknown name), "number" or "limit".
            NewerToolError: unknown function.
        """
        self.where = where
        self.cost = 0
        self._names = names
        if isinstance(source, str):
            self.text = source
            if len(source) > MAX_LENGTH:
                raise DrawingError("limit", f"{where} ({len(source)} > {MAX_LENGTH})")
            self._tokens = self._split(source)
            self._tree = self._comparison(0)
            if self._tokens:
                raise self._error()
        elif isinstance(source, (int, float)) and not isinstance(source, bool):
            self.text = str(source)[:40]
            self._tree = self._number(source)
        else:
            raise DrawingError("formula", where)

    def _error(self, code="formula"):
        return DrawingError(code, f"{self.where}: {self.text}")

    def _split(self, source):
        tokens, position, end = [], 0, len(source.rstrip())
        while position < end:
            match = _TOKEN.match(source, position)
            if match is None:
                raise self._error()
            tokens.append(match.groups())
            position = match.end()
        return tokens[::-1]                  # the next one is the last of the list

    def _next_is(self, *symbols):
        return bool(self._tokens) and self._tokens[-1][2] in symbols

    def _expect(self, symbol):
        if not self._next_is(symbol):
            raise self._error()
        self._tokens.pop()

    def _node(self, *node):
        self.cost += 1
        return node

    def _number(self, value):
        try:
            number = float(value)
        except OverflowError:
            number = math.inf
        if not math.isfinite(number):
            raise self._error("number")
        return self._node("number", number)

    def _comparison(self, depth):
        if depth > MAX_DEPTH:
            raise self._error("limit")
        left = self._sum(depth)
        if self._next_is(*_COMPARISONS):
            symbol = self._tokens.pop()[2]
            left = self._node("compare", _COMPARISONS[symbol], left, self._sum(depth))
        return left

    def _sum(self, depth):
        left = self._product(depth)
        while self._next_is("+", "-"):
            symbol = self._tokens.pop()[2]
            left = self._node("compute", _ARITHMETIC[symbol], left, self._product(depth))
        return left

    def _product(self, depth):
        left = self._factor(depth)
        while self._next_is("*", "/"):
            symbol = self._tokens.pop()[2]
            left = self._node("compute", _ARITHMETIC[symbol], left, self._factor(depth))
        return left

    def _factor(self, depth):
        if not self._tokens or depth > MAX_DEPTH:
            raise self._error("limit" if self._tokens else "formula")
        number, name, symbol = self._tokens.pop()
        if number is not None:
            return self._number(number)
        if symbol == "-":
            return self._node("negative", self._factor(depth + 1))
        if symbol == "(":
            inside = self._comparison(depth + 1)
            self._expect(")")
            return inside
        if name is None:
            raise self._error()
        if self._next_is("("):
            return self._call(name, depth)
        if name not in self._names:
            raise DrawingError("name", f"{self.where}: {name[:40]}")
        return self._node("name", name)

    def _call(self, name, depth):
        if name not in FUNCTIONS:
            raise NewerToolError(f"{self.where}: {name[:40]}()")
        self._expect("(")
        arguments = [self._comparison(depth + 1)]
        while self._next_is(","):
            self._tokens.pop()
            arguments.append(self._comparison(depth + 1))
        self._expect(")")
        function, fewest, most = FUNCTIONS[name]
        if not fewest <= len(arguments) <= most:
            raise self._error()
        return self._node("call", function, arguments)

    def compute(self, values):
        """Result for these values.

        Args:
            values: {name: number}, with every name given to the constructor.

        Returns:
            A finite float.

        Raises:
            DrawingError: "number", division by zero, root of a negative number or number too large.
        """
        try:
            return self._compute(self._tree, values)
        except (ArithmeticError, ValueError) as e:          # ValueError: sqrt(-1)
            raise self._error("number") from e

    def _compute(self, node, values):
        kind = node[0]
        if kind == "number":
            return node[1]
        if kind == "name":
            return values[node[1]]
        if kind == "negative":
            return -self._compute(node[1], values)
        if kind == "call":
            result = float(node[1](*[self._compute(argument, values) for argument in node[2]]))
        else:
            result = float(node[1](self._compute(node[2], values), self._compute(node[3], values)))
        if not math.isfinite(result):
            raise OverflowError
        return result
