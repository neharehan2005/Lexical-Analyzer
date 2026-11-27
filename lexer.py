"""
================================================================================
 LEXICAL ANALYZER
 Course: Compiler Construction - Section B
================================================================================
"""

import sys


# ============================================================================
# 1. TOKEN OBJECT
# ============================================================================

class Token:
    __slots__ = ("lexeme", "class_part", "line")

    def __init__(self, lexeme, class_part, line):
        self.lexeme = lexeme
        self.class_part = class_part
        self.line = line

    def __repr__(self):
        return f"<{self.line:>3} | {self.lexeme!r:<24} | {self.class_part}>"


# ============================================================================
# 2. KEYWORD MAPPINGS & TRIE
# ============================================================================

KEYWORDS = {
    "begin":     "begin",
    "end":       "end",
    "declare":   "declare",
    "as":        "as",
    "set":       "set",
    "to":        "to",
    "array":     "array",
    "of":        "of",
    "show":      "show",
    "ask":       "ask",
    "with":      "with",
    "repeat":    "repeat",
    "while":     "while",
    "if":        "if",
    "otherwise": "otherwise",
    "task":      "task",
    "return":    "return",
    "at":        "at",

    "number":    "Data Type",
    "text":      "Data Type",
    "truth":     "Data Type",

    "true":      "Truth_literal",
    "false":     "Truth_literal",
    "unknown":   "Truth_literal",
}


def _build_trie(words):
    root = {}
    for word, value in words.items():
        node = root
        for ch in word:
            node = node.setdefault(ch, {})
        node["$"] = value
    return root


KEYWORD_TRIE = _build_trie(KEYWORDS)


# ============================================================================
# 3. OPERATORS & SPECIAL CHARACTERS
# ============================================================================

TWO_CHAR_OPERATORS = {
    "++": "++",
    "--": "--",
    "<=": "<=",
    ">=": ">=",
    "&&": "&&",
    "||": "||",
}

ONE_CHAR_OPERATORS = {
    "+": "+",
    "-": "-",
    "*": "*",
    "/": "/",
    "%": "%",
    "<": "<",
    ">": ">",
    "!": "!",
    "=": "=",
}

SPECIAL_CHARACTERS = {
    "{": "{",
    "}": "}",
    "(": "(",
    ")": ")",
    ":": ":",
    ";": ";",
    "?": "?",
    "_": "_",
    "[": "[",
    "]": "]",
    ",": ",",
}


# ============================================================================
# 4. STANDARD LIMITS  (used only for the "Exceeding Limit" error)
# ============================================================================

IDENTIFIER_MAX_LENGTH = 20              # chars allowed AFTER the '$'

INT_MIN, INT_MAX = -2147483648, 2147483647          # standard 32-bit int
FLOAT_MIN, FLOAT_MAX = -3.4028235e38, 3.4028235e38  # standard 32-bit float


# ============================================================================
# 5. PREPROCESSING
# ============================================================================

def preprocess(source_text):
    """Only trims whitespace now — comments are handled inside tokenize()
    so that an invalid (mid-line) comment can be flagged as an error."""
    cleaned_lines = []
    for raw_line in source_text.splitlines():
        line = raw_line.rstrip("\n")
        line = line.strip()
        cleaned_lines.append(line)
    return cleaned_lines


# ============================================================================
# 6. STATE-MACHINE FUNCTIONS
# ============================================================================

def scan_word(line, i):
    start = i
    node = KEYWORD_TRIE
    n = len(line)

    while i < n and line[i].isalpha() and line[i] in node:
        node = node[line[i]]
        i += 1

    while i < n and (line[i].isalnum() or line[i] == "_"):
        i += 1

    lexeme = line[start:i]
    value = KEYWORDS.get(lexeme)

    if value is not None:
        return (lexeme, value), i

    return (lexeme, "ERROR: ILLEGAL_CHARACTER"), i


def scan_identifier(line, i):
    """$  letter  (letter|digit)*  digit      -- per spec RE
       Also enforces the standard identifier length limit."""
    start = i
    n = len(line)

    i += 1  # consume '$'

    if i >= n or not line[i].isalpha():
        lexeme = line[start:i]
        return (lexeme, "ERROR: INVALID_IDENTIFIER"), i

    i += 1
    state = "S2"  # last char seen was a letter

    while i < n and (line[i].isalpha() or line[i].isdigit()):
        state = "S3" if line[i].isdigit() else "S2"
        i += 1

    lexeme = line[start:i]

    if state != "S3":
        # shape doesn't end in a digit -> fails the spec's RE
        return (lexeme, "ERROR: INVALID_IDENTIFIER"), i

    # Shape is valid per RE -- now check the length limit separately
    name_length = len(lexeme) - 1  # exclude the leading '$'
    if name_length > IDENTIFIER_MAX_LENGTH:
        return (lexeme, "ERROR: EXCEEDING_LIMIT"), i

    return (lexeme, "Identifier"), i


def scan_number(line, i):
    """Digits, optional .digits -- then range-checked against the
       standard int/float limits depending on whether it's whole or decimal."""
    start = i
    n = len(line)

    while i < n and line[i].isdigit():
        i += 1

    is_float = False
    if i < n and line[i] == "." and i + 1 < n and line[i + 1].isdigit():
        is_float = True
        i += 1
        while i < n and line[i].isdigit():
            i += 1

    lexeme = line[start:i]

    try:
        if is_float:
            value = float(lexeme)
            if value < FLOAT_MIN or value > FLOAT_MAX:
                return (lexeme, "ERROR: EXCEEDING_LIMIT"), i
        else:
            value = int(lexeme)
            if value < INT_MIN or value > INT_MAX:
                return (lexeme, "ERROR: EXCEEDING_LIMIT"), i
    except ValueError:
        pass  # shouldn't happen given the digit-only scan above

    return (lexeme, "Number_literal"), i


def scan_text(line, i):
    start = i
    n = len(line)

    i += 1  # consume opening quote

    while i < n and line[i] != '"':
        i += 1

    if i < n and line[i] == '"':
        i += 1
        lexeme = line[start:i]
        return (lexeme, "Text_literal"), i

    lexeme = line[start:i]
    return (lexeme, "ERROR: UNTERMINATED_LITERAL"), i


def scan_comment(line, i):
    """A '#' is a VALID comment only when nothing but whitespace precedes
       it on the line (preprocess() has already stripped leading spaces,
       so that means i == 0). Anything else -> invalid comment."""
    lexeme = line[i:]  # '#' plus everything after it on this line

    if i == 0:
        return (lexeme, "COMMENT_VALID"), len(line)

    return (lexeme, "ERROR: INVALID_COMMENT"), len(line)


def scan_symbol(line, i):
    two = line[i:i + 2]

    if two in TWO_CHAR_OPERATORS:
        return (two, TWO_CHAR_OPERATORS[two]), i + 2

    c = line[i]

    if c in ONE_CHAR_OPERATORS:
        return (c, ONE_CHAR_OPERATORS[c]), i + 1

    if c in SPECIAL_CHARACTERS:
        return (c, SPECIAL_CHARACTERS[c]), i + 1

    return (c, "ERROR: ILLEGAL_CHARACTER"), i + 1


# ============================================================================
# 7. DRIVER
# ============================================================================

def tokenize(source_text):
    tokens = []
    lines = preprocess(source_text)

    for line_no, line in enumerate(lines, start=1):
        i = 0
        n = len(line)

        while i < n:
            c = line[i]

            if c.isspace():
                i += 1
                continue

            if c == "#":
                tok, i = scan_comment(line, i)
                if tok[1] == "COMMENT_VALID":
                    continue  # valid comment -> no token emitted at all
                # invalid comment -> falls through, gets appended below

            elif c == "$":
                tok, i = scan_identifier(line, i)

            elif c.isdigit():
                tok, i = scan_number(line, i)

            elif c == '"':
                tok, i = scan_text(line, i)

            elif c.isalpha():
                tok, i = scan_word(line, i)

            else:
                tok, i = scan_symbol(line, i)

            tokens.append(Token(tok[0], tok[1], line_no))

    return tokens


# ============================================================================
# 8. PRINTING
# ============================================================================

def print_tokens(tokens):
    header = f"{'LINE':<6}{'LEXEME':<28}{'CLASS PART'}"
    print(header)
    print("-" * 70)
    for t in tokens:
        print(f"{t.line:<6}{t.lexeme!r:<28}{t.class_part}")


# ============================================================================
# 9. RUN
# ============================================================================

if __name__ == "__main__":
    filename = sys.argv[1] if len(sys.argv) > 1 else "src.txt"

    try:
        with open(filename, "r", encoding="utf-8") as f:
            src = f.read()
    except FileNotFoundError:
        print(f"ERROR: Source file '{filename}' not found.")
        print("Make sure the .txt file is in the same folder as lexer.py.")
        sys.exit(1)

    all_tokens = tokenize(src)
    print_tokens(all_tokens)