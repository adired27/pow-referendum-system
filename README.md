# Proof-of-Work Referendum System

A CLI-based referendum/voting system that uses proof-of-work and cryptographic signatures to create a publicly verifiable voting system. I built this to explore how blockchain-like consensus mechanisms could work without requiring an actual blockchain.

## Why I Built This

I wanted to understand how systems like Bitcoin prevent spam without a central authority. This project implements those concepts in a voting context - using proof-of-work to make vote spam expensive and cryptographic signatures to prevent forgery. The system stores votes in S3 (as untrusted storage), and anyone can download and verify the results independently.

Learned a lot about:
- Ed25519 digital signatures
- SHA256-based proof-of-work algorithms
- Deterministic result computation
- Building interactive terminal UIs with Python

## How It Works

This system enables voting with the following properties:

- **Public Verifiability**: Anyone can download the vote ledger and verify the results independently
- **Spam Prevention**: Proof-of-work makes bulk vote spam computationally expensive
- **Cryptographic Identity**: Ed25519 signatures ensure votes cannot be forged
- **Deterministic Results**: Vote tallies are reproducible across all machines
- **No Trust Required**: AWS S3 is used only as untrusted append-only storage

## Features

- Ed25519 keypair generation for voter identity
- SHA256-based proof-of-work to prevent spam
- Cryptographic signing of all votes
- S3 storage for public vote ledger
- Complete verification of all cryptographic properties
- Deterministic vote counting with verification hashes
- One vote per public key enforcement
- Interactive Terminal UI with real-time monitoring (built with Textual)

## Installation

### Prerequisites

- Python 3.10 or higher
- AWS credentials configured (for S3 access)
- pip package manager

### Setup Virtual Environment

Modern Python (3.10+) requires using a virtual environment:

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate  # On macOS/Linux
# OR
venv\Scripts\activate     # On Windows
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Install Package (Optional)

```bash
pip install -e .
```

**Important:** Always activate the virtual environment before using the CLI:
```bash
source venv/bin/activate
```

## Usage

### Quick Start: Interactive TUI

For the easiest experience, use the interactive Terminal UI:

```bash
python -m referendum interactive \
    --referendum-id "2024-proposal-001" \
    --bucket my-referendum-votes
```

This launches a split-screen interface with:
- Real-time admin dashboard (auto-refreshes every 5 seconds)
- Interactive voting form
- Event log showing system messages
- Mouse and keyboard navigation

### Traditional CLI Usage

For automation or scripting, use the traditional CLI commands:

### 1. Generate a Keypair

Before voting, generate an Ed25519 keypair. Your public key serves as your voter identity.

```bash
python -m referendum generate-key --key-dir ~/.referendum/keys
```

This creates:
- `~/.referendum/keys/private_key.pem` (keep secure!)
- `~/.referendum/keys/public_key.pem`

### 2. Create an S3 Bucket

Create a bucket to store votes:

```bash
python -m referendum create-bucket \
    --bucket my-referendum-votes \
    --region us-east-1
```

### 3. Cast a Vote

Vote on a referendum with proof-of-work:

```bash
python -m referendum vote \
    --referendum-id "2024-proposal-001" \
    --choice "yes" \
    --difficulty 16 \
    --key-dir ~/.referendum/keys \
    --bucket my-referendum-votes
```

**Difficulty Guidelines:**
- `difficulty 12`: ~4096 attempts, very fast (~0.1s)
- `difficulty 16`: ~65536 attempts, fast (~1-2s)
- `difficulty 20`: ~1 million attempts, moderate (~10-30s)
- `difficulty 24`: ~16 million attempts, slow (~3-5 minutes)

### 4. Verify the Ledger

Download and verify all votes for a referendum:

```bash
python -m referendum verify-ledger \
    --referendum-id "2024-proposal-001" \
    --bucket my-referendum-votes
```

This checks:
- Cryptographic signatures are valid
- Proof-of-work meets difficulty requirements
- No duplicate votes (one per public key)
- All votes are for the correct referendum

### 5. Count Votes

Verify and count all valid votes:

```bash
python -m referendum count-votes \
    --referendum-id "2024-proposal-001" \
    --bucket my-referendum-votes
```

Output includes:
- Vote tallies for each choice
- Winner determination (with deterministic tie-breaking)
- Verification hashes for result validation

Export as JSON:

```bash
python -m referendum count-votes \
    --referendum-id "2024-proposal-001" \
    --bucket my-referendum-votes \
    --json \
    --output results.json
```

## Architecture

### Module Structure

```
referendum/
├── __init__.py       # Package initialization
├── __main__.py       # CLI entry point
├── cli.py            # Command-line interface (Click)
├── crypto.py         # Ed25519 key generation, signing, verification
├── pow.py            # SHA256 proof-of-work computation
├── storage.py        # S3 upload/download operations
├── verify.py         # Vote verification logic
└── count.py          # Deterministic vote counting
```

### Vote Format

Votes are stored as JSON objects with the following canonical schema:

```json
{
  "referendum_id": "2024-proposal-001",
  "public_key": "a1b2c3...",
  "choice": "yes",
  "nonce": 12345,
  "difficulty": 16,
  "signature": "d4e5f6...",
  "pow_hash": "00001234...",
  "timestamp": "2024-01-01T12:00:00.000Z",
  "version": "1.0"
}
```

### Proof-of-Work Algorithm

The system uses SHA256-based PoW:

```
SHA256(referendum_id || public_key || choice || nonce) < target
```

where `target = 2^(256 - difficulty) - 1`

### Signature Scheme

Votes are signed using Ed25519 over a canonical message:

```json
{
  "referendum_id": "...",
  "public_key": "...",
  "choice": "...",
  "nonce": 12345,
  "pow_hash": "..."
}
```

## Security Considerations

### Threat Model

**Assumptions:**
- Voters can secure their private keys
- AWS S3 is available but not trusted for correctness
- Vote submission timestamps are not security-critical

**Protections:**
- Votes cannot be forged (Ed25519 signatures)
- Bulk spam is expensive (proof-of-work)
- Votes cannot be modified (cryptographic verification)
- Results are deterministically verifiable

**Known Limitations:**
- No protection against key theft (users must secure private keys)
- No privacy (all votes are public, linked to public keys)
- No vote updates (first vote per public key is final)
- Proof-of-work difficulty must be chosen appropriately

### Replay Attack Prevention

Each vote is bound to a specific referendum ID, preventing votes from being replayed to different referendums. The S3 storage model (one object per public key per referendum) provides natural deduplication.

## Deterministic Verification

The system guarantees that anyone can independently verify the results:

1. **Download**: Retrieve all votes from S3
2. **Verify**: Check all cryptographic properties
3. **Count**: Tally valid votes deterministically
4. **Hash**: Compare result hash with others

The result hash is computed as:

```
SHA256(referendum_id || total_votes || sorted(vote_counts) || vote_list_hash)
```

This hash serves as a commitment to the final result that can be compared across independent verifications.

## AWS Integration

### S3 Storage Model

- **Bucket**: Append-only storage for vote objects
- **Object Keys**: `{referendum_id}/votes/{public_key}.json`
- **Versioning**: Enabled for immutability
- **Trust**: S3 is treated as untrusted storage

### Lambda Integration (Optional)

The system can optionally use Lambda for vote submission:

- Lambda function receives vote JSON
- Validates basic structure (optional)
- Uploads to S3
- Returns confirmation

Lambda is not required - votes can be uploaded directly to S3.

## Testing

The system is currently tested manually. Here's a simple test to verify it works:

```bash
# Cast vote
python -m referendum vote \
    --referendum-id "test-001" \
    --choice "option-a" \
    --difficulty 12 \
    --bucket test-bucket \
    --output vote.json

# Verify
python -m referendum verify-ledger \
    --referendum-id "test-001" \
    --bucket test-bucket
```

## Known Issues & Future Improvements

Things I'd like to add:
- **Unit tests** - Currently only manually tested, need proper test coverage
- **Better difficulty calibration** - Auto-adjust based on recent submission times
- **Vote privacy** - All votes are currently public; explore zero-knowledge proofs
- **Multi-referendum support in TUI** - Currently have to restart for different referendums
- **Result caching** - Counting large numbers of votes can be slow
- **Better error messages** - Some AWS/crypto errors could be more user-friendly

## License

MIT License - feel free to use this code for learning or building your own systems.