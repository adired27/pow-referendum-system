"""
Storage operations for the referendum system.

This module handles interaction with AWS S3 for storing and retrieving votes.
S3 is treated as untrusted append-only storage - the system verifies all
data retrieved from S3 and does not rely on S3 for correctness guarantees.

THREAT MODEL:
- S3 could be compromised or malicious
- S3 could serve corrupted or tampered data
- S3 could omit votes or serve them out of order
- System must verify all cryptographic properties client-side
"""

import json
import boto3
from typing import List, Dict, Any, Optional
from datetime import datetime
from botocore.exceptions import ClientError


class VoteStorage:
    """
    Handles storage and retrieval of votes from S3.

    Each vote is stored as an immutable JSON object in S3.
    Object keys are structured as: {referendum_id}/votes/{public_key_hex}.json
    """

    def __init__(self, bucket_name: str, region: Optional[str] = None):
        """
        Initialize S3 storage interface.

        Args:
            bucket_name: Name of the S3 bucket
            region: AWS region (optional, uses default if not specified)
        """
        self.bucket_name = bucket_name
        if region:
            self.s3_client = boto3.client('s3', region_name=region)
        else:
            self.s3_client = boto3.client('s3')

    def upload_vote(self, vote: Dict[str, Any]) -> str:
        """
        Upload a vote object to S3.

        The vote is stored as JSON with the public key as the object key
        to enforce one-vote-per-key at the storage level.

        Args:
            vote: Vote dictionary containing all vote data

        Returns:
            S3 object key where vote was stored

        Raises:
            ClientError: If S3 operation fails
        """
        referendum_id = vote['referendum_id']
        public_key = vote['public_key']

        # Create deterministic object key: referendum_id/votes/public_key.json
        object_key = f"{referendum_id}/votes/{public_key}.json"

        # Convert vote to canonical JSON (sorted keys, no whitespace)
        vote_json = json.dumps(vote, sort_keys=True, separators=(',', ':'))

        try:
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=object_key,
                Body=vote_json.encode('utf-8'),
                ContentType='application/json',
                # Add metadata for tracking
                Metadata={
                    'referendum_id': referendum_id,
                    'timestamp': datetime.utcnow().isoformat(),
                }
            )
            return object_key
        except ClientError as e:
            raise Exception(f"Failed to upload vote to S3: {e}")

    def download_all_votes(self, referendum_id: str) -> List[Dict[str, Any]]:
        """
        Download all votes for a given referendum from S3.

        This retrieves all vote objects and parses them. The votes are
        returned unsorted and unverified - verification happens separately.

        Args:
            referendum_id: Referendum identifier

        Returns:
            List of vote dictionaries (unverified)

        Raises:
            ClientError: If S3 operation fails
        """
        prefix = f"{referendum_id}/votes/"
        votes = []

        try:
            # List all objects with the referendum prefix
            paginator = self.s3_client.get_paginator('list_objects_v2')
            pages = paginator.paginate(Bucket=self.bucket_name, Prefix=prefix)

            for page in pages:
                if 'Contents' not in page:
                    continue

                for obj in page['Contents']:
                    # Download each vote object
                    response = self.s3_client.get_object(
                        Bucket=self.bucket_name,
                        Key=obj['Key']
                    )
                    vote_json = response['Body'].read().decode('utf-8')
                    vote = json.loads(vote_json)
                    votes.append(vote)

            return votes

        except ClientError as e:
            raise Exception(f"Failed to download votes from S3: {e}")

    def check_bucket_exists(self) -> bool:
        """
        Check if the configured S3 bucket exists and is accessible.

        Returns:
            True if bucket exists and is accessible, False otherwise
        """
        try:
            self.s3_client.head_bucket(Bucket=self.bucket_name)
            return True
        except ClientError:
            return False

    def create_bucket(self, region: Optional[str] = None) -> None:
        """
        Create the S3 bucket if it doesn't exist.

        Args:
            region: AWS region for bucket creation

        Raises:
            ClientError: If bucket creation fails
        """
        try:
            if region and region != 'us-east-1':
                self.s3_client.create_bucket(
                    Bucket=self.bucket_name,
                    CreateBucketConfiguration={'LocationConstraint': region}
                )
            else:
                # us-east-1 doesn't need LocationConstraint
                self.s3_client.create_bucket(Bucket=self.bucket_name)

            # Enable versioning for immutability
            self.s3_client.put_bucket_versioning(
                Bucket=self.bucket_name,
                VersioningConfiguration={'Status': 'Enabled'}
            )

        except ClientError as e:
            if e.response['Error']['Code'] != 'BucketAlreadyOwnedByYou':
                raise Exception(f"Failed to create bucket: {e}")


def create_vote_object(referendum_id: str, public_key_hex: str, choice: str,
                       nonce: int, difficulty: int, signature_hex: str,
                       pow_hash_hex: str, timestamp: Optional[str] = None) -> Dict[str, Any]:
    """
    Create a canonical vote object.

    This is the standard vote format used throughout the system.
    All fields are included to enable deterministic verification.

    Args:
        referendum_id: Referendum identifier
        public_key_hex: Voter's public key (hex)
        choice: Vote choice
        nonce: PoW nonce
        difficulty: PoW difficulty used
        signature_hex: Ed25519 signature (hex)
        pow_hash_hex: Resulting PoW hash (hex)
        timestamp: ISO 8601 timestamp (defaults to current time)

    Returns:
        Canonical vote dictionary
    """
    if timestamp is None:
        timestamp = datetime.utcnow().isoformat() + 'Z'

    return {
        'referendum_id': referendum_id,
        'public_key': public_key_hex,
        'choice': choice,
        'nonce': nonce,
        'difficulty': difficulty,
        'signature': signature_hex,
        'pow_hash': pow_hash_hex,
        'timestamp': timestamp,
        'version': '1.0',  # Schema version for future compatibility
    }
