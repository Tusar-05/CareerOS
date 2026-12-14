"""Test fixtures for CareerOS QA suite."""

from pathlib import Path

FIXTURES_DIR = Path(__file__).parent

# Profile archetypes for invariant testing
PROFILE_ARCHETYPES = {
    "complete": "S001",  # Strong full-stack profile
    "sparse": "S011",    # Minimal skills, no projects
    "ambiguous": "S004", # Early year, limited experience
    "contradictory": "S015",  # Claims ML expertise, verify evidence
    "explicit_gap": "S014",   # Cybersecurity student with explicit gaps
    "non_cs_embedded": "S003",  # Embedded systems track
    "non_cs_robotics": "S009",  # Robotics/IoT track
    "non_cs_vlsi": "S019",      # VLSI/Hardware track
    "non_cs_networking": "S020", # Networking track
}

# Expected skill statuses for specific profiles
EXPECTED_STATUSES = {
    "S001": {
        "Python": "DEMONSTRATED",
        "React": "DEMONSTRATED",
        "Node.js": "DEMONSTRATED",
        "Git": "DEMONSTRATED",
        "SQL": "DEMONSTRATED",
        "Java": "SELF_REPORTED",
    },
    "S011": {
        "Python": "SELF_REPORTED",
        "HTML/CSS": "SELF_REPORTED",
    },
    "S014": {
        "Python": "DEMONSTRATED",
        "Linux": "DEMONSTRATED",
        "Wireshark": "DEMONSTRATED",
        "Nmap": "DEMONSTRATED",
        "Cybersecurity": "CERTIFIED",
        "Network Security": "SELF_REPORTED",
    },
}

# Role IDs for testing
TEST_ROLES = [
    "frontend-developer",
    "fullstack-developer",
    "backend-developer",
    "ml-engineer",
    "data-scientist",
    "cybersecurity-analyst",
    "embedded-software-engineer",
    "robotics-engineer",
    "vlsi-design-engineer",
    "network-engineer",
]

# Learning resource IDs for testing
TEST_RESOURCES = [
    "res-001",  # Python Tutorial
    "res-004",  # Learn React
    "res-013",  # FastAPI Tutorial
    "res-044",  # PyTorch Basics
    "res-076",  # TryHackMe Pre Security
    "res-098",  # Programming Embedded Systems
    "res-117",  # ROS 2 Tutorials
    "res-108",  # NPTEL VLSI Design
    "res-090",  # Cisco Networking Basics
]
