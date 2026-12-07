from glob import glob

from setuptools import setup

package_name = "rosmaster_control"

setup(
    name = package_name,
    version = "0.1.0",
    packages = [package_name],
    data_files = [
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", glob("launch/*.launch.py")),
        ("share/" + package_name + "/config", glob("config/*.yaml")),
    ],
    install_requires = ["setuptools"],
    zip_safe = True,
    description = "ROSMASTER A1 control program for the web dashboard",
    license = "Proprietary",
    entry_points = {
        "console_scripts": [
            "main = rosmaster_control.main:main",
        ],
    },
)
