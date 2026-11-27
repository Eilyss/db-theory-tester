from __future__ import annotations
from schema import RelationSchema
import constants
from utils import str_to_mask, mask_to_str
import random
import re

def check_candidate_keys(user_input: str, relation: RelationSchema) -> tuple[bool, str]:
    """Validate user's candidate keys and return (is_correct, feedback_message)."""
    cleaned = user_input.strip()
    if (cleaned.startswith("{") and cleaned.endswith("}")) or (
        cleaned.startswith("[") and cleaned.endswith("]")
    ):
        cleaned = cleaned[1:-1].strip()

    if not cleaned:
        return False, "No candidate keys provided."

    # 1. Extract explicit sets "{A, B}" AND standalone attributes "C"
    # Matches either "{...}" or standalone characters between commas
    tokens = re.findall(r"\{[^{}]*\}|[^,\s{}[\]]+", cleaned)

    # Check for leftover invalid syntax (e.g., unmatched braces)
    leftover = re.sub(r"\{[^{}]*\}|[^,\s{}[\]]+", "", cleaned).replace(",", "").strip()
    if leftover:
        return False, "Invalid syntax. Format keys like {{A, B}, {C}} or [{A, B}, C]."

    # 2. Convert each token into a bitmask
    user_masks: set[int] = set()
    try:
        for token in tokens:
            mask = str_to_mask(token, relation.universe)
            if mask == 0:
                return False, "An empty set {} cannot be a candidate key."
            if (mask & ~relation.attrs_mask) != 0:
                return False, f"Invalid attribute in {token} (not in this relation)."
            user_masks.add(mask)
    except ValueError:
        return False, "One or more attributes do not exist in the universe."

    actual_keys = set(relation.candidate_keys())
    if user_masks == actual_keys:
        return True, "Correct! You found all candidate keys."

    # 3. Diagnose specific mistakes for helpful feedback
    feedback: list[str] = []

    for mask in user_masks - actual_keys:
        key_str = mask_to_str(mask, relation.universe)
        if relation.fds.closure(mask) != relation.attrs_mask:
            feedback.append(f"{key_str} is not a superkey (does not determine all attributes).")
        else:
            feedback.append(f"{key_str} is a superkey, but not minimal (contains redundant attributes).")

    missing = actual_keys - user_masks
    if missing:
        feedback.append(f"You are missing {len(missing)} candidate key(s).")

    return False, " ".join(feedback)

def main() -> int:
    for i in range(constants.RUNS):
        curr_attr_count = random.randint(constants.MIN_FD, constants.MAX_FD)
        curr_fd_count = random.randint(constants.MIN_ATTR_COUNT, constants.MAX_ATTR_COUNT)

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
                break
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
