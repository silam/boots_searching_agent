
from abc import ABC, abstractmethod
import json
from pathlib import Path
import sys
from typing import Any

sys.path.append(str(Path(__file__).resolve().parent.parent))


# Base class for all loaders. Defines the interface that all loaders must implement.
# This class cannot be instantiated directly. Subclasses must implement the `load` method.
# Example usage:
# loader = JsonCatalogLoader(Path("catalog.json"))
# products = loader.load()
# ABC: Abstract Base Class for loaders.
# ABC is a helper class used to define abstract base classes.
# abstractmethod: Decorator indicating that a method must be implemented by subclasses.
# A class inheriting from ABC cannot be instantiated unless all its abstract methods are implemented. 
class BaseLoader(ABC):
    @abstractmethod
    def load(self, data: Any) -> None:
        pass


class JsonCatalogLoader(BaseLoader):
    """Loads a JSON array of product records."""

    def __init__(self, path: Path):
        self.path = Path(path)

    def load(self) -> list[dict[str, Any]]:
        data = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError(f"{self.path} must contain a JSON array")
        return data


def loader_for(path_or_url: str | Path) -> BaseLoader:
    
    from pathlib import Path

    if isinstance(path_or_url, str):
        path_or_url = Path(path_or_url)

    if path_or_url.suffix.lower() == ".json":
        return JsonCatalogLoader(str(path_or_url))
    
    raise ValueError(f"Unsupported file type: {path_or_url.suffix}")