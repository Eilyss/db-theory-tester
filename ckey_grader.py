from grader import Grader
from schema import RelationSchema
from utils import mask_to_str, str_to_mask
import re

class CKeyGrader(Grader):
    def get_question(self) -> str:
        return "What are the candidate keys?\n"

    def check(self, user_input: str, relation: RelationSchema) -> tuple[bool, str]:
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

    def get_solution(self, relation: RelationSchema) -> str:
        return f"Candidate keys were: {relation.get_candidate_key_string()}"