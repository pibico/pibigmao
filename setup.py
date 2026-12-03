from setuptools import setup, find_packages

with open("requirements.txt") as f:
	install_requires = f.read().strip().split("\n")

# get version from __version__ variable in pibigmao/__init__.py
from pibigmao import __version__ as version

setup(
	name="pibigmao",
	version=version,
	description="GMAO HVAC with AI and IoT",
	author="pibiCo",
	author_email="pibico.sl@gmail.com",
	packages=find_packages(),
	zip_safe=False,
	include_package_data=True,
	install_requires=install_requires
)
