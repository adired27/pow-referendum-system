"""
Entry point for running the referendum system as a module.

Usage: python -m referendum [command] [options]
"""

from referendum.cli import cli

if __name__ == '__main__':
    cli()
