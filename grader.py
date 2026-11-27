from abc import ABC, abstractmethod
from schema import RelationSchema

class Grader(ABC):
    @abstractmethod
    def get_question(self) -> str:
        pass

    @abstractmethod
    def check(self, response: str, relation: RelationSchema) -> tuple[bool, str]:
        pass

    @abstractmethod
    def get_solution(self, relation: RelationSchema) -> str:
        pass
    