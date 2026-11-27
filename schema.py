from __future__ import annotations
from dataclasses import dataclass
from itertools import combinations
import math
import random
import string
import re

DET_RATIO = 0.5
DEP_RATIO = 0.3


def mask_to_str(mask: int, universe: str) -> str:
    """Helper to decode an integer bitmask into a formatted set string."""
    attrs = [universe[i] for i in range(len(universe)) if (mask >> i) & 1]
    return f"{{{', '.join(attrs)}}}"

def str_to_mask(input_str: str, universe: str) -> int:
    """Encode a set string into a bitmask, ignoring character order and commas."""
    cleaned = input_str.strip("{}").replace(",", "").replace(" ", "").upper()
    mask = 0
    for char in cleaned:
        mask |= 1 << universe.index(char)
    return mask


def generate_random_bits(size: int, count: int) -> int:
    """Generates a random bitmask of `size` bits with `count` bits set to 1."""
    positions = random.sample(range(size), count)
    mask = 0
    for pos in positions:
        mask |= (1 << pos)
    return mask


@dataclass(frozen=True)
class FunctionalDependency:
    det: int  # Determinant bitmask (X)
    dpd: int  # Dependent bitmask (Y)

    def is_trivial(self) -> bool:
        """True if Y is a subset of X."""
        return (self.dpd & ~self.det) == 0

    def split_rhs(self) -> list[FunctionalDependency]:
        """Splits X -> YZ into singleton RHS dependencies X -> Y, X -> Z."""
        singles = []
        temp = self.dpd
        while temp:
            lowest_bit = temp & -temp  # Isolates rightmost '1' bit
            singles.append(FunctionalDependency(self.det, lowest_bit))
            temp ^= lowest_bit
        return singles

    def format(self, universe: str) -> str:
        return f"{mask_to_str(self.det, universe)} -> {mask_to_str(self.dpd, universe)}"


class DependencySet:
    def __init__(self, fds: list[FunctionalDependency] | None = None) -> None:
        # Deduplicate while preserving insertion order
        self.fds: list[FunctionalDependency] = list(dict.fromkeys(fds or []))

    def closure(self, attr_mask: int) -> int:
        """Computes attribute closure (X+) using bitmask operations."""
        result = attr_mask
        changed = True
        while changed:
            changed = False
            for fd in self.fds:
                if (result & fd.det) == fd.det and (result & fd.dpd) != fd.dpd:
                    result |= fd.dpd
                    changed = True
        return result

    def covers(self, other: DependencySet) -> bool:
        """True if every FD in `other` is implied by `self`."""
        return all((self.closure(fd.det) & fd.dpd) == fd.dpd for fd in other.fds)

    def is_equivalent_to(self, other: DependencySet) -> bool:
        return self.covers(other) and other.covers(self)

    def minimal_cover(self) -> DependencySet:
        """Computes a canonical/minimal cover for this set of FDs."""
        # Step 1: Split RHS into single attributes & remove trivial FDs
        current: list[FunctionalDependency] = []
        for fd in self.fds:
            for single in fd.split_rhs():
                if not single.is_trivial() and single not in current:
                    current.append(single)

        # Step 2: Remove extraneous attributes from LHS
        reduced_lhs: list[FunctionalDependency] = []
        for i, fd in enumerate(current):
            det = fd.det
            temp = det
            while temp:
                bit = temp & -temp
                temp ^= bit
                candidate_det = det ^ bit
                if candidate_det == 0:
                    continue
                # Check if candidate_det+ still contains fd.dpd
                test_set = DependencySet(current[:i] + [FunctionalDependency(candidate_det, fd.dpd)] + current[i + 1:])
                if (test_set.closure(candidate_det) & fd.dpd) == fd.dpd:
                    det = candidate_det
            reduced_lhs.append(FunctionalDependency(det, fd.dpd))

        # Deduplicate after LHS reduction
        current = list(dict.fromkeys(reduced_lhs))

        # Step 3: Remove redundant FDs
        i = 0
        while i < len(current):
            fd = current[i]
            without_fd = DependencySet(current[:i] + current[i + 1:])
            if (without_fd.closure(fd.det) & fd.dpd) == fd.dpd:
                current.pop(i)
            else:
                i += 1

        return DependencySet(current)

    def format(self, universe: str) -> str:
        formatted = ", ".join(fd.format(universe) for fd in self.fds)
        return f"{{{formatted}}}"


class RelationSchema:
    def __init__(self, universe: str, fds: DependencySet, attrs_mask: int | None = None) -> None:
        self.universe = universe
        self.attrs_mask = attrs_mask if attrs_mask is not None else (1 << len(universe)) - 1
        self.fds = fds

    @staticmethod
    def generate_random(attr_count: int, fd_count: int) -> RelationSchema:
        universe = string.ascii_uppercase[:attr_count]
        max_possible_fds = max(0, (1 << attr_count) - 2)
        fd_count = min(fd_count, max_possible_fds)

        det_map: dict[int, int] = {}

        for _ in range(fd_count):
            det_count = min(1 + math.floor(math.log(random.random()) / math.log(DET_RATIO)), attr_count - 1)
            det = generate_random_bits(size=attr_count, count=det_count)
            while det in det_map:
                det_count = min(1 + math.floor(math.log(random.random()) / math.log(DET_RATIO)), attr_count - 1)
                det = generate_random_bits(size=attr_count, count=det_count)

            dpd_count = min(1 + math.floor(math.log(random.random()) / math.log(DEP_RATIO)), attr_count)
            dpd = generate_random_bits(size=attr_count, count=dpd_count)

            # Enforce non-triviality (Y not a subset of X)
            if (dpd & ~det) == 0:
                available = [i for i in range(attr_count) if not (det & (1 << i))]
                dpd |= (1 << random.choice(available))

            det_map[det] = dpd

        fds = DependencySet([FunctionalDependency(det, dpd) for det, dpd in det_map.items()])
        return RelationSchema(universe, fds)

    def candidate_keys(self) -> list[int]:
        """Finds all candidate keys using level-wise search with superset pruning."""
        n = len(self.universe)
        keys: list[int] = []

        # Attributes that never appear on any RHS MUST be in every candidate key
        all_rhs = 0
        for fd in self.fds.fds:
            all_rhs |= fd.dpd
        essential = self.attrs_mask & ~all_rhs
        optional_bits = [i for i in range(n) if (self.attrs_mask >> i) & 1 and not ((essential >> i) & 1)]

        # Check essential set alone first
        if essential != 0 and self.fds.closure(essential) == self.attrs_mask:
            return [essential]

        for size in range(1, len(optional_bits) + 1):
            for combo in combinations(optional_bits, size):
                candidate = essential
                for bit_pos in combo:
                    candidate |= (1 << bit_pos)

                # Prune supersets of already-found minimal candidate keys
                if any((candidate & key) == key for key in keys):
                    continue

                if self.fds.closure(candidate) == self.attrs_mask:
                    keys.append(candidate)

        return keys

    def is_bcnf(self) -> bool:
        """True if every non-trivial FD has a superkey as its determinant."""
        for fd in self.fds.fds:
            if not fd.is_trivial() and self.fds.closure(fd.det) != self.attrs_mask:
                return False
        return True

    def is_3nf(self) -> bool:
        """True if every non-trivial FD either has a superkey LHS or only prime attributes on RHS."""
        prime_mask = 0
        for key in self.candidate_keys():
            prime_mask |= key

        for fd in self.fds.fds:
            if fd.is_trivial():
                continue
            is_superkey = self.fds.closure(fd.det) == self.attrs_mask
            rhs_all_prime = (fd.dpd & ~prime_mask) == 0
            if not (is_superkey or rhs_all_prime):
                return False
        return True

    def get_schema_string(self) -> str:
        return (
            f"Attributes:     {mask_to_str(self.attrs_mask, self.universe)}\n"
            f"Dependencies:   {self.fds.format(self.universe)}\n"
        )

    def get_candidate_key_string(self) -> str:
        return ", ".join(mask_to_str(k, self.universe) for k in self.candidate_keys())
    
    def __str__(self) -> str:
        keys_str = ", ".join(mask_to_str(k, self.universe) for k in self.candidate_keys())
        return (
            f"Attributes:     {mask_to_str(self.attrs_mask, self.universe)}\n"
            f"Dependencies:   {self.fds.format(self.universe)}\n"
            f"Minimal Cover:  {self.fds.minimal_cover().format(self.universe)}\n"
            f"Candidate Keys: [{keys_str}]\n"
            f"Normal Forms:   3NF={self.is_3nf()}, BCNF={self.is_bcnf()}"
        )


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

if __name__ == "__main__":
    schema = RelationSchema.generate_random(attr_count=5, fd_count=4)
    print(schema)