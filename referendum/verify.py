"""
Verification logic for the referendum system.

This module implements deterministic verification of votes downloaded from
untrusted storage. All votes must pass cryptographic and PoW verification
before being counted.

VERIFICATION RULES:
1. Cryptographic signature must be valid for the vote message
2. Proof-of-work must meet the difficulty requirement
3. Each public key may only vote once (no duplicates)
4. All required fields must be present and properly formatted
5. The PoW hash must match the recomputed value

DETERMINISM:
- Verification results must be identical across all machines
- Verification order does not affect which votes are valid
- Invalid votes are logged but do not affect valid votes
"""

import hashlib
import json
from typing import List, Dict, Any, Tuple, Set
from dataclasses import dataclass
from referendum import crypto, pow as pow_module


@dataclass
class VerificationResult:
    """Result of verifying a single vote."""
    vote: Dict[str, Any]
    is_valid: bool
    errors: List[str]


@dataclass
class LedgerReport:
    """Complete verification report for a referendum ledger."""
    referendum_id: str
    total_votes: int
    valid_votes: int
    invalid_votes: int
    duplicate_votes: int
    valid_vote_list: List[Dict[str, Any]]
    invalid_vote_list: List[VerificationResult]


def verify_vote_structure(vote: Dict[str, Any]) -> List[str]:
    """
    Verify that a vote has all required fields with correct types.

    Args:
        vote: Vote dictionary to check

    Returns:
        List of error messages (empty if valid)
    """
    errors = []
    required_fields = {
        'referendum_id': str,
        'public_key': str,
        'choice': str,
        'nonce': int,
        'difficulty': int,
        'signature': str,
        'pow_hash': str,
        'timestamp': str,
        'version': str,
    }

    for field, expected_type in required_fields.items():
        if field not in vote:
            errors.append(f"Missing required field: {field}")
        elif not isinstance(vote[field], expected_type):
            errors.append(
                f"Field {field} has wrong type: expected {expected_type.__name__}, "
                f"got {type(vote[field]).__name__}"
            )

    return errors


def create_vote_message(referendum_id: str, public_key_hex: str,
                        choice: str, nonce: int, pow_hash_hex: str) -> bytes:
    """
    Create the canonical message that should be signed.

    This message format must match what was signed during vote creation.
    The message includes all vote parameters to prevent tampering.

    Args:
        referendum_id: Referendum identifier
        public_key_hex: Voter's public key
        choice: Vote choice
        nonce: PoW nonce
        pow_hash_hex: PoW hash result

    Returns:
        Canonical message bytes for signing/verification
    """
    # Create deterministic message representation
    message_dict = {
        'referendum_id': referendum_id,
        'public_key': public_key_hex,
        'choice': choice,
        'nonce': nonce,
        'pow_hash': pow_hash_hex,
    }
    # Use sorted JSON for determinism
    message_json = json.dumps(message_dict, sort_keys=True)
    return message_json.encode('utf-8')


def verify_single_vote(vote: Dict[str, Any]) -> VerificationResult:
    """
    Verify all properties of a single vote.

    Checks:
    1. Vote structure (all required fields present)
    2. Proof-of-work validity
    3. Cryptographic signature validity

    Args:
        vote: Vote dictionary to verify

    Returns:
        VerificationResult with validation details
    """
    errors = []

    # Check structure
    structure_errors = verify_vote_structure(vote)
    if structure_errors:
        return VerificationResult(
            vote=vote,
            is_valid=False,
            errors=structure_errors
        )

    # Extract vote fields
    referendum_id = vote['referendum_id']
    public_key_hex = vote['public_key']
    choice = vote['choice']
    nonce = vote['nonce']
    difficulty = vote['difficulty']
    signature_hex = vote['signature']
    pow_hash_hex = vote['pow_hash']

    # Verify proof-of-work
    try:
        pow_valid = pow_module.verify_pow(
            referendum_id, public_key_hex, choice, nonce, difficulty
        )
        if not pow_valid:
            errors.append("Proof-of-work verification failed")

        # Verify that the stored PoW hash matches the recomputed one
        computed_pow_hash = pow_module.compute_pow_hash(
            referendum_id, public_key_hex, choice, nonce
        )
        if computed_pow_hash.hex() != pow_hash_hex:
            errors.append(
                f"PoW hash mismatch: stored={pow_hash_hex}, "
                f"computed={computed_pow_hash.hex()}"
            )
    except Exception as e:
        errors.append(f"PoW verification error: {str(e)}")

    # Verify cryptographic signature
    try:
        public_key = crypto.public_key_from_hex(public_key_hex)
        signature = bytes.fromhex(signature_hex)

        # Recreate the signed message
        message = create_vote_message(
            referendum_id, public_key_hex, choice, nonce, pow_hash_hex
        )

        signature_valid = crypto.verify_signature(public_key, signature, message)
        if not signature_valid:
            errors.append("Cryptographic signature verification failed")
    except Exception as e:
        errors.append(f"Signature verification error: {str(e)}")

    is_valid = len(errors) == 0
    return VerificationResult(vote=vote, is_valid=is_valid, errors=errors)


def verify_ledger(votes: List[Dict[str, Any]],
                  referendum_id: str) -> LedgerReport:
    """
    Verify an entire ledger of votes for a referendum.

    This performs complete verification including:
    - Individual vote verification (PoW + signature)
    - Duplicate detection (one vote per public key)
    - Referendum ID consistency

    The function is deterministic and will produce the same results
    regardless of the order of votes in the input list.

    Args:
        votes: List of vote dictionaries (unverified)
        referendum_id: Expected referendum ID

    Returns:
        LedgerReport with complete verification results
    """
    seen_public_keys: Set[str] = set()
    valid_votes: List[Dict[str, Any]] = []
    invalid_votes: List[VerificationResult] = []
    duplicate_count = 0

    for vote in votes:
        # Check referendum ID match
        if vote.get('referendum_id') != referendum_id:
            invalid_votes.append(VerificationResult(
                vote=vote,
                is_valid=False,
                errors=[f"Referendum ID mismatch: expected {referendum_id}, "
                       f"got {vote.get('referendum_id')}"]
            ))
            continue

        # Verify the vote
        result = verify_single_vote(vote)

        if not result.is_valid:
            invalid_votes.append(result)
            continue

        # Check for duplicates (one vote per public key)
        public_key = vote['public_key']
        if public_key in seen_public_keys:
            duplicate_count += 1
            invalid_votes.append(VerificationResult(
                vote=vote,
                is_valid=False,
                errors=[f"Duplicate vote: public key {public_key} has already voted"]
            ))
            continue

        # Vote is valid
        seen_public_keys.add(public_key)
        valid_votes.append(vote)

    return LedgerReport(
        referendum_id=referendum_id,
        total_votes=len(votes),
        valid_votes=len(valid_votes),
        invalid_votes=len(invalid_votes),
        duplicate_votes=duplicate_count,
        valid_vote_list=valid_votes,
        invalid_vote_list=invalid_votes,
    )


def format_verification_report(report: LedgerReport) -> str:
    """
    Format a verification report as human-readable text.

    Args:
        report: LedgerReport to format

    Returns:
        Formatted report string
    """
    lines = [
        f"Verification Report for Referendum: {report.referendum_id}",
        "=" * 60,
        f"Total votes downloaded: {report.total_votes}",
        f"Valid votes: {report.valid_votes}",
        f"Invalid votes: {report.invalid_votes}",
        f"Duplicate votes: {report.duplicate_votes}",
        "",
    ]

    if report.invalid_votes:
        lines.append("Invalid Votes:")
        lines.append("-" * 60)
        for result in report.invalid_vote_list:
            public_key = result.vote.get('public_key', 'unknown')
            lines.append(f"  Public Key: {public_key[:16]}...")
            for error in result.errors:
                lines.append(f"    - {error}")
            lines.append("")

    lines.append("Verification Status: " +
                ("PASS" if report.invalid_votes == 0 else "FAIL"))

    return "\n".join(lines)
