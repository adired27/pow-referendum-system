# Quick Start Guide

This guide will help you get started with the Proof-of-Work Referendum System in under 5 minutes.

## Setup (One Time)

1. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

   On Windows, use: `venv\Scripts\activate`

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure AWS credentials:**
   ```bash
   aws configure
   # Enter your AWS access key, secret key, and default region
   ```

4. **Generate your voting keypair:**
   ```bash
   python -m referendum generate-key
   ```
   This creates keys in `.referendum/keys/` by default.

**Note:** Always activate the virtual environment (`source venv/bin/activate`) before using the referendum CLI.

## Option A: Interactive Terminal UI (Recommended for Beginners)

The easiest way to get started is with the interactive TUI:

```bash
# Launch the interactive interface
python -m referendum interactive \
    --referendum-id "test-001" \
    --bucket my-test-referendum
```

This opens a modern split-screen terminal interface with:
- **Left panel**: Real-time admin dashboard with live vote counts
- **Right panel**: Interactive voting form
- **Bottom panel**: Event log showing all activities

Simply fill in the form and click "Submit Vote"! See [TUI_GUIDE.md](TUI_GUIDE.md) for details.

## Option B: Traditional CLI Commands

If you prefer command-line interface or need automation:

### Step 1: Create a test bucket
```bash
python -m referendum create-bucket --bucket my-test-referendum
```

### Step 2: Cast a vote
```bash
python -m referendum vote \
    --referendum-id "test-vote-001" \
    --choice "option-a" \
    --difficulty 12 \
    --bucket my-test-referendum
```

### Step 3: Verify the vote
```bash
python -m referendum verify-ledger \
    --referendum-id "test-vote-001" \
    --bucket my-test-referendum
```

### Step 4: Count votes
```bash
python -m referendum count-votes \
    --referendum-id "test-vote-001" \
    --bucket my-test-referendum
```

## Multi-Voter Test

To test with multiple voters:

```bash
# Generate keys for voter 1
python -m referendum generate-key --key-dir .referendum/voter1

# Generate keys for voter 2
python -m referendum generate-key --key-dir .referendum/voter2

# Voter 1 votes
python -m referendum vote \
    --referendum-id "multi-test-001" \
    --choice "yes" \
    --difficulty 12 \
    --key-dir .referendum/voter1 \
    --bucket my-test-referendum

# Voter 2 votes
python -m referendum vote \
    --referendum-id "multi-test-001" \
    --choice "no" \
    --difficulty 12 \
    --key-dir .referendum/voter2 \
    --bucket my-test-referendum

# Count the votes
python -m referendum count-votes \
    --referendum-id "multi-test-001" \
    --bucket my-test-referendum
```

## Understanding Difficulty

- **difficulty 12**: Very fast, ~4K attempts (~0.1 seconds)
- **difficulty 16**: Fast, ~65K attempts (~1-2 seconds)  ← **Recommended for testing**
- **difficulty 20**: Moderate, ~1M attempts (~10-30 seconds)
- **difficulty 24**: Slow, ~16M attempts (~3-5 minutes)

Higher difficulty = more spam protection, but longer voting time.

## Common Commands

### Help
```bash
python -m referendum --help
python -m referendum vote --help
```

### Export results as JSON
```bash
python -m referendum count-votes \
    --referendum-id "test-001" \
    --bucket my-test-referendum \
    --json \
    --output results.json
```

### Save verification report
```bash
python -m referendum verify-ledger \
    --referendum-id "test-001" \
    --bucket my-test-referendum \
    --output verification-report.txt
```

## Troubleshooting

### "Private key not found"
Generate a keypair first: `python -m referendum generate-key`

### "Bucket does not exist"
Create the bucket: `python -m referendum create-bucket --bucket YOUR-BUCKET-NAME`

### "AWS credentials not configured"
Run `aws configure` or set environment variables:
```bash
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
export AWS_DEFAULT_REGION=us-east-1
```

### Slow proof-of-work
Reduce difficulty for testing (use 12 or 16 instead of 20+)

## Next Steps

- Read the full [README.md](README.md) for architecture details
- Review the threat model and security considerations
- Explore the module documentation in the source code
- Test with multiple voters to see the system in action

## Production Use

For production referendums:

1. Choose appropriate difficulty (20-24 recommended)
2. Publish referendum ID and bucket name publicly
3. Communicate deadline for vote submission
4. After deadline, anyone can verify and count votes independently
5. Compare result hashes to ensure consensus
