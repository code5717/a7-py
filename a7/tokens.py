"""
Token types and tokenizer for the A7 programming language.
"""

from enum import Enum, auto
from dataclasses import dataclass
from typing import Optional, List
from .errors import TokenizerError, TokenizerErrorType


# A7 Language limits (matching C implementation)
MAX_IDENTIFIER_LENGTH = 100
MAX_NUMBER_LENGTH = 100
MAX_STRING_LENGTH = 2**15 - 1  # Very large but finite limit


def _is_digit(char) -> bool:
    """ASCII digit test for numeric literals.

    `str.isdigit()` is true for the whole Unicode Nd category, so `x := ٣`
    lexed as an integer literal and decoded to 3. A7 number syntax is ASCII,
    so a non-ASCII digit is a lexical error like any other stray character.
    """
    return char is not None and "0" <= char <= "9"


class TokenType(Enum):
    # Literals
    INTEGER_LITERAL = auto()
    FLOAT_LITERAL = auto()
    STRING_LITERAL = auto()
    CHAR_LITERAL = auto()
    TRUE_LITERAL = auto()
    FALSE_LITERAL = auto()
    NIL_LITERAL = auto()

    # Identifiers and Keywords
    IDENTIFIER = auto()
    BUILTIN_ID = auto()  # @function

    # Keywords
    AND = auto()  # and
    AS = auto()  # as
    BOOL = auto()  # bool
    BREAK = auto()  # break
    CASE = auto()  # case
    CHAR = auto()  # char
    CONTINUE = auto()  # continue
    DEL = auto()  # del (delete)
    DEFER = auto()  # defer
    ELSE = auto()  # else
    ENUM = auto()  # enum
    F32 = auto()  # f32
    F64 = auto()  # f64
    FALL = auto()  # fall
    FALSE = auto()  # false
    FLOAT = auto()  # float
    FN = auto()  # fn
    FOR = auto()  # for
    IF = auto()  # if
    IMPORT = auto()  # import
    IN = auto()  # in
    INT = auto()  # int
    I8 = auto()  # i8
    I16 = auto()  # i16
    I32 = auto()  # i32
    I64 = auto()  # i64
    ISIZE = auto()  # isize
    LET = auto()  # let
    MATCH = auto()  # match
    NEW = auto()  # new
    NIL = auto()  # nil
    NOT = auto()  # not
    OR = auto()  # or
    PUB = auto()  # pub
    REF = auto()  # ref
    RET = auto()  # ret
    STRING = auto()  # string
    STRUCT = auto()  # struct
    TRUE = auto()  # true
    UNION = auto()  # union
    U8 = auto()  # u8
    U16 = auto()  # u16
    U32 = auto()  # u32
    U64 = auto()  # u64
    UINT = auto()  # uint
    USIZE = auto()  # usize
    WHERE = auto()  # where
    WHILE = auto()  # while

    # Operators
    PLUS = auto()  # +
    MINUS = auto()  # -
    MULTIPLY = auto()  # *
    DIVIDE = auto()  # /
    MODULO = auto()  # %

    # Assignment operators
    ASSIGN = auto()  # =
    PLUS_ASSIGN = auto()  # +=
    MINUS_ASSIGN = auto()  # -=
    MULTIPLY_ASSIGN = auto()  # *=
    DIVIDE_ASSIGN = auto()  # /=
    MODULO_ASSIGN = auto()  # %=

    # Comparison operators
    EQUAL = auto()  # ==
    NOT_EQUAL = auto()  # !=
    LESS_THAN = auto()  # <
    LESS_EQUAL = auto()  # <=
    GREATER_THAN = auto()  # >
    GREATER_EQUAL = auto()  # >=

    # Bitwise operators
    BITWISE_AND = auto()  # &
    BITWISE_OR = auto()  # |
    BITWISE_XOR = auto()  # ^
    BITWISE_NOT = auto()  # ~
    LEFT_SHIFT = auto()  # <<
    RIGHT_SHIFT = auto()  # >>

    # Bitwise assignment operators
    BITWISE_AND_ASSIGN = auto()  # &=
    BITWISE_OR_ASSIGN = auto()  # |=
    BITWISE_XOR_ASSIGN = auto()  # ^=
    LEFT_SHIFT_ASSIGN = auto()  # <<=
    RIGHT_SHIFT_ASSIGN = auto()  # >>=

    # Logical operators (handled as keywords)
    LOGICAL_NOT = auto()  # !

    # Punctuation
    SEMICOLON = auto()  # ;
    COLON = auto()  # :
    COMMA = auto()  # ,
    DOT = auto()  # .
    DOT_DOT = auto()  # ..

    # Declaration operators
    DECLARE_CONST = auto()  # ::
    DECLARE_VAR = auto()  # :=

    # Brackets and Parentheses
    LEFT_PAREN = auto()  # (
    RIGHT_PAREN = auto()  # )
    LEFT_BRACKET = auto()  # [
    RIGHT_BRACKET = auto()  # ]
    LEFT_BRACE = auto()  # {
    RIGHT_BRACE = auto()  # }

    # Pointer operators
    ADDRESS_OF = auto()  # &
    DEREFERENCE = auto()  # ptr.* (handled specially)

    # Comments
    COMMENT = auto()  # // or /* */

    # Generic/Template operators
    GENERIC_TYPE = auto()  # $T, $TYPE, $MY_TYPE (generic type parameters)

    # Special tokens
    # NEWLINE = auto()         # \n (significant in A7)
    TERMINATOR = auto()  # "\n" or ";" as Statement terminator
    EOF = auto()  # End of file


@dataclass
class Token:
    """Represents a single token in the A7 language."""

    type: TokenType
    value: str
    line: int
    column: int
    length: int = 0

    def __post_init__(self):
        if self.length == 0:
            self.length = len(self.value)


class Tokenizer:
    """Tokenizes A7 source code into tokens."""

    # Keywords mapping
    KEYWORDS = {
        "and": TokenType.AND,
        "as": TokenType.AS,
        "bool": TokenType.BOOL,
        "break": TokenType.BREAK,
        "case": TokenType.CASE,
        "char": TokenType.CHAR,
        "continue": TokenType.CONTINUE,
        "del": TokenType.DEL,
        "defer": TokenType.DEFER,
        "else": TokenType.ELSE,
        "enum": TokenType.ENUM,
        "f32": TokenType.F32,
        "f64": TokenType.F64,
        "fall": TokenType.FALL,
        "false": TokenType.FALSE,
        "float": TokenType.FLOAT,
        "fn": TokenType.FN,
        "for": TokenType.FOR,
        "if": TokenType.IF,
        "import": TokenType.IMPORT,
        "in": TokenType.IN,
        "int": TokenType.INT,
        "i8": TokenType.I8,
        "i16": TokenType.I16,
        "i32": TokenType.I32,
        "i64": TokenType.I64,
        "isize": TokenType.ISIZE,
        "let": TokenType.LET,
        "match": TokenType.MATCH,
        "new": TokenType.NEW,
        "nil": TokenType.NIL,
        "not": TokenType.NOT,
        "or": TokenType.OR,
        "pub": TokenType.PUB,
        "ref": TokenType.REF,
        "ret": TokenType.RET,
        "string": TokenType.STRING,
        "struct": TokenType.STRUCT,
        "true": TokenType.TRUE,
        "union": TokenType.UNION,
        "u8": TokenType.U8,
        "u16": TokenType.U16,
        "u32": TokenType.U32,
        "u64": TokenType.U64,
        "uint": TokenType.UINT,
        "usize": TokenType.USIZE,
        "where": TokenType.WHERE,
        "while": TokenType.WHILE,
    }

    def __init__(self, source_code: str, filename: Optional[str] = None):
        # Strip a leading UTF-8 BOM (Windows editors often emit one).
        # CR characters are still treated as horizontal whitespace by
        # skip_whitespace; tokenizer tests rely on that legacy behavior.
        if source_code.startswith("﻿"):
            source_code = source_code[1:]
        self.source = source_code
        self.filename = filename
        self.source_lines = source_code.splitlines()
        self.position = 0
        self.line = 1
        self.column = 1
        self.tokens: List[Token] = []

    def current_char(self) -> Optional[str]:
        """Get the current character at position."""
        if self.position >= len(self.source):
            return None
        return self.source[self.position]

    def peek_char(self, offset: int = 1) -> Optional[str]:
        """Peek at character at current position + offset."""
        pos = self.position + offset
        if pos >= len(self.source):
            return None
        return self.source[pos]

    def advance(self) -> Optional[str]:
        """Advance position and return the current character."""
        if self.position >= len(self.source):
            return None

        char = self.source[self.position]
        self.position += 1

        if char == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1

        return char

    def skip_whitespace(self):
        """Skip whitespace characters except newlines. Detect tabs and raise error."""
        while self.current_char() and self.current_char() in " \t\r":
            if self.current_char() == "\t":
                # A7 doesn't support tabs - raise error
                raise TokenizerError.from_type_and_location(
                    TokenizerErrorType.TABS_UNSUPPORTED,
                    self.line,
                    self.column,
                    1,
                    self.filename,
                    self.source_lines,
                    "Tabs '\\t' are unsupported",
                )
            self.advance()

    def tokenize(self) -> List[Token]:
        """Tokenize the source code and return list of tokens."""
        while self.position < len(self.source):
            self.skip_whitespace()

            if self.current_char() is None:
                break

            # Handle newlines as terminators
            if self.current_char() == "\n":
                self._add_token(TokenType.TERMINATOR, "\n", column=self.column)
                self.advance()
                continue

            # Handle comments
            if self._try_comment():
                continue

            # Handle numbers (including leading dot floats like .5)
            if _is_digit(self.current_char()):
                self._tokenize_number()
                continue

            # Handle leading dot float literals (.5, .123, etc.)
            if self.current_char() == "." and _is_digit(self.peek_char()):
                self._tokenize_number()
                continue

            # Handle strings
            if self.current_char() == '"':
                self._tokenize_string()
                continue

            # Handle character literals
            if self.current_char() == "'":
                self._tokenize_char()
                continue

            # Handle identifiers and keywords
            if self.current_char() and (
                self.current_char().isascii()
                and self.current_char().isalpha()
                or self.current_char() == "_"
            ):
                self._tokenize_identifier()
                continue

            # Handle builtin functions (@function)
            if self.current_char() == "@":
                self._tokenize_builtin()
                continue

            # Handle generic types ($TYPE)
            if self.current_char() == "$":
                if self._try_generic_type():
                    continue

            # Handle operators and punctuation
            if self._try_operator():
                continue

            # Unknown character
            raise TokenizerError.from_type_and_location(
                TokenizerErrorType.INVALID_CHARACTER,
                self.line,
                self.column,
                1,
                self.filename,
                self.source_lines,
                f"Unexpected character: '{self.current_char()}'",
            )

        # Add EOF token
        self._add_token(TokenType.EOF, "")
        return self.tokens

    def _add_token(self, token_type: TokenType, value: str, column: int = None):
        """Add a token to the tokens list."""
        # Handle TERMINATOR deduplication
        if token_type == TokenType.TERMINATOR:
            # Don't add if the last token is already a TERMINATOR
            if self.tokens and self.tokens[-1].type == TokenType.TERMINATOR:
                return

        # Use provided column or calculate from current position
        if column is None:
            column = self.column - len(value)
        token = Token(token_type, value, self.line, column)
        self.tokens.append(token)

    def _try_comment(self) -> bool:
        """Try to tokenize a comment. Returns True if successful. Comments are discarded but line counting is preserved."""
        if self.current_char() == "/" and self.peek_char() == "/":
            # Single line comment - consume but don't add token
            while self.current_char() and self.current_char() != "\n":
                self.advance()
            # Leave newline for main tokenizer to handle as TERMINATOR
            return True

        if self.current_char() == "/" and self.peek_char() == "*":
            # Multi-line comment - consume but don't add token. An
            # unterminated /* is a tokenizer error (exit 4).
            start_line = self.line
            start_column = self.column
            self.advance()  # /
            self.advance()  # *

            depth = 1
            while self.current_char() and depth > 0:
                if self.current_char() == "/" and self.peek_char() == "*":
                    self.advance()
                    self.advance()
                    depth += 1
                elif self.current_char() == "*" and self.peek_char() == "/":
                    self.advance()
                    self.advance()
                    depth -= 1
                else:
                    self.advance()
            if depth > 0:
                raise TokenizerError.from_type_and_location(
                    TokenizerErrorType.NOT_CLOSED_COMMENT,
                    start_line,
                    start_column,
                    2,
                    self.filename,
                    self.source_lines,
                )
            return True

        if self.current_char() == "#":
            # Alternative single line comment - consume but don't add token
            while self.current_char() and self.current_char() != "\n":
                self.advance()
            # Leave newline for main tokenizer to handle as TERMINATOR
            return True

        return False

    def _tokenize_number(self):
        """Tokenize integer or float literals."""
        start_pos = self.position
        start_column = self.column
        is_float = False

        # Handle binary numbers (0b)
        if self.current_char() == "0" and self.peek_char() == "b":
            self.advance()  # 0
            self.advance()  # b
            digit_start = self.position
            while self.current_char() and (self.current_char() in "01" or self.current_char() == "_"):
                self.advance()

            # Validate at least one binary digit was consumed (ignoring underscores)
            number_text = self.source[start_pos : self.position]
            if self.position == digit_start or number_text.replace("0b", "").replace("_", "") == "":
                raise TokenizerError.from_type_and_location(
                    TokenizerErrorType.INVALID_BINARY_NUMBER,
                    self.line,
                    start_column,
                    len(number_text),
                    self.filename,
                    self.source_lines,
                    "Binary literal must have at least one digit after '0b'",
                )

            # Check number length limit
            if len(number_text) > MAX_NUMBER_LENGTH:
                raise TokenizerError.from_type_and_location(
                    TokenizerErrorType.TOO_LONG_NUMBER,
                    self.line,
                    start_column,
                    len(number_text),
                    self.filename,
                    self.source_lines,
                )

            self._validate_number(number_text, start_column)
            self._require_number_boundary(number_text, start_column)
            self._add_token(TokenType.INTEGER_LITERAL, number_text, start_column)
            return

        # Handle hexadecimal numbers (0x)
        if self.current_char() == "0" and self.peek_char() == "x":
            self.advance()  # 0
            self.advance()  # x
            digit_start = self.position
            while (
                self.current_char() and (self.current_char() in "0123456789abcdefABCDEF" or self.current_char() == "_")
            ):
                self.advance()

            # Validate at least one hex digit was consumed (ignoring underscores)
            number_text = self.source[start_pos : self.position]
            if self.position == digit_start or number_text.replace("0x", "").replace("_", "") == "":
                raise TokenizerError.from_type_and_location(
                    TokenizerErrorType.INVALID_HEX_NUMBER,
                    self.line,
                    start_column,
                    len(number_text),
                    self.filename,
                    self.source_lines,
                    "Hexadecimal literal must have at least one digit after '0x'",
                )

            # Check number length limit
            if len(number_text) > MAX_NUMBER_LENGTH:
                raise TokenizerError.from_type_and_location(
                    TokenizerErrorType.TOO_LONG_NUMBER,
                    self.line,
                    start_column,
                    len(number_text),
                    self.filename,
                    self.source_lines,
                )

            self._validate_number(number_text, start_column)
            self._require_number_boundary(number_text, start_column)
            self._add_token(TokenType.INTEGER_LITERAL, number_text, start_column)
            return

        # Handle octal numbers (0o)
        if self.current_char() == "0" and self.peek_char() == "o":
            self.advance()  # 0
            self.advance()  # o
            digit_start = self.position
            while self.current_char() and (self.current_char() in "01234567" or self.current_char() == "_"):
                self.advance()

            # Validate at least one octal digit was consumed (ignoring underscores)
            number_text = self.source[start_pos : self.position]
            if self.position == digit_start or number_text.replace("0o", "").replace("_", "") == "":
                raise TokenizerError.from_type_and_location(
                    TokenizerErrorType.INVALID_OCTAL_NUMBER,
                    self.line,
                    start_column,
                    len(number_text),
                    self.filename,
                    self.source_lines,
                    "Octal literal must have at least one digit after '0o'",
                )

            # Check number length limit
            if len(number_text) > MAX_NUMBER_LENGTH:
                raise TokenizerError.from_type_and_location(
                    TokenizerErrorType.TOO_LONG_NUMBER,
                    self.line,
                    start_column,
                    len(number_text),
                    self.filename,
                    self.source_lines,
                )

            self._validate_number(number_text, start_column)
            self._require_number_boundary(number_text, start_column)
            self._add_token(TokenType.INTEGER_LITERAL, number_text, start_column)
            return

        # Handle decimal numbers (including leading dot like .5)
        # First, consume integer part (if present)
        while self.current_char() and (_is_digit(self.current_char()) or self.current_char() == "_"):
            self.advance()

        # Check for decimal point (but not range operator ..)
        if self.current_char() == "." and self.peek_char() != ".":
            is_float = True
            self.advance()  # .
            # Consume fractional part (if present - allows trailing dots like 5.)
            while self.current_char() and (_is_digit(self.current_char()) or self.current_char() == "_"):
                self.advance()

        # Check for scientific notation (e or E followed by optional +/- and digits)
        if self.current_char() and self.current_char() in "eE":
            is_float = True
            self.advance()  # e or E

            # Optional + or - after e/E
            if self.current_char() and self.current_char() in "+-":
                self.advance()

            # Must have at least one digit after e/E (and optional +/-)
            if not _is_digit(self.current_char()):
                raise TokenizerError.from_type_and_location(
                    TokenizerErrorType.INVALID_SCIENTIFIC_NOTATION,
                    self.line,
                    self.column,
                    1,
                    self.filename,
                    self.source_lines,
                )

            # Parse exponent digits
            while self.current_char() and (_is_digit(self.current_char()) or self.current_char() == "_"):
                self.advance()

        number_text = self.source[start_pos : self.position]

        # Check number length limit
        if len(number_text) > MAX_NUMBER_LENGTH:
            raise TokenizerError.from_type_and_location(
                TokenizerErrorType.TOO_LONG_NUMBER,
                self.line,
                start_column,
                len(number_text),
                self.filename,
                self.source_lines,
            )

        self._validate_number(number_text, start_column, is_float)
        self._require_number_boundary(number_text, start_column)
        token_type = TokenType.FLOAT_LITERAL if is_float else TokenType.INTEGER_LITERAL
        self._add_token(token_type, number_text, start_column)

    def _require_number_boundary(self, text: str, column: int) -> None:
        """Reject a literal glued to an identifier character or a second '.digit'.

        `123abc`, `5.foo`, `1.5.3` and `0x1.5` would otherwise lex as two
        adjacent tokens. SPEC 2.6 keeps one split: `0X2A` is `0` then `X2A`.
        """
        char = self.current_char()
        if char is None:
            return
        if char == "_" or (char.isascii() and char.isalnum()):
            if text == "0" and char in "XBO":
                return
            reason = f"'{char}' cannot follow the number '{text}'"
        elif char == "." and self.peek_char() is not None:
            nxt = self.peek_char()
            if _is_digit(nxt):
                reason = f"a second '.{nxt}' cannot follow the number '{text}'"
            elif nxt == "_" or (nxt.isascii() and nxt.isalpha()):
                reason = f"'.{nxt}' cannot follow the number '{text}'"
            else:
                return
        else:
            return
        raise TokenizerError.from_type_and_location(
            TokenizerErrorType.INVALID_NUMBER,
            self.line,
            column,
            len(text) + 1,
            self.filename,
            self.source_lines,
            f"Invalid numeric literal: {reason}; separate them with a space or an operator",
        )

    def _validate_number(self, text: str, column: int, is_float: bool = False) -> None:
        """Reject malformed literals before AST construction converts their value."""
        try:
            if is_float:
                float(text)
            elif text.startswith(("0x", "0b", "0o")):
                int(text, 0)
            else:
                int(text, 10)
        except ValueError:
            raise TokenizerError.from_type_and_location(
                TokenizerErrorType.INVALID_NUMBER,
                self.line,
                column,
                len(text),
                self.filename,
                self.source_lines,
                f"Invalid numeric literal '{text}'",
            ) from None

    def _tokenize_string(self):
        """Tokenize string literals."""
        start_pos = self.position
        start_line = self.line
        start_column = self.column
        self.advance()  # Opening quote

        while self.current_char() and self.current_char() != '"':
            if self.current_char() == "\\":
                self._consume_string_escape(start_line, start_column)
            else:
                self.advance()

        if not self.current_char():
            # Report error at the end of the string where the quote should be
            error_length = self.position - start_pos
            raise TokenizerError.from_type_and_location(
                TokenizerErrorType.NOT_CLOSED_STRING,
                start_line,
                start_column,
                error_length,
                self.filename,
                self.source_lines,
            )

        self.advance()  # Closing quote
        string_text = self.source[start_pos : self.position]

        # MAX_STRING_LENGTH and TokenizerErrorType.TOO_LONG_STRING were both
        # defined but never enforced, so an unbounded string was accepted here
        # and only failed later, far from the source position.
        if len(string_text) > MAX_STRING_LENGTH:
            raise TokenizerError.from_type_and_location(
                TokenizerErrorType.TOO_LONG_STRING,
                start_line,
                start_column,
                len(string_text),
                self.filename,
                self.source_lines,
            )

        # For multi-line strings, we need to use the stored start position
        token = Token(TokenType.STRING_LITERAL, string_text, start_line, start_column)
        self.tokens.append(token)

    def _consume_string_escape(self, start_line: int, start_column: int) -> None:
        escape_line = self.line
        escape_column = self.column
        self.advance()  # Backslash
        escape_char = self.current_char()

        if escape_char is None:
            raise TokenizerError.from_type_and_location(
                TokenizerErrorType.NOT_CLOSED_STRING,
                start_line,
                start_column,
                1,
                self.filename,
                self.source_lines,
            )

        if escape_char == "x":
            self.advance()  # 'x'
            for _ in range(2):
                if (
                    self.current_char()
                    and self.current_char().lower() in "0123456789abcdef"
                ):
                    self.advance()
                    continue
                raise TokenizerError.from_type_and_location(
                    TokenizerErrorType.INVALID_ESCAPE_CHAR,
                    escape_line,
                    escape_column,
                    max(1, self.column - escape_column + 1),
                    self.filename,
                    self.source_lines,
                    "Invalid string escape sequence",
                )
            return

        if escape_char in "ntr\\'\"0":
            self.advance()
            return

        raise TokenizerError.from_type_and_location(
            TokenizerErrorType.INVALID_ESCAPE_CHAR,
            escape_line,
            escape_column,
            2,
            self.filename,
            self.source_lines,
            "Invalid string escape sequence",
        )

    def _char_error(self, error_type, line: int, column: int, length: int, message=None):
        return TokenizerError.from_type_and_location(
            error_type, line, column, length, self.filename, self.source_lines, message
        )

    def _tokenize_char(self):
        """Tokenize character literals. A char is one byte: one code point up to 255."""
        start_pos = self.position
        start_line = self.line
        start_column = self.column
        self.advance()  # Opening quote

        char = self.current_char()
        if char is None or char == "\n":
            raise self._char_error(
                TokenizerErrorType.NOT_CLOSED_CHAR, start_line, start_column, 1
            )
        if char == "'":
            raise self._char_error(
                TokenizerErrorType.INVALID_CHARACTER, start_line, start_column, 2,
                "Empty char literal: put one character between the quotes",
            )

        if char == "\\":
            self.advance()  # Backslash
            escape_char = self.current_char()
            if escape_char is None or escape_char == "\n":
                raise self._char_error(
                    TokenizerErrorType.NOT_CLOSED_CHAR, start_line, start_column, 1
                )
            if escape_char == "x":
                self.advance()  # 'x'
                for _ in range(2):
                    digit = self.current_char()
                    if digit is None or digit.lower() not in "0123456789abcdef":
                        raise self._char_error(
                            TokenizerErrorType.INVALID_ESCAPE_CHAR, start_line, start_column + 1,
                            max(2, self.column - start_column - 1),
                            "Invalid char escape sequence: '\\x' needs two hex digits",
                        )
                    self.advance()
            elif escape_char in "ntr\\'\"0":
                self.advance()
            else:
                raise self._char_error(
                    TokenizerErrorType.INVALID_ESCAPE_CHAR, start_line, start_column + 1, 2,
                    f"Invalid char escape sequence '\\{escape_char}'",
                )
        else:
            if ord(char) > 255:
                raise self._char_error(
                    TokenizerErrorType.INVALID_CHARACTER, start_line, start_column + 1, 1,
                    f"Char literal '{char}' is code point {ord(char)}; a char holds one byte (0 to 255)",
                )
            self.advance()

        if self.current_char() != "'":
            # A closing quote later on the line means too many characters;
            # none means the literal was never closed.
            line_end = self.source.find("\n", self.position)
            if line_end == -1:
                line_end = len(self.source)
            closing = self.source.find("'", self.position, line_end)
            if closing == -1:
                raise self._char_error(
                    TokenizerErrorType.NOT_CLOSED_CHAR, start_line, start_column, 1
                )
            raise self._char_error(
                TokenizerErrorType.INVALID_CHARACTER, start_line, start_column,
                closing - start_pos + 1,
                "Too many characters in char literal: a char holds one character; "
                "use double quotes for a string",
            )

        self.advance()  # Closing quote
        char_text = self.source[start_pos : self.position]
        token = Token(TokenType.CHAR_LITERAL, char_text, start_line, start_column)
        self.tokens.append(token)

    def _tokenize_identifier(self):
        """Tokenize identifiers and keywords."""
        start_pos = self.position
        start_column = self.column

        while self.current_char() and (
            self.current_char().isascii()
            and self.current_char().isalnum()
            or self.current_char() == "_"
        ):
            self.advance()

        identifier_text = self.source[start_pos : self.position]

        # Check identifier length limit
        if len(identifier_text) > MAX_IDENTIFIER_LENGTH:
            raise TokenizerError.from_type_and_location(
                TokenizerErrorType.TOO_LONG_IDENTIFIER,
                self.line,
                start_column,
                len(identifier_text),
                self.filename,
                self.source_lines,
            )

        # Check if it's a keyword
        token_type = self.KEYWORDS.get(identifier_text, TokenType.IDENTIFIER)

        # Handle boolean literals
        if identifier_text == "true":
            token_type = TokenType.TRUE_LITERAL
        elif identifier_text == "false":
            token_type = TokenType.FALSE_LITERAL
        elif identifier_text == "nil":
            token_type = TokenType.NIL_LITERAL

        self._add_token(token_type, identifier_text)

    def _tokenize_builtin(self):
        """Tokenize builtin function identifiers (@function)."""
        start_pos = self.position
        start_column = self.column
        self.advance()  # @

        while self.current_char() and (
            self.current_char().isalnum() or self.current_char() == "_"
        ):
            self.advance()

        builtin_text = self.source[start_pos : self.position]
        if builtin_text == "@":
            raise TokenizerError.from_type_and_location(
                TokenizerErrorType.INVALID_CHARACTER,
                self.line,
                start_column,
                1,
                self.filename,
                self.source_lines,
                "Expected a name after '@' (a loop label or an intrinsic such as @type_set)",
            )
        if len(builtin_text) > MAX_IDENTIFIER_LENGTH:
            raise TokenizerError.from_type_and_location(
                TokenizerErrorType.TOO_LONG_IDENTIFIER,
                self.line,
                start_column,
                len(builtin_text),
                self.filename,
                self.source_lines,
            )
        self._add_token(TokenType.BUILTIN_ID, builtin_text)

    def _try_operator(self) -> bool:
        """Try to tokenize operators and punctuation. Returns True if successful."""
        char = self.current_char()
        next_char = self.peek_char()

        if char == "." and next_char == "." and self.peek_char(2) == ".":
            raise TokenizerError.from_type_and_location(
                TokenizerErrorType.UNSUPPORTED,
                self.line,
                self.column,
                3,
                self.filename,
                self.source_lines,
                "The '...' operator is unsupported; use '..' for slice bounds",
            )

        # Three-character operators (check these first!)
        if char == "<" and next_char == "<" and self.peek_char(2) == "=":
            self._add_token(TokenType.LEFT_SHIFT_ASSIGN, "<<=", column=self.column)
            self.advance()
            self.advance()
            self.advance()
            return True
        elif char == ">" and next_char == ">" and self.peek_char(2) == "=":
            self._add_token(TokenType.RIGHT_SHIFT_ASSIGN, ">>=", column=self.column)
            self.advance()
            self.advance()
            self.advance()
            return True

        # Two-character operators
        two_char = char + (next_char or "")

        if two_char == "::":
            self._add_token(TokenType.DECLARE_CONST, "::", column=self.column)
            self.advance()
            self.advance()
            return True
        elif two_char == ":=":
            self._add_token(TokenType.DECLARE_VAR, ":=", column=self.column)
            self.advance()
            self.advance()
            return True
        elif two_char == "==":
            self._add_token(TokenType.EQUAL, "==", column=self.column)
            self.advance()
            self.advance()
            return True
        elif two_char == "!=":
            self._add_token(TokenType.NOT_EQUAL, "!=", column=self.column)
            self.advance()
            self.advance()
            return True
        elif two_char == "<=":
            self._add_token(TokenType.LESS_EQUAL, "<=", column=self.column)
            self.advance()
            self.advance()
            return True
        elif two_char == ">=":
            self._add_token(TokenType.GREATER_EQUAL, ">=", column=self.column)
            self.advance()
            self.advance()
            return True
        elif two_char == "<<":
            self._add_token(TokenType.LEFT_SHIFT, "<<", column=self.column)
            self.advance()
            self.advance()
            return True
        elif two_char == ">>":
            self._add_token(TokenType.RIGHT_SHIFT, ">>", column=self.column)
            self.advance()
            self.advance()
            return True
        elif two_char == "+=":
            self._add_token(TokenType.PLUS_ASSIGN, "+=", column=self.column)
            self.advance()
            self.advance()
            return True
        elif two_char == "-=":
            self._add_token(TokenType.MINUS_ASSIGN, "-=", column=self.column)
            self.advance()
            self.advance()
            return True
        elif two_char == "*=":
            self._add_token(TokenType.MULTIPLY_ASSIGN, "*=", column=self.column)
            self.advance()
            self.advance()
            return True
        elif two_char == "/=":
            self._add_token(TokenType.DIVIDE_ASSIGN, "/=", column=self.column)
            self.advance()
            self.advance()
            return True
        elif two_char == "%=":
            self._add_token(TokenType.MODULO_ASSIGN, "%=", column=self.column)
            self.advance()
            self.advance()
            return True
        elif two_char == "&=":
            self._add_token(TokenType.BITWISE_AND_ASSIGN, "&=", column=self.column)
            self.advance()
            self.advance()
            return True
        elif two_char == "|=":
            self._add_token(TokenType.BITWISE_OR_ASSIGN, "|=", column=self.column)
            self.advance()
            self.advance()
            return True
        elif two_char == "^=":
            self._add_token(TokenType.BITWISE_XOR_ASSIGN, "^=", column=self.column)
            self.advance()
            self.advance()
            return True
        elif two_char == "..":
            self._add_token(TokenType.DOT_DOT, "..", column=self.column)
            self.advance()
            self.advance()
            return True

        # Single-character operators
        operators = {
            "+": TokenType.PLUS,
            "-": TokenType.MINUS,
            "*": TokenType.MULTIPLY,
            "/": TokenType.DIVIDE,
            "%": TokenType.MODULO,
            "=": TokenType.ASSIGN,
            "<": TokenType.LESS_THAN,
            ">": TokenType.GREATER_THAN,
            "&": TokenType.BITWISE_AND,  # Also ADDRESS_OF, context-dependent
            "|": TokenType.BITWISE_OR,
            "^": TokenType.BITWISE_XOR,
            "~": TokenType.BITWISE_NOT,
            "!": TokenType.LOGICAL_NOT,
            ";": TokenType.TERMINATOR,
            ":": TokenType.COLON,
            ",": TokenType.COMMA,
            ".": TokenType.DOT,
            "(": TokenType.LEFT_PAREN,
            ")": TokenType.RIGHT_PAREN,
            "[": TokenType.LEFT_BRACKET,
            "]": TokenType.RIGHT_BRACKET,
            "{": TokenType.LEFT_BRACE,
            "}": TokenType.RIGHT_BRACE,
        }

        if char in operators:
            self._add_token(operators[char], char, column=self.column)
            self.advance()
            return True

        return False

    def _try_generic_type(self) -> bool:
        """Try to tokenize a generic type ($T, $TYPE, $MY_TYPE) or generic type argument ($i32, $string, etc.)."""
        if self.current_char() != "$":
            return False

        # Look ahead to check if it's followed by valid generic pattern
        saved_pos = self.position
        saved_column = self.column

        self.advance()  # consume '$'

        # Check if character after '$' is valid (must be a letter)
        if not (self.current_char() and self.current_char().isalpha()):
            # Create error for invalid generic syntax
            if self.current_char():
                raise TokenizerError.from_type_and_location(
                    TokenizerErrorType.INVALID_GENERIC_SYNTAX,
                    self.line,
                    saved_column,
                    self.position - saved_pos + 1,
                    self.filename,
                    self.source_lines,
                    "Invalid generic syntax: generic types must start with a letter after '$'",
                )
            else:
                raise TokenizerError.from_type_and_location(
                    TokenizerErrorType.INVALID_GENERIC_SYNTAX,
                    self.line,
                    saved_column,
                    1,
                    self.filename,
                    self.source_lines,
                    "Invalid generic syntax: '$' cannot be used alone",
                )

        # Collect the type name
        type_name = "$"

        # For generic types: letters, digits, and underscores allowed ($T, $T1, $TYPE, $MY_TYPE)
        while self.current_char() and (
            self.current_char().isalnum() or self.current_char() == "_"
        ):
            type_name += self.current_char()
            self.advance()

        if len(type_name) > MAX_IDENTIFIER_LENGTH:
            raise TokenizerError.from_type_and_location(
                TokenizerErrorType.TOO_LONG_IDENTIFIER,
                self.line,
                saved_column,
                len(type_name),
                self.filename,
                self.source_lines,
            )

        self._add_token(TokenType.GENERIC_TYPE, type_name)
        return True
