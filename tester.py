from abc import ABC, abstractmethod

class Tester(ABC):

    @abstractmethod
    def get_question(self) -> str:
        pass

    @abstractmethod
    def check(self) -> tuple[bool, str]:
        pass

    @abstractmethod
    def next(self) -> bool:
        pass