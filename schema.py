from __future__ import annotations
import string

class AttributeSet:
    def __init__(self, count: int) -> None:
        self.attributes: set[str] = set(string.ascii_uppercase[:count])

    def __str__(self):
        return f'{{{", ".join(sorted(self.attributes))}}}'