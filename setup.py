"""Setup configuration for CleanMyDownloads."""

from setuptools import find_packages, setup

from clean_my_downloads import __version__

with open("README.md", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", encoding="utf-8") as fh:
    requirements = [
        line.strip()
        for line in fh
        if line.strip() and not line.startswith("#")
    ]

setup(
    name="clean-my-downloads",
    version=__version__,
    author="Eren Bezgin",
    author_email="eren@example.com",
    description=(
        "CLI tool to organize cluttered folders by extension "
        "and clean duplicate files with SHA-256 hash analysis."
    ),
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/erenbezgin/CleanMyDownloads",
    project_urls={
        "Bug Tracker": "https://github.com/erenbezgin/CleanMyDownloads/issues",
        "Source Code": "https://github.com/erenbezgin/CleanMyDownloads",
    },
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "clean-my-downloads=clean_my_downloads.cli:app",
            "cleandl=clean_my_downloads.cli:app",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Topic :: System :: Filesystems",
        "Topic :: Utilities",
    ],
    keywords="file-organizer duplicate-cleaner cli sha256 downloads cleanup",
)
