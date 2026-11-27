from grader import Grader
from schema import RelationSchema
from utils import mask_to_str, str_to_mask
import re

class BCNFGrader(Grader):
    def get_question(self) -> str:
        return (
            'Give a lossless BCNF decomposition of the provided relation shema.\n'
            'If the relation schema is already in BCNF, input "N/A"\n'
        )

    def check(self, user_input: str, relation: RelationSchema) -> tuple[bool, str]:
        """Validate a BCNF decomposition (or 'N/A' if already in BCNF)."""
        cleaned = user_input.strip()

        # 1. Handle "N/A" variants when relation is already in BCNF
        if cleaned.lower().replace("/", "").replace(".", "") in {"na", "none", "alreadybcnf"}:
            if relation.is_bcnf():
                return True, "Correct! The relation is already in BCNF."
            return False, "Incorrect. This relation violates BCNF and requires decomposition."

        if relation.is_bcnf():
            return False, "This relation is already in BCNF—no decomposition is needed (enter 'N/A')."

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

        # 3. Check Condition 1: Attribute Preservation (Union == original attrs)
        union_mask = 0
        for m in sub_masks:
            union_mask |= m
        if union_mask != relation.attrs_mask:
            missing = mask_to_str(relation.attrs_mask & ~union_mask, relation.universe)
            return False, f"Invalid decomposition: missing attributes {missing}."

        # 4. Check Condition 2: Lossless Join (General Chase Algorithm)
        if not self._is_lossless(sub_masks, relation):
            return False, "Lossy decomposition: joining these tables will produce spurious tuples."

        # 5. Check Condition 3: Every sub-relation must be in BCNF
        for sub_mask in sub_masks:
            if not self._subrelation_is_bcnf(sub_mask, relation):
                sub_str = mask_to_str(sub_mask, relation.universe)
                return False, f"Sub-relation {sub_str} is still not in BCNF."

        return True, "Correct! Valid lossless BCNF decomposition."

    def get_solution(self, relation: RelationSchema) -> str:
        if relation.is_bcnf():
            return "The relation is already in BCNF (N/A)."
        
        decomp = ", ".join(
            mask_to_str(m, relation.universe) for m in relation.decompose_bcnf()
        )
        return f"A possible decomposition is: {{{decomp}}}"

    def _is_lossless(self, sub_masks: list[int], relation: RelationSchema) -> bool:
        """Chase algorithm for n-way lossless join testing."""
        # Start with each sub-relation's attribute mask as a row in the tableau
        rows = list(sub_masks)
        changed = True

        while changed:
            changed = False
            # Close each row under the original functional dependencies
            for i in range(len(rows)):
                closed = relation.fds.closure(rows[i]) & relation.attrs_mask
                if closed != rows[i]:
                    rows[i] = closed
                    changed = True
                if rows[i] == relation.attrs_mask:
                    return True

            # Merge rows that agree on any FD determinant (equating distinguished symbols)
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

    def _subrelation_is_bcnf(self, sub_mask: int, relation: RelationSchema) -> bool:
        """Check if a projected sub-relation satisfies BCNF."""
        # Check every non-empty proper subset X of sub_mask
        sub_bits = [i for i in range(len(relation.universe)) if (sub_mask >> i) & 1]
        n = len(sub_bits)

        for r in range(1, 1 << n):
            x_mask = 0
            for bit_idx in range(n):
                if (r >> bit_idx) & 1:
                    x_mask |= 1 << sub_bits[bit_idx]

            # Projected closure of X within sub_mask
            x_plus_sub = relation.fds.closure(x_mask) & sub_mask

            # If X determines anything extra inside sub_mask, X must be a superkey of sub_mask
            if x_plus_sub != x_mask and x_plus_sub != sub_mask:
                return False

        return True