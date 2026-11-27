from __future__ import annotations
from schema import RelationSchema
from tester import Tester
import constants


def check_exit(response: str) -> bool:
    return response.strip().lower() in ["quit", "exit", "giveup", "give up"]

def print_padding() -> None:
    print()
    print("==============================================")

def main() -> int:
    tester = Tester()
    tester.set_mode("CKEY")
    for i in range(constants.RUNS):
        print(tester.get_question())
        
        results: tuple[bool, str] = (False, "")
        while not results[0]:
            response = input()
            if check_exit(response):
                print(tester.get_solution())
                print_padding
                break
            results = tester.check(response)
            if results[0]:
                print("Correct!")
                print_padding()
                break
            else:
                print(results[1])
    return 0

if __name__ == "__main__":
    main()
