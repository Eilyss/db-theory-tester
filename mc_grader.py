from grader import Grader
from schema import RelationSchema, DependencySet, FunctionalDependency
from utils import mask_to_str, str_to_mask
import re


class MinimalCoverGrader(Grader):
    def get_question(self) -> str:
        return "Find a minimal cover for the functional dependencies (e.g., {A -> B, BC -> D}):\n"

    def check(self, user_input: str, relation: RelationSchema) -> tuple[bool, str]:
        """Validate a minimal cover and return (is_correct, feedback_message)."""
        cleaned = user_input.strip()

        # Handle empty FD sets
        if cleaned.lower().replace("/", "").replace(".", "") in {"{}", "[]", "none", "empty"}:
            if all(fd.is_trivial() for fd in relation.fds.fds):
                return True, "Correct! The minimal cover is empty."
            return False, "Incorrect. The dependency set is not empty."

        # Strip one layer of outer {} or []
        if (cleaned.startswith("{") and cleaned.endswith("}")) or (
            cleaned.startswith("[") and cleaned.endswith("]")
        ):
            cleaned = cleaned[1:-1].strip()

        if not cleaned:
            if all(fd.is_trivial() for fd in relation.fds.fds):
                return True, "Correct! The minimal cover is empty."
            return False, "No functional dependencies provided."

        # Split FDs safely by commas that appear BEFORE an arrow (handles {A, B} -> {C, D})
        raw_fds = [s.strip() for s in re.split(r",(?![^{}]*\})", cleaned) if s.strip()]

        user_fds: list[FunctionalDependency] = []
        seen_pairs: set[tuple[int, int]] = set()

        try:
            for item in raw_fds:
                # Support both "->" and "→"
                parts = re.split(r"->|→", item)
                if len(parts) != 2:
                    return False, f"Invalid FD format in '{item}'. Use 'LHS -> RHS'."

                lhs_str, rhs_str = parts[0].strip(), parts[1].strip()
                det = str_to_mask(lhs_str, relation.universe)
                dpd = str_to_mask(rhs_str, relation.universe)

                if det == 0 or dpd == 0:
                    return False, f"Empty LHS or RHS is not allowed in '{item}'."
                if ((det | dpd) & ~relation.attrs_mask) != 0:
                    return False, f"Invalid attributes in '{item}' (not in this relation)."

                # Condition 1: Standard minimal cover requires singleton RHS
                if dpd & (dpd - 1) != 0:
                    rhs_formatted = mask_to_str(dpd, relation.universe)
                    return False, f"RHS {rhs_formatted} must be split into single attributes (e.g., A -> B, A -> C)."

                if (det, dpd) in seen_pairs:
                    return False, f"Duplicate dependency found: '{item}'."

                seen_pairs.add((det, dpd))
                user_fds.append(FunctionalDependency(det, dpd))
        except ValueError:
            return False, "One or more attributes do not exist in the universe."

        user_dep_set = DependencySet(user_fds)

        # Condition 2a: Soundness (every user FD is implied by original FDs)
        for fd in user_fds:
            if (relation.fds.closure(fd.det) & fd.dpd) != fd.dpd:
                fd_str = f"{mask_to_str(fd.det, relation.universe)} -> {mask_to_str(fd.dpd, relation.universe)}"
                return False, f"Soundness error: {fd_str} is not implied by the original dependencies."

        # Condition 2b: Completeness (every original FD is implied by user FDs)
        for fd in relation.fds.fds:
            if (user_dep_set.closure(fd.det) & fd.dpd) != fd.dpd:
                fd_str = f"{mask_to_str(fd.det, relation.universe)} -> {mask_to_str(fd.dpd, relation.universe)}"
                return False, f"Completeness error: original dependency {fd_str} is not preserved."

        # Condition 3: No extraneous attributes on LHS
        for fd in user_fds:
            # Only check LHS with > 1 attribute
            if fd.det & (fd.det - 1) != 0:
                for i in range(len(relation.universe)):
                    if (fd.det >> i) & 1:
                        reduced_det = fd.det & ~(1 << i)
                        if (user_dep_set.closure(reduced_det) & fd.dpd) == fd.dpd:
                            extra_attr = relation.universe[i]
                            fd_str = f"{mask_to_str(fd.det, relation.universe)} -> {mask_to_str(fd.dpd, relation.universe)}"
                            return False, f"Not minimal: attribute {extra_attr} is extraneous in {fd_str}."

        # Condition 4: No redundant FDs
        for i, fd in enumerate(user_fds):
            remaining_fds = DependencySet(user_fds[:i] + user_fds[i + 1 :])
            if (remaining_fds.closure(fd.det) & fd.dpd) == fd.dpd:
                fd_str = f"{mask_to_str(fd.det, relation.universe)} -> {mask_to_str(fd.dpd, relation.universe)}"
                return False, f"Not minimal: dependency {fd_str} is redundant and can be removed."

        return True, "Correct! Valid minimal cover."

    def get_solution(self, relation: RelationSchema) -> str:
        return f"A valid minimal cover is: {relation.fds.minimal_cover().format(relation.universe)}"
