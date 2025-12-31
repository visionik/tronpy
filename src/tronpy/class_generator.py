"""Class generation and registry for TRON encoding."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ObjectSignature:
    """Represents the structure signature of an object.
    
    Used as a key to identify objects with the same property structure.
    
    Attributes:
        properties: Tuple of property names (sorted for consistency)
    """

    properties: tuple[str, ...]

    def __hash__(self) -> int:
        """Return hash for use in dictionaries."""
        return hash(self.properties)


class ClassRegistry:
    """Manages class definitions during TRON encoding.
    
    The registry tracks object structures, decides when to create classes,
    and generates class names following the A-Z, A1-Z1, A2-Z2... pattern.
    """

    def __init__(self) -> None:
        """Initialize empty registry."""
        self.signatures: dict[ObjectSignature, list[dict[str, Any]]] = {}
        self.class_names: dict[ObjectSignature, str] = {}
        self._next_class_id = 0
        self._analysis_complete = False

    def analyze_object(self, obj: dict[str, Any]) -> ObjectSignature:
        """Create signature from object structure.
        
        Args:
            obj: Dictionary to analyze
            
        Returns:
            ObjectSignature representing the object's structure
        """
        # Sort properties for consistent signature
        properties = tuple(sorted(obj.keys()))
        return ObjectSignature(properties)

    def record_object(self, obj: dict[str, Any]) -> ObjectSignature:
        """Record an object during analysis phase.
        
        Args:
            obj: Dictionary to record
            
        Returns:
            The signature of the object
        """
        sig = self.analyze_object(obj)
        if sig not in self.signatures:
            self.signatures[sig] = []
        self.signatures[sig].append(obj)
        return sig

    def should_use_class(self, sig: ObjectSignature) -> bool:
        """Decide if a class should be created for this signature.
        
        Decision logic:
        - Object must have >1 property
        - Signature must occur >1 time
        
        Args:
            sig: Object signature to check
            
        Returns:
            True if a class should be created
        """
        if sig not in self.signatures:
            return False

        objects = self.signatures[sig]
        return len(sig.properties) > 1 and len(objects) > 1

    def generate_class_name(self) -> str:
        """Generate next class name in sequence.
        
        Naming pattern: A, B, ..., Z, A1, B1, ..., Z1, A2, B2, ...
        
        Returns:
            The generated class name
        """
        if self._next_class_id < 26:
            # A-Z
            name = chr(ord("A") + self._next_class_id)
        else:
            # A1-Z1, A2-Z2, etc.
            letter_idx = self._next_class_id % 26
            number = (self._next_class_id // 26)
            name = f"{chr(ord('A') + letter_idx)}{number}"

        self._next_class_id += 1
        return name

    def assign_class_names(self) -> None:
        """Assign class names to signatures that should use classes.
        
        Should be called after analysis phase is complete.
        Classes are named in order of first appearance.
        """
        # Get signatures in order of first appearance
        # (dict maintains insertion order in Python 3.7+)
        for sig in self.signatures:
            if self.should_use_class(sig):
                if sig not in self.class_names:
                    self.class_names[sig] = self.generate_class_name()

        self._analysis_complete = True

    def get_class_name(self, sig: ObjectSignature) -> str | None:
        """Get the class name for a signature, if it has one.
        
        Args:
            sig: Object signature
            
        Returns:
            Class name or None if no class assigned
        """
        return self.class_names.get(sig)

    def get_class_definitions(self) -> list[tuple[str, tuple[str, ...]]]:
        """Get all class definitions in order.
        
        Returns:
            List of (class_name, properties) tuples
        """
        result = []
        for sig, class_name in self.class_names.items():
            result.append((class_name, sig.properties))
        return result
