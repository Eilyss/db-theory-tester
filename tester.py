from schema import RelationSchema
from utils import mask_to_str
from typing import Optional
from grader import Grader
from ckey_grader import CKeyGrader
from bcnf_grader import BCNFGrader
from tnf_grader import TNFGrader
from mc_grader import MinimalCoverGrader
import random
import constants


class Tester:
    def __init__(self):
        self.graders: dict[str, Grader] = {
            "CKEY": CKeyGrader(),
            "MC": MinimalCoverGrader(),
            "BCNF": BCNFGrader(),
            "3NF": TNFGrader(),

        }
        self.current_grader: Optional[Grader] = None
        self.relation: RelationSchema
        self.next()

    def set_mode(self, mode: str) -> bool:
        if mode not in self.graders:
            return False
        self.current_grader = self.graders[mode]
        return True

    def get_question(self) -> str:
        return (
            f"Attributes:     {mask_to_str(self.relation.attrs_mask, self.relation.universe)}\n"
            f"Dependencies:   {self.relation.fds.format(self.relation.universe)}\n"
            f"{self.current_grader.get_question()}"
        )

    def check(self, reponse) -> tuple[bool, str]:
        return self.current_grader.check(reponse, self.relation);

    def get_solution(self) -> str:
        return self.current_grader.get_solution(self.relation)
    
    def next(self) -> bool:
        curr_attr_count = random.randint(constants.MIN_ATTR_COUNT, constants.MAX_ATTR_COUNT)
        curr_fd_count = random.randint(constants.MIN_FD, constants.MAX_FD)

        self.relation = RelationSchema.generate_random(curr_attr_count, curr_fd_count)
        return True