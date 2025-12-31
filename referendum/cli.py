"""
Command-line interface for the referendum system.

USAGE EXAMPLES:

1. Generate a keypair:
   $ python -m referendum generate-key --key-dir ~/.referendum/keys

2. Cast a vote:
   $ python -m referendum vote \\
       --referendum-id "2024-proposal-001" \\
       --choice "yes" \\
       --difficulty 16 \\
       --key-dir ~/.referendum/keys \\
       --bucket my-referendum-bucket

3. Verify all votes for a referendum:
   $ python -m referendum verify-ledger \\
       --referendum-id "2024-proposal-001" \\
       --bucket my-referendum-bucket

4. Count verified votes:
   $ python -m referendum count-votes \\
       --referendum-id "2024-proposal-001" \\
       --bucket my-referendum-bucket

5. Create S3 bucket:
   $ python -m referendum create-bucket \\
       --bucket my-referendum-bucket \\
       --region us-east-1
"""

import sys
import click
from pathlib import Path
from referendum import crypto, pow as pow_module, verify, count
from referendum.storage import VoteStorage, create_vote_object


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """
    Proof-of-Work Referendum System

    A CLI-based, publicly verifiable referendum system using PoW and cryptographic signatures.
    """
    pass


@cli.command()
@click.option('--key-dir', type=click.Path(), default='.referendum/keys',
              help='Directory to store keypair')
def generate_key(key_dir: str):
    """
    Generate an Ed25519 keypair for voting.

    The public key serves as your voter identity. Keep the private key secure
    as it is used to sign your votes.
    """
    key_path = Path(key_dir)

    try:
        # Generate keypair
        click.echo("Generating Ed25519 keypair...")
        private_key, public_key = crypto.generate_keypair()

        # Save to disk
        private_key_path, public_key_path = crypto.save_keypair(
            private_key, public_key, key_path
        )

        # Get public key hex for display
        public_key_hex = crypto.get_public_key_hex(public_key)

        click.echo(f"\nKeypair generated successfully!")
        click.echo(f"Private key: {private_key_path}")
        click.echo(f"Public key:  {public_key_path}")
        click.echo(f"\nYour voter ID (public key): {public_key_hex}")
        click.echo(f"\nKeep your private key secure. It is required to cast votes.")

    except Exception as e:
        click.echo(f"Error generating keypair: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--referendum-id', required=True, help='Referendum identifier')
@click.option('--choice', required=True, help='Your vote choice')
@click.option('--difficulty', required=True, type=int, help='Proof-of-work difficulty')
@click.option('--key-dir', type=click.Path(exists=True), default='.referendum/keys',
              help='Directory containing your keypair')
@click.option('--bucket', required=True, help='S3 bucket name for vote storage')
@click.option('--region', default=None, help='AWS region')
@click.option('--output', type=click.Path(), help='Save vote JSON to file (optional)')
def vote(referendum_id: str, choice: str, difficulty: int, key_dir: str,
         bucket: str, region: str, output: str):
    """
    Cast a vote with proof-of-work.

    This command:
    1. Loads your private key
    2. Computes proof-of-work (may take time depending on difficulty)
    3. Signs the vote
    4. Uploads to S3
    """
    key_path = Path(key_dir)
    private_key_path = key_path / "private_key.pem"

    if not private_key_path.exists():
        click.echo(f"Private key not found at {private_key_path}", err=True)
        click.echo("Run 'generate-key' first to create a keypair.", err=True)
        sys.exit(1)

    try:
        # Load private key
        click.echo("Loading keypair...")
        private_key = crypto.load_private_key(private_key_path)
        public_key = private_key.public_key()
        public_key_hex = crypto.get_public_key_hex(public_key)

        click.echo(f"Voter ID: {public_key_hex}")
        click.echo(f"Referendum: {referendum_id}")
        click.echo(f"Choice: {choice}")
        click.echo(f"Difficulty: {difficulty}")

        # Compute proof-of-work
        click.echo("\nComputing proof-of-work (this may take a while)...")
        difficulty_info = pow_module.get_pow_difficulty_info(difficulty)
        click.echo(f"Expected attempts: ~{int(difficulty_info['expected_attempts'])}")

        nonce, pow_hash = pow_module.find_valid_nonce(
            referendum_id, public_key_hex, choice, difficulty
        )
        pow_hash_hex = pow_hash.hex()

        click.echo(f"Found valid nonce: {nonce}")
        click.echo(f"PoW hash: {pow_hash_hex}")

        # Create and sign vote message
        click.echo("\nSigning vote...")
        message = verify.create_vote_message(
            referendum_id, public_key_hex, choice, nonce, pow_hash_hex
        )
        signature = crypto.sign_message(private_key, message)
        signature_hex = signature.hex()

        # Create vote object
        vote_obj = create_vote_object(
            referendum_id=referendum_id,
            public_key_hex=public_key_hex,
            choice=choice,
            nonce=nonce,
            difficulty=difficulty,
            signature_hex=signature_hex,
            pow_hash_hex=pow_hash_hex,
        )

        # Save to file if requested
        if output:
            import json
            output_path = Path(output)
            output_path.write_text(json.dumps(vote_obj, indent=2))
            click.echo(f"Vote saved to: {output_path}")

        # Upload to S3
        click.echo(f"\nUploading vote to S3 bucket '{bucket}'...")
        storage = VoteStorage(bucket, region)
        object_key = storage.upload_vote(vote_obj)

        click.echo(f"Vote uploaded successfully!")
        click.echo(f"S3 object key: {object_key}")
        click.echo(f"\nYour vote has been cast and is now part of the public ledger.")

    except Exception as e:
        click.echo(f"Error casting vote: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--referendum-id', required=True, help='Referendum identifier')
@click.option('--bucket', required=True, help='S3 bucket name')
@click.option('--region', default=None, help='AWS region')
@click.option('--output', type=click.Path(), help='Save report to file (optional)')
def verify_ledger(referendum_id: str, bucket: str, region: str, output: str):
    """
    Download and verify all votes for a referendum.

    This command:
    1. Downloads all votes from S3
    2. Verifies cryptographic signatures
    3. Verifies proof-of-work
    4. Checks for duplicates
    5. Produces a validation report
    """
    try:
        # Download votes
        click.echo(f"Downloading votes for referendum '{referendum_id}' from bucket '{bucket}'...")
        storage = VoteStorage(bucket, region)
        votes = storage.download_all_votes(referendum_id)

        click.echo(f"Downloaded {len(votes)} votes")

        # Verify ledger
        click.echo("\nVerifying votes...")
        report = verify.verify_ledger(votes, referendum_id)

        # Format and display report
        report_text = verify.format_verification_report(report)
        click.echo("\n" + report_text)

        # Save to file if requested
        if output:
            output_path = Path(output)
            output_path.write_text(report_text)
            click.echo(f"\nReport saved to: {output_path}")

        # Exit with error code if verification failed
        if report.invalid_votes > 0:
            sys.exit(1)

    except Exception as e:
        click.echo(f"Error verifying ledger: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--referendum-id', required=True, help='Referendum identifier')
@click.option('--bucket', required=True, help='S3 bucket name')
@click.option('--region', default=None, help='AWS region')
@click.option('--output', type=click.Path(), help='Save tally to file (optional)')
@click.option('--json', 'json_output', is_flag=True, help='Output as JSON')
def count_votes(referendum_id: str, bucket: str, region: str, output: str,
                json_output: bool):
    """
    Download, verify, and count votes for a referendum.

    This command:
    1. Downloads all votes from S3
    2. Verifies all votes
    3. Counts only valid votes
    4. Produces a deterministic tally with verification hashes
    """
    try:
        # Download votes
        click.echo(f"Downloading votes for referendum '{referendum_id}' from bucket '{bucket}'...")
        storage = VoteStorage(bucket, region)
        votes = storage.download_all_votes(referendum_id)

        click.echo(f"Downloaded {len(votes)} votes")

        # Verify ledger
        click.echo("Verifying votes...")
        report = verify.verify_ledger(votes, referendum_id)

        click.echo(f"Valid votes: {report.valid_votes}")
        click.echo(f"Invalid votes: {report.invalid_votes}")

        if report.invalid_votes > 0:
            click.echo("\nWarning: Some votes were invalid and will not be counted.")

        # Count votes
        click.echo("\nCounting votes...")
        tally = count.count_votes(report.valid_vote_list, referendum_id)

        # Format output
        if json_output:
            tally_text = count.export_tally_json(tally)
        else:
            tally_text = count.format_tally_report(tally)

        click.echo("\n" + tally_text)

        # Save to file if requested
        if output:
            output_path = Path(output)
            output_path.write_text(tally_text)
            click.echo(f"\nTally saved to: {output_path}")

    except Exception as e:
        click.echo(f"Error counting votes: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--bucket', required=True, help='S3 bucket name')
@click.option('--region', default='us-east-1', help='AWS region')
def create_bucket(bucket: str, region: str):
    """
    Create an S3 bucket for storing votes.

    The bucket will be created with versioning enabled for immutability.
    """
    try:
        click.echo(f"Creating S3 bucket '{bucket}' in region '{region}'...")
        storage = VoteStorage(bucket, region)

        if storage.check_bucket_exists():
            click.echo(f"Bucket '{bucket}' already exists.")
        else:
            storage.create_bucket(region)
            click.echo(f"Bucket '{bucket}' created successfully with versioning enabled.")

    except Exception as e:
        click.echo(f"Error creating bucket: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--referendum-id', required=True, help='Referendum identifier to monitor')
@click.option('--bucket', required=True, help='S3 bucket name')
@click.option('--region', default=None, help='AWS region')
@click.option('--key-dir', type=click.Path(), default='.referendum/keys',
              help='Directory containing your keypair')
def interactive(referendum_id: str, bucket: str, region: str, key_dir: str):
    """
    Launch interactive Terminal UI.

    This command opens a modern terminal interface with:
    - Left panel: Real-time admin dashboard showing live results
    - Right panel: Interactive voting interface
    - Bottom panel: Event log showing system messages

    The dashboard auto-refreshes every 5 seconds to show the latest results.
    You can vote directly from the UI without switching terminals.

    Keyboard shortcuts:
    - Q or Ctrl+C: Quit
    - R: Manual refresh
    """
    try:
        from referendum.tui import run_tui

        click.echo(f"Launching interactive TUI for referendum '{referendum_id}'...")
        click.echo("Press Q or Ctrl+C to exit.\n")

        run_tui(referendum_id, bucket, region, key_dir)

    except ImportError:
        click.echo(
            "Error: Textual library not installed.\n"
            "Install with: pip install textual rich",
            err=True
        )
        sys.exit(1)
    except Exception as e:
        click.echo(f"Error launching TUI: {e}", err=True)
        sys.exit(1)


if __name__ == '__main__':
    cli()
