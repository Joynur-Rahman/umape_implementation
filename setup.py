"""
Setup configuration for UMAPE implementation.

Install with: pip install -e .
"""

from setuptools import setup, find_packages

setup(
    name="umape",
    version="2.0.0",
    description="UMAPE: UAV-Assisted Secure Mutual Authentication Protocol",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    author="UMAPE Development Team",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.8",
    install_requires=[
        "ecdsa>=0.18.0",
        "cryptography>=3.4.8",
    ],
    extras_require={
        "dev": [
            "pytest>=6.0",
            "pytest-asyncio>=0.21.0",
        ],
    },
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "Topic :: Security :: Cryptography",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "License :: OSI Approved :: MIT License",
    ],
    keywords="cryptography ecc mutual-authentication uav iot",
    url="https://github.com/Joynur-Rahman/umape_implementation",
)
