"""
Proof-of-Work implementation for the referendum system.

This module implements SHA256-based proof-of-work to prevent spam votes.
The PoW requires finding a nonce such that:
    SHA256(referendum_id || public_key || choice || nonce) < target

where target is derived from the difficulty parameter.
"""

import hashlib
import struct
from typing import Tuple


def calculate_target(difficulty: int) -> int:
    """
    Calculate the target value from difficulty.

    The target is the maximum hash value that satisfies the PoW requirement.
    Higher difficulty means lower target (more leading zeros required).

    Args:
        difficulty: Difficulty level (number of leading zero bits required)

    Returns:
        Target value as integer
    """
    # Target has (256 - difficulty) bits set to 1
    # Equivalent to: 2^(256 - difficulty) - 1
    if difficulty >= 256:
        return 0
    return (1 << (256 - difficulty)) - 1


def compute_pow_hash(referendum_id: str, public_key_hex: str,
                     choice: str, nonce: int) -> bytes:
    """
    Compute the PoW hash for a given vote and nonce.

    Hash format: SHA256(referendum_id || public_key || choice || nonce)
    where nonce is encoded as 8-byte big-endian integer.

    Args:
        referendum_id: Referendum identifier
        public_key_hex: Voter's public key in hex
        choice: Vote choice
        nonce: Nonce value

    Returns:
        32-byte hash digest
    """
    hasher = hashlib.sha256()
    hasher.update(referendum_id.encode('utf-8'))
    hasher.update(public_key_hex.encode('utf-8'))
    hasher.update(choice.encode('utf-8'))
    # Encode nonce as 8-byte big-endian integer
    hasher.update(struct.pack('>Q', nonce))
    return hasher.digest()


def hash_to_int(hash_bytes: bytes) -> int:
    """
    Convert hash bytes to integer for comparison with target.

    Args:
        hash_bytes: Hash digest bytes

    Returns:
        Integer representation (big-endian)
    """
    return int.from_bytes(hash_bytes, byteorder='big')


def verify_pow(referendum_id: str, public_key_hex: str, choice: str,
               nonce: int, difficulty: int) -> bool:
    """
    Verify that a nonce satisfies the proof-of-work requirement.

    Args:
        referendum_id: Referendum identifier
        public_key_hex: Voter's public key in hex
        choice: Vote choice
        nonce: Claimed valid nonce
        difficulty: Required difficulty level

    Returns:
        True if PoW is valid, False otherwise
    """
    target = calculate_target(difficulty)
    pow_hash = compute_pow_hash(referendum_id, public_key_hex, choice, nonce)
    hash_int = hash_to_int(pow_hash)
    return hash_int <= target


def find_valid_nonce(referendum_id: str, public_key_hex: str,
                     choice: str, difficulty: int,
                     max_attempts: int = 10_000_000) -> Tuple[int, bytes]:
    """
    Find a valid nonce that satisfies the proof-of-work requirement.

    This is the mining function that searches for a valid nonce.
    It iterates through nonce values until finding one that produces
    a hash below the target threshold.

    Args:
        referendum_id: Referendum identifier
        public_key_hex: Voter's public key in hex
        choice: Vote choice
        difficulty: Required difficulty level
        max_attempts: Maximum number of nonces to try (prevents infinite loops)

    Returns:
        Tuple of (valid_nonce, resulting_hash)

    Raises:
        ValueError: If no valid nonce found within max_attempts
    """
    target = calculate_target(difficulty)

    for nonce in range(max_attempts):
        pow_hash = compute_pow_hash(referendum_id, public_key_hex, choice, nonce)
        hash_int = hash_to_int(pow_hash)

        if hash_int <= target:
            return nonce, pow_hash

    raise ValueError(
        f"Failed to find valid nonce within {max_attempts} attempts. "
        f"Try reducing difficulty or increasing max_attempts."
    )


def get_pow_difficulty_info(difficulty: int) -> dict:
    """
    Get information about a difficulty level.

    Args:
        difficulty: Difficulty level

    Returns:
        Dictionary with difficulty information
    """
    target = calculate_target(difficulty)
    # Approximate expected attempts: 2^difficulty
    expected_attempts = 2 ** difficulty if difficulty < 64 else float('inf')

    return {
        'difficulty': difficulty,
        'target': target,
        'target_hex': hex(target),
        'leading_zero_bits': difficulty,
        'expected_attempts': expected_attempts,
    }
