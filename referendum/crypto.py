"""
Cryptographic operations for the referendum system.

This module handles Ed25519 keypair generation, signing, and verification.
All operations use well-established cryptographic primitives.
"""

import os
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives import serialization
from typing import Tuple


def generate_keypair() -> Tuple[Ed25519PrivateKey, Ed25519PublicKey]:
    """
    Generate a new Ed25519 keypair.

    Returns:
        Tuple of (private_key, public_key)
    """
    private_key = Ed25519PrivateKey.generate()
    public_key = private_key.public_key()
    return private_key, public_key


def save_keypair(private_key: Ed25519PrivateKey, public_key: Ed25519PublicKey,
                 directory: Path) -> Tuple[Path, Path]:
    """
    Save keypair to disk in PEM format.

    Args:
        private_key: Ed25519 private key
        public_key: Ed25519 public key
        directory: Directory to save keys

    Returns:
        Tuple of (private_key_path, public_key_path)
    """
    directory.mkdir(parents=True, exist_ok=True)

    # Save private key
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )
    private_key_path = directory / "private_key.pem"
    private_key_path.write_bytes(private_pem)
    private_key_path.chmod(0o600)  # Restrict permissions

    # Save public key
    public_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )
    public_key_path = directory / "public_key.pem"
    public_key_path.write_bytes(public_pem)

    return private_key_path, public_key_path


def load_private_key(key_path: Path) -> Ed25519PrivateKey:
    """
    Load Ed25519 private key from PEM file.

    Args:
        key_path: Path to private key file

    Returns:
        Ed25519PrivateKey instance
    """
    private_pem = key_path.read_bytes()
    private_key = serialization.load_pem_private_key(
        private_pem,
        password=None
    )
    return private_key


def load_public_key(key_path: Path) -> Ed25519PublicKey:
    """
    Load Ed25519 public key from PEM file.

    Args:
        key_path: Path to public key file

    Returns:
        Ed25519PublicKey instance
    """
    public_pem = key_path.read_bytes()
    public_key = serialization.load_pem_public_key(public_pem)
    return public_key


def get_public_key_hex(public_key: Ed25519PublicKey) -> str:
    """
    Convert public key to hex string for use as voter identity.

    Args:
        public_key: Ed25519 public key

    Returns:
        Hex string representation of public key
    """
    public_bytes = public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw
    )
    return public_bytes.hex()


def public_key_from_hex(hex_string: str) -> Ed25519PublicKey:
    """
    Reconstruct Ed25519 public key from hex string.

    Args:
        hex_string: Hex representation of public key

    Returns:
        Ed25519PublicKey instance
    """
    public_bytes = bytes.fromhex(hex_string)
    return Ed25519PublicKey.from_public_bytes(public_bytes)


def sign_message(private_key: Ed25519PrivateKey, message: bytes) -> bytes:
    """
    Sign a message using Ed25519 private key.

    Args:
        private_key: Ed25519 private key
        message: Message bytes to sign

    Returns:
        Signature bytes
    """
    return private_key.sign(message)


def verify_signature(public_key: Ed25519PublicKey, signature: bytes,
                     message: bytes) -> bool:
    """
    Verify an Ed25519 signature.

    Args:
        public_key: Ed25519 public key
        signature: Signature bytes
        message: Original message bytes

    Returns:
        True if signature is valid, False otherwise
    """
    try:
        public_key.verify(signature, message)
        return True
    except Exception:
        return False
