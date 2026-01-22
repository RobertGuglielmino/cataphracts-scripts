import json
import os

def load_data(filename):
    """Load data from a JSON file."""
    if os.path.exists(filename):
        print(f"Loading data from {filename}")
        with open(filename, 'r') as f:
            return json.load(f)
    return []

def save_data(filename, data):
    """Save data to a JSON file."""
    with open(filename, 'w') as f:
        json.dump(data, f, indent=2)