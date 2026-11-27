from __future__ import annotations
from schema import RelationSchema
from schema import check_candidate_keys
import random

MIN_ATTR_COUNT = 5
MAX_ATTR_COUNT = 7
MIN_FD = 5
MAX_FD = 7
RUNS = 10

def main() -> int:
    for i in range(RUNS):
        curr_attr_count = random.randint(MIN_FD, MAX_FD)
        curr_fd_count = random.randint(MIN_ATTR_COUNT, MAX_ATTR_COUNT)

        relation = RelationSchema.generate_random(curr_attr_count, curr_fd_count)
        print(f"Attribute count: {curr_attr_count}")
        print(f"Number of Functional Dependencies: {curr_fd_count}")
        print(f"Relation:")
        print(relation.get_schema_string())

        results: tuple[bool, str] = (False, "")
        while not results[0]:
            c_key = input("What are the candidate keys?\n")
            if c_key.strip().lower() in ["quit", "exit", "giveup", "give up"]:
                print(f"Candidate keys were: {relation.get_candidate_key_string()}")
            results = check_candidate_keys(c_key, relation)
            if results[0]:
                print("Correct!")
                print()
                print("==============================================")
                break
            else:
                print(results[1])
    return 0

if __name__ == "__main__":
    main()
