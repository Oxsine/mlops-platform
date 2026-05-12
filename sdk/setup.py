from setuptools import find_packages, setup

setup(
    name="mlops-client",
    version="0.1.0",
    packages=find_packages(),
    install_requires=["httpx>=0.26.0"],
    python_requires=">=3.10",
)
