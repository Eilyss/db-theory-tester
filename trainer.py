from __future__ import annotations
import random

MIN_ATTR_COUNT = 5
MAX_ATTR_COUNT = 7
MIN_FD = 5
MAX_FD = 7


def main() -> int:
    curr_attr_count = random.randint(MIN_FD, MAX_FD)
    curr_fd_count = random.randint(MIN_ATTR_COUNT, MAX_ATTR_COUNT)
    print(f"Attribute count: {curr_attr_count}")
    print(f"Number of Functional Dependencies: {curr_fd_count}")
    return 0

if __name__ == "__main__":
    main()
