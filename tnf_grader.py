from grader import Grader
from schema import RelationSchema
from utils import mask_to_str, str_to_mask
from itertools import combinations
import re


class TNFGrader(Grader):
    def get_question(self) -> str:
        return "Provide a lossless, dependency-preserving 3NF decomposition (or 'N/A' if already in 3NF):\n"

    def check(self, user_input: str, relation: RelationSchema) -> tuple[bool, str]:
        """Validate a 3NF decomposition and return (is_correct, feedback_message)."""
        cleaned = user_input.strip()

        # 1. Handle "N/A" variants when already in 3NF
        if cleaned.lower().replace("/", "").replace(".", "") in {"na", "none", "already3nf"}:
            if relation.is_3nf():
                return True, "Correct! The relation is already in 3NF."
            return False, "Incorrect. This relation violates 3NF and requires decomposition."

        if relation.is_3nf():
            return False, "This relation is already in 3NF—no decomposition is needed (enter 'N/A')."

        # 2. Strip outer {} or [] and extract sub-relations
        if (cleaned.startswith("{") and cleaned.endswith("}")) or (
            cleaned.startswith("[") and cleaned.endswith("]")
        ):
            cleaned = cleaned[1:-1].strip()

        groups = re.findall(r"\{[^{}]*\}", cleaned)
        leftover = re.sub(r"\{[^{}]*\}", "", cleaned).replace(",", "").strip()
        if not groups or leftover:
            return False, "Invalid format. Enter sub-relations like {{A, B}, {B, C}} or 'N/A'."

        sub_masks: list[int] = []
        try:
            for g in groups:
                mask = str_to_mask(g, relation.universe)
                if mask == 0:
                    return False, "Sub-relations cannot be empty {}."
                if (mask & ~relation.attrs_mask) != 0:
                    return False, f"Sub-relation {g} contains attributes not in the original schema."
                sub_masks.append(mask)
        except ValueError:
            return False, "One or more attributes do not exist in the universe."

        # 3. Condition 1: Attribute Preservation
        union_mask = 0
        for m in sub_masks:
            union_mask |= m
        if union_mask != relation.attrs_mask:
            missing = mask_to_str(relation.attrs_mask & ~union_mask, relation.universe)
            return False, f"Invalid decomposition: missing attributes {missing}."

        # 4. Condition 2: Lossless Join (Chase Algorithm)
        if not self._is_lossless(sub_masks, relation):
            return False, "Lossy decomposition: joining these tables will produce spurious tuples."

        # 5. Condition 3: Dependency Preservation
        if not self._preserves_dependencies(sub_masks, relation):
            return False, "Decomposition is not dependency-preserving."

        # 6. Condition 4: Every sub-relation must be in 3NF
        for sub_mask in sub_masks:
            if not self._subrelation_is_3nf(sub_mask, relation):
                sub_str = mask_to_str(sub_mask, relation.universe)
                return False, f"Sub-relation {sub_str} is still not in 3NF."

        return True, "Correct! Valid lossless, dependency-preserving 3NF decomposition."

    def get_solution(self, relation: RelationSchema) -> str:
        if relation.is_3nf():
            return "N/A (already in 3NF)"
        tables = ", ".join(
            mask_to_str(m, relation.universe) for m in relation.decompose_3nf()
        )
        return f"{{{tables}}}"

    def _is_lossless(self, sub_masks: list[int], relation: RelationSchema) -> bool:
        """Chase algorithm for n-way lossless join testing."""
        rows = list(sub_masks)
        changed = True

        while changed:
            changed = False
            for i in range(len(rows)):
                closed = relation.fds.closure(rows[i]) & relation.attrs_mask
                if closed != rows[i]:
                    rows[i] = closed
                    changed = True
                if rows[i] == relation.attrs_mask:
                    return True

            for fd in relation.fds.fds:
                matching = [i for i, r in enumerate(rows) if (r & fd.det) == fd.det]
                if len(matching) > 1:
                    merged = 0
                    for idx in matching:
                        merged |= rows[idx]
                    for idx in matching:
                        if rows[idx] != merged:
                            rows[idx] = merged
                            changed = True
                    if merged == relation.attrs_mask:
                        return True

        return False

    def _preserves_dependencies(self, sub_masks: list[int], relation: RelationSchema) -> bool:
        """Standard polynomial-time test for dependency preservation across sub-relations."""
        for fd in relation.fds.fds:
            result = fd.det
            changed = True
            while changed:
                changed = False
                for sub_mask in sub_masks:
                    # Project closure onto sub_mask, close under original FDs, and restrict back to sub_mask
                    projected_input = result & sub_mask
                    if projected_input != 0:
                        t = relation.fds.closure(projected_input) & sub_mask
                        if (t & ~result) != 0:
                            result |= t
                            changed = True

            if (fd.dpd & ~result) != 0:
                return False

        return True

    def _subrelation_is_3nf(self, sub_mask: int, relation: RelationSchema) -> bool:
        """Check if a projected sub-relation satisfies 3NF."""
        sub_bits = [i for i in range(len(relation.universe)) if (sub_mask >> i) & 1]
        n = len(sub_bits)

        # 1. Find all candidate keys of this specific sub-relation to get its prime attributes
        sub_keys: list[int] = []
        for size in range(1, n + 1):
            for combo in combinations(sub_bits, size):
                cand = 0
                for bit in combo:
                    cand |= 1 << bit

                if any((cand & k) == k for k in sub_keys):
                    continue

                if (relation.fds.closure(cand) & sub_mask) == sub_mask:
                    sub_keys.append(cand)

        sub_prime_mask = 0
        for k in sub_keys:
            sub_prime_mask |= k

        # 2. Check every non-empty subset X of sub_mask for projected 3NF violations
        for r in range(1, 1 << n):
            x_mask = 0
            for bit_idx in range(n):
                if (r >> bit_idx) & 1:
                    x_mask |= 1 << sub_bits[bit_idx]

            x_plus_sub = relation.fds.closure(x_mask) & sub_mask
            rhs_extra = x_plus_sub & ~x_mask

            if rhs_extra == 0:
                continue  # Trivial projected FD

            is_sub_superkey = (x_plus_sub == sub_mask)
            rhs_all_prime = (rhs_extra & ~sub_prime_mask) == 0

            if not (is_sub_superkey or rhs_all_prime):
                return False

        return True