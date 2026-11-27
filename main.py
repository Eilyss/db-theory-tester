from __future__ import annotations
from schema import RelationSchema
from tester import Tester
import constants


def check_exit(response: str) -> bool:
    return response.strip().lower() in ["quit", "exit"]

def check_skip(response: str):
    return response.strip().lower() in ["skip", "next", "giveup", "give up"]

def print_padding() -> None:
    print()
    print()


def print_question(no: int) -> None:
    print("==============================================")
    print(f"Question {no}")
    print("==============================================")

def print_welcome() -> None:
    print("Welcome to the Database Theory Tester")

def print_options():
    print("Choose an option to begin a test")
    print("1: Candidate Keys (CKEY)")
    print("2: Minimal Cover (MC)")
    print("3: Boyce–Codd Normal Form (BCNF)")
    print("4: Third Normal Form (3NF)")

def print_mid_test_help() -> None:
    print("Type 'give up' to move on to the next quesion")
    print("Type 'exit' to return to selection screen")

def get_selection(user_input: str) -> str:
    user_input = user_input.upper()
    if user_input in ("1", "CANDIDATE KEY", "CANDIDATE KEYS", "CKEY"):
        return "CKEY"
    if user_input in ("2", "MINIMAL COVER", "MC"):
        return "MC"
    if user_input in ("3", "BOYCE-CODD NORMAL FORM", "BCNF"):
        return "BCNF"
    if user_input in ("4", "THIRD NORMAL FORM", "3NF"):
        return "3NF"

    return "UNKNOWN"

def run_test(tester: Tester, mode: str) -> None:
    tester.set_mode(mode)
    for i in range(constants.RUNS):
        print_question(i + 1)
        print(tester.get_question())
        
        results: tuple[bool, str] = (False, "")
        while not results[0]:
            response = input()
            if check_exit(response):
                print(tester.get_solution())
                print_padding()
                return

            if check_skip(response):
                print(tester.get_solution())
                print_padding()
                break
            
            results = tester.check(response)
            if results[0]:
                print("Correct!")
                print_padding()
                break
            else:
                print(results[1])
        tester.next()

def main() -> int:
    tester = Tester()

    print_welcome()
    while True:
        print_options()
        mode = get_selection(input())
        
        if mode == "UNKNOWN":
            print("Unknown option, please try again!")
            print_padding()
            continue
        print("Selected! Type 'exit' to return to selection screen and 'skip' to skip the current question")
        print_padding()
        run_test(tester, mode)

        
    return 0

if __name__ == "__main__":
    main()
