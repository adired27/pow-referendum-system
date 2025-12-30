"""
Vote counting and tallying for the referendum system.

This module implements deterministic vote counting. Given a list of verified
votes, it produces a reproducible tally and result hash that can be verified
by anyone running the same algorithm.

DETERMINISM REQUIREMENTS:
- Results must be identical across all machines
- Vote order must not affect the final tally
- The result hash must be reproducible
- All operations must be deterministic (no randomness, no system time)
"""

import hashlib
import json
from typing import Dict, List, Any
from collections import Counter
from dataclasses import dataclass


@dataclass
class TallyResult:
    """Result of counting votes for a referendum."""
    referendum_id: str
    total_votes: int
    vote_counts: Dict[str, int]
    winner: str
    result_hash: str
    vote_list_hash: str


def create_canonical_vote_representation(vote: Dict[str, Any]) -> str:
    """
    Create a canonical string representation of a vote for hashing.

    This ensures that the same vote always produces the same hash,
    regardless of dictionary order or formatting.

    Args:
        vote: Vote dictionary

    Returns:
        Canonical JSON string representation
    """
    # Include only the fields that define the vote's identity
    canonical_fields = {
        'referendum_id': vote['referendum_id'],
        'public_key': vote['public_key'],
        'choice': vote['choice'],
        'nonce': vote['nonce'],
        'pow_hash': vote['pow_hash'],
        'signature': vote['signature'],
    }
    return json.dumps(canonical_fields, sort_keys=True, separators=(',', ':'))


def compute_vote_list_hash(votes: List[Dict[str, Any]]) -> str:
    """
    Compute a deterministic hash of the entire vote list.

    The votes are sorted by public key before hashing to ensure
    determinism regardless of input order.

    Args:
        votes: List of verified votes

    Returns:
        Hex hash of the vote list
    """
    # Sort votes by public key for determinism
    sorted_votes = sorted(votes, key=lambda v: v['public_key'])

    # Hash each vote and combine
    hasher = hashlib.sha256()
    for vote in sorted_votes:
        vote_repr = create_canonical_vote_representation(vote)
        hasher.update(vote_repr.encode('utf-8'))

    return hasher.hexdigest()


def compute_result_hash(referendum_id: str, vote_counts: Dict[str, int],
                        total_votes: int, vote_list_hash: str) -> str:
    """
    Compute a deterministic hash of the final tally result.

    This hash serves as a commitment to the final result and can be
    used to verify that two independent tallies agree.

    Args:
        referendum_id: Referendum identifier
        vote_counts: Dictionary mapping choices to counts
        total_votes: Total number of votes
        vote_list_hash: Hash of the complete vote list

    Returns:
        Hex hash of the result
    """
    # Create canonical result representation
    result_dict = {
        'referendum_id': referendum_id,
        'total_votes': total_votes,
        'vote_counts': dict(sorted(vote_counts.items())),  # Sort for determinism
        'vote_list_hash': vote_list_hash,
    }

    result_json = json.dumps(result_dict, sort_keys=True, separators=(',', ':'))
    result_hash = hashlib.sha256(result_json.encode('utf-8')).hexdigest()
    return result_hash


def count_votes(votes: List[Dict[str, Any]], referendum_id: str) -> TallyResult:
    """
    Count votes and produce a deterministic tally result.

    This function assumes all votes have already been verified.
    It produces a reproducible tally that can be verified by anyone.

    Args:
        votes: List of verified votes
        referendum_id: Referendum identifier

    Returns:
        TallyResult with complete counting information
    """
    # Count votes for each choice
    choices = [vote['choice'] for vote in votes]
    vote_counts = dict(Counter(choices))

    # Determine winner (choice with most votes)
    # In case of tie, use lexicographic order for determinism
    if vote_counts:
        max_count = max(vote_counts.values())
        winners = [choice for choice, count in vote_counts.items()
                  if count == max_count]
        winner = sorted(winners)[0]  # Deterministic tie-breaking
    else:
        winner = "NO_VOTES"

    # Compute hashes for verification
    vote_list_hash = compute_vote_list_hash(votes)
    result_hash = compute_result_hash(
        referendum_id, vote_counts, len(votes), vote_list_hash
    )

    return TallyResult(
        referendum_id=referendum_id,
        total_votes=len(votes),
        vote_counts=vote_counts,
        winner=winner,
        result_hash=result_hash,
        vote_list_hash=vote_list_hash,
    )


def format_tally_report(tally: TallyResult) -> str:
    """
    Format a tally result as human-readable text.

    Args:
        tally: TallyResult to format

    Returns:
        Formatted report string
    """
    lines = [
        f"Vote Count for Referendum: {tally.referendum_id}",
        "=" * 60,
        f"Total valid votes: {tally.total_votes}",
        "",
        "Results:",
        "-" * 60,
    ]

    if tally.vote_counts:
        # Sort by count (descending) then by choice name (ascending)
        sorted_choices = sorted(
            tally.vote_counts.items(),
            key=lambda x: (-x[1], x[0])
        )

        for choice, count in sorted_choices:
            percentage = (count / tally.total_votes * 100) if tally.total_votes > 0 else 0
            winner_marker = " (WINNER)" if choice == tally.winner else ""
            lines.append(f"  {choice}: {count} votes ({percentage:.1f}%){winner_marker}")
    else:
        lines.append("  No votes recorded")

    lines.extend([
        "",
        "Verification Hashes:",
        "-" * 60,
        f"Vote list hash: {tally.vote_list_hash}",
        f"Result hash: {tally.result_hash}",
        "",
        "These hashes can be used to verify that independent tallies agree.",
        "Anyone with access to the vote ledger can recompute these hashes",
        "and verify the result independently.",
    ])

    return "\n".join(lines)


def export_tally_json(tally: TallyResult) -> str:
    """
    Export tally result as JSON for programmatic use.

    Args:
        tally: TallyResult to export

    Returns:
        JSON string representation
    """
    result = {
        'referendum_id': tally.referendum_id,
        'total_votes': tally.total_votes,
        'vote_counts': tally.vote_counts,
        'winner': tally.winner,
        'result_hash': tally.result_hash,
        'vote_list_hash': tally.vote_list_hash,
    }
    return json.dumps(result, indent=2, sort_keys=True)
