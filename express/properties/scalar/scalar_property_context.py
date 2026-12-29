from typing import Any, Type

from express.parsers import BaseParser
from express.properties.scalar import ScalarProperty


class ScalarPropertyFromContext(ScalarProperty):
    def __init__(self, name: str, parser: Type[BaseParser], value: Any, *args, **kwargs):
        super().__init__(name, parser, *args, **kwargs)
        self.value = value
