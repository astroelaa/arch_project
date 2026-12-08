class DigitalLogicError(Exception):
    pass

class TokenizerError(DigitalLogicError):
    pass

class ParseError(DigitalLogicError):
    pass

class UnknownVariableError(ParseError):
    pass

class UnmatchedParenthesisError(ParseError):
    pass

class MissingOperandError(ParseError):
    pass

class TruthTableError(DigitalLogicError):
    pass

class KMapError(DigitalLogicError):
    pass

class SimplificationError(DigitalLogicError):
    pass

class CircuitError(DigitalLogicError):
    pass

class DecoderError(DigitalLogicError):
    pass

class InputError(DigitalLogicError):
    pass
