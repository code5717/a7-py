"""Cast classification for A7 semantic checks and Zig lowering."""

from dataclasses import dataclass
from enum import Enum, auto
from typing import Optional

from a7.types import (
    FLOAT_BIT_WIDTHS,
    FunctionType,
    GenericParamType,
    PrimitiveType,
    ReferenceType,
    SIGNED_INTEGER_WIDTHS,
    Type,
    TypeKind,
    UNSIGNED_INTEGER_WIDTHS,
)


class CastClass(Enum):
    """Semantic category assigned to a cast expression."""

    LOSSLESS = auto()
    EXPLICIT_NUMERIC = auto()
    PROVABLE_NARROWING = auto()
    FORBIDDEN = auto()


class CastConversion(Enum):
    """Numeric representation pair for backend cast lowering."""

    INT_TO_INT = auto()
    FLOAT_TO_FLOAT = auto()
    INT_TO_FLOAT = auto()
    FLOAT_TO_INT = auto()


@dataclass(frozen=True)
class CastDecision:
    """Result of classifying one cast expression."""

    kind: CastClass
    reason: str
    conversion: Optional[CastConversion] = None

    @property
    def allowed(self) -> bool:
        return self.kind is not CastClass.FORBIDDEN


# Aliases onto the canonical a7.types width tables. Copies keep the previous
# isolation (mutating these never touches the canonical dicts); the old
# names stay so classify_cast is untouched.
_SIGNED_BITS = dict(SIGNED_INTEGER_WIDTHS)
_UNSIGNED_BITS = dict(UNSIGNED_INTEGER_WIDTHS)
_FLOAT_BITS = dict(FLOAT_BIT_WIDTHS)


def _operand_numeric_domain(type_: Optional[Type]) -> Optional[str]:
    """Return 'int' or 'float' when every type an operand admits shares one domain."""
    if isinstance(type_, PrimitiveType):
        if type_.is_integral() or type_.name == "char":
            return "int"
        if type_.is_floating():
            return "float"
        return None
    if isinstance(type_, GenericParamType):
        members = _numeric_members(type_)
        if not members:
            return None
        has_int = any(member.is_integral() for member in members)
        has_float = any(member.is_floating() for member in members)
        if has_int and has_float:
            return None
        if has_int:
            return "int"
        if has_float:
            return "float"
    return None


def classify_cast_conversion(
    source: Optional[Type], target: Optional[Type]
) -> Optional[CastConversion]:
    """Classify the homogeneous numeric conversion pair for backend lowering."""
    source_domain = _operand_numeric_domain(source)
    target_domain = _operand_numeric_domain(target)
    if source_domain == "int" and target_domain == "int":
        return CastConversion.INT_TO_INT
    if source_domain == "float" and target_domain == "float":
        return CastConversion.FLOAT_TO_FLOAT
    if source_domain == "int" and target_domain == "float":
        return CastConversion.INT_TO_FLOAT
    if source_domain == "float" and target_domain == "int":
        return CastConversion.FLOAT_TO_INT
    return None


def classify_cast(source: Type, target: Type, *, source_nonnegative: bool = False) -> CastDecision:
    """Classify an A7 cast under the Phase 1 hybrid cast boundary."""
    if source.kind is TypeKind.UNKNOWN or target.kind is TypeKind.UNKNOWN:
        return CastDecision(CastClass.FORBIDDEN, "unknown source or target type")

    if isinstance(source, (ReferenceType, FunctionType)) or isinstance(target, (ReferenceType, FunctionType)):
        return CastDecision(CastClass.FORBIDDEN, "casts involving references or functions are forbidden")

    if isinstance(source, GenericParamType) or isinstance(target, GenericParamType):
        return _classify_generic_cast(source, target, source_nonnegative)

    decision = _classify_primitive_cast(source, target, source_nonnegative)
    if decision.allowed:
        return CastDecision(
            decision.kind,
            decision.reason,
            conversion=classify_cast_conversion(source, target),
        )
    return decision


_STRICTNESS = {
    CastClass.LOSSLESS: 0,
    CastClass.EXPLICIT_NUMERIC: 1,
    CastClass.PROVABLE_NARROWING: 2,
    CastClass.FORBIDDEN: 3,
}


def _numeric_members(type_: Type):
    """The types a cast operand may be: itself, or every member of its numeric constraint."""
    if not isinstance(type_, GenericParamType):
        return [type_]
    constraint = type_.constraint
    if constraint is None or not constraint.types:
        return None
    members = sorted(constraint.types, key=str)
    if not all(isinstance(member, PrimitiveType) and member.is_numeric() for member in members):
        return None
    return members


def _classify_generic_cast(source: Type, target: Type, source_nonnegative: bool) -> CastDecision:
    """Classify a cast whose source or target is a generic parameter.

    The body is checked once for every type the constraint admits, so the
    cast gets the strictest class any admitted pair needs. One forbidden
    pair forbids the cast.
    """
    if source.equals(target):
        return CastDecision(
            CastClass.LOSSLESS,
            "source and target types are identical",
            conversion=classify_cast_conversion(source, target),
        )
    sources = _numeric_members(source)
    targets = _numeric_members(target)
    if sources is None or targets is None:
        unconstrained = source if sources is None else target
        return CastDecision(
            CastClass.FORBIDDEN,
            f"'{unconstrained}' may be a type that is not a number; constrain the generic "
            f"parameter, for example '${getattr(unconstrained, 'name', 'T')}: Numeric'",
        )
    strictest = CastDecision(CastClass.LOSSLESS, "lossless for every admitted type")
    for member in sources:
        for goal in targets:
            decision = _classify_primitive_cast(member, goal, source_nonnegative)
            if decision.kind is CastClass.FORBIDDEN:
                return CastDecision(
                    CastClass.FORBIDDEN,
                    f"the constraint admits {member} to {goal}: {decision.reason}",
                )
            if _STRICTNESS[decision.kind] > _STRICTNESS[strictest.kind]:
                strictest = decision
    # The backend emits one conversion builtin per cast site, so every generic
    # side (both source and target) must stay within one numeric domain: all
    # integers or all floats.
    for side, members in ((source, sources), (target, targets)):
        if not isinstance(side, GenericParamType):
            continue
        has_int = any(member.is_integral() for member in members)
        has_float = any(member.is_floating() for member in members)
        if has_int and has_float:
            return CastDecision(
                CastClass.FORBIDDEN,
                f"'{side}' admits float types, and one cast site converts either integers "
                f"or floats; constrain '${side.name}' to Integer or Float",
            )
    return CastDecision(
        strictest.kind,
        strictest.reason,
        conversion=classify_cast_conversion(source, target),
    )


def _classify_primitive_cast(source: Type, target: Type, source_nonnegative: bool) -> CastDecision:
    if not isinstance(source, PrimitiveType) or not isinstance(target, PrimitiveType):
        return CastDecision(CastClass.FORBIDDEN, "only primitive numeric casts are supported")

    if source.equals(target):
        if source.is_numeric() or source.name == "char":
            return CastDecision(CastClass.LOSSLESS, "source and target types are identical")
        return CastDecision(CastClass.FORBIDDEN, "only primitive numeric casts are supported")

    if source.name == "char" or target.name == "char":
        if source.name == "char" and target.name == "u8":
            return CastDecision(CastClass.LOSSLESS, "lossless char-to-u8 cast")
        if source.name == "u8" and target.name == "char":
            return CastDecision(CastClass.LOSSLESS, "lossless u8-to-char cast")
        if target.name == "char" and source.name in _SIGNED_BITS:
            return CastDecision(CastClass.FORBIDDEN, "signed-to-char cast requires a range proof in 0..=255")
        if target.name == "char" and source.name in _UNSIGNED_BITS:
            return CastDecision(CastClass.FORBIDDEN, "narrowing unsigned-to-char cast requires a range proof in 0..=255")
        return CastDecision(CastClass.FORBIDDEN, "char only casts to and from u8 or range-proven integer bytes")

    if not source.is_numeric() or not target.is_numeric():
        return CastDecision(CastClass.FORBIDDEN, "only primitive numeric casts are supported")

    if _is_lossless_numeric_cast(source.name, target.name):
        return CastDecision(CastClass.LOSSLESS, "lossless numeric cast")

    if source.name in _SIGNED_BITS and target.name in _UNSIGNED_BITS:
        if source_nonnegative:
            return CastDecision(CastClass.PROVABLE_NARROWING, "signed value is proven non-negative")
        return CastDecision(CastClass.FORBIDDEN, "signed-to-unsigned cast requires a non-negative proof")

    if source.name in _UNSIGNED_BITS and target.name in _SIGNED_BITS:
        if _UNSIGNED_BITS[source.name] < _SIGNED_BITS[target.name]:
            return CastDecision(CastClass.LOSSLESS, "unsigned value fits target signed range")
        return CastDecision(CastClass.FORBIDDEN, "unsigned-to-signed cast requires an upper-bound proof")

    if source.name in _SIGNED_BITS and target.name in _SIGNED_BITS:
        return CastDecision(CastClass.FORBIDDEN, "narrowing signed cast requires a range proof")

    if source.name in _UNSIGNED_BITS and target.name in _UNSIGNED_BITS:
        return CastDecision(CastClass.FORBIDDEN, "narrowing unsigned cast requires a range proof")

    return CastDecision(CastClass.EXPLICIT_NUMERIC, "explicit numeric cast")


def _is_lossless_numeric_cast(source: str, target: str) -> bool:
    if source in _SIGNED_BITS and target in _SIGNED_BITS:
        return _SIGNED_BITS[target] >= _SIGNED_BITS[source]
    if source in _UNSIGNED_BITS and target in _UNSIGNED_BITS:
        return _UNSIGNED_BITS[target] >= _UNSIGNED_BITS[source]
    if source in _UNSIGNED_BITS and target in _SIGNED_BITS:
        return _SIGNED_BITS[target] > _UNSIGNED_BITS[source]
    if source in _FLOAT_BITS and target in _FLOAT_BITS:
        return _FLOAT_BITS[target] >= _FLOAT_BITS[source]
    return False
