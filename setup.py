"""
Setup configuration for the referendum system.
"""

from setuptools import setup, find_packages

setup(
    name='referendum',
    version='1.0.0',
    description='Proof-of-Work based referendum system with cryptographic verification',
    author='Referendum System',
    python_requires='>=3.10',
    packages=find_packages(),
    install_requires=[
        'cryptography>=41.0.0',
        'boto3>=1.28.0',
        'click>=8.1.0',
        'textual>=0.47.0',
        'rich>=13.7.0',
    ],
    entry_points={
        'console_scripts': [
            'referendum=referendum.cli:cli',
        ],
    },
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: Developers',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
    ],
)
