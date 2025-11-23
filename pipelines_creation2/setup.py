#!/usr/bin/env python3
"""
Platform Engineering CLI Setup
"""
from setuptools import setup, find_packages

setup(
    name='platform-cli',
    version='1.0.0',
    description='Platform Engineering CLI - Self-service application packaging',
    author='Platform Team',
    packages=find_packages(),
    install_requires=[
        'pyyaml>=6.0',
        'jinja2>=3.1.0',
    ],
    entry_points={
        'console_scripts': [
            'platform=platform.cli:main',
        ],
    },
    python_requires='>=3.8',
)

