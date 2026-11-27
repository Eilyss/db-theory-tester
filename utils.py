import random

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