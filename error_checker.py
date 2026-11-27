"""
================================================================================
 LEXICAL ERROR REPORTER
 Course: Compiler Construction - Section B
================================================================================

Runs the lexer and reports ONLY lexical errors, grouped into the 5 categories:
  1. Illegal Character
  2. Invalid Identifier
  3. Unterminated (String/Character) Literal
  4. Invalid Comment
  5. Exceeding Limit  (numeric constant OR identifier name too long)
"""

import sys
from lexer import tokenize, IDENTIFIER_MAX_LENGTH, INT_MIN, INT_MAX, FLOAT_MIN, FLOAT_MAX


ERROR_DESCRIPTIONS = {
    "ERROR: ILLEGAL_CHARACTER": "Character is not part of the language's alphabet.",
    "ERROR: INVALID_IDENTIFIER": "Identifier does not match $letter(letter|digit)*digit.",
    "ERROR: UNTERMINATED_LITERAL": "A \" literal was opened but never closed.",
    "ERROR: INVALID_COMMENT": "'#' must be the first symbol on its line; found after other code.",
}


def _exceeding_limit_message(lexeme):
    """EXCEEDING_LIMIT covers two different situations -- tell them apart
       by looking at the lexeme itself (identifiers start with '$')."""
    if lexeme.startswith("$"):
        return (f"Identifier name exceeds the standard limit of "
                f"{IDENTIFIER_MAX_LENGTH} characters (after '$').")
    if "." in lexeme:
        return f"Number exceeds standard float range ({FLOAT_MIN:.3g} to {FLOAT_MAX:.3g})."
    return f"Number exceeds standard int range ({INT_MIN} to {INT_MAX})."


def describe(token):
    if token.class_part == "ERROR: EXCEEDING_LIMIT":
        return _exceeding_limit_message(token.lexeme)
    return ERROR_DESCRIPTIONS.get(token.class_part, "Unclassified lexical error.")


def find_errors(tokens):
    return [t for t in tokens if t.class_part.startswith("ERROR")]


def print_error_report(tokens):
    errors = find_errors(tokens)

    print("=" * 80)
    print("LEXICAL ERROR REPORT")
    print("=" * 80)

    if not errors:
        print("No lexical errors found.")
        return

    header = f"{'LINE':<6}{'LEXEME':<20}{'ERROR TYPE':<28}{'MESSAGE'}"
    print(header)
    print("-" * 80)

    counts = {}
    for t in errors:
        print(f"{t.line:<6}{t.lexeme!r:<20}{t.class_part:<28}{describe(t)}")
        counts[t.class_part] = counts.get(t.class_part, 0) + 1

    print("-" * 80)
    print(f"Total errors found: {len(errors)}")
    print()
    print("Breakdown by category:")
    for err_type, count in counts.items():
        print(f"  - {err_type:<28} x{count}")


if __name__ == "__main__":
    filename = sys.argv[1] if len(sys.argv) > 1 else "src.txt"

    try:
        with open(filename, "r", encoding="utf-8") as f:
            src = f.read()
    except FileNotFoundError:
        print(f"ERROR: Source file '{filename}' not found.")
        sys.exit(1)

    all_tokens = tokenize(src)
    print_error_report(all_tokens)