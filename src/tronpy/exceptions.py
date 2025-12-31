"""TRON-specific exceptions."""


class TRONDecodeError(ValueError):
    """Raised when TRON decoding fails.
    
    This exception is raised when the decoder encounters invalid TRON syntax
    or cannot parse the input string.
    
    Attributes:
        msg: The error message
        doc: The document being parsed
        pos: The character position where the error occurred
    """

    def __init__(self, msg: str, doc: str, pos: int) -> None:
        """Initialize TRONDecodeError.
        
        Args:
            msg: Error message describing what went wrong
            doc: The document being parsed
            pos: Character position where the error occurred
        """
        self.msg = msg
        self.doc = doc
        self.pos = pos
        lineno = doc.count("\n", 0, pos) + 1
        colno = pos - doc.rfind("\n", 0, pos)
        super().__init__(f"{msg}: line {lineno} column {colno} (char {pos})")


class TRONEncodeError(TypeError):
    """Raised when TRON encoding fails.
    
    This exception is raised when the encoder encounters an object that
    cannot be serialized to TRON format.
    """

    pass
