"""Download the experiment file from its publisher and verify its checksum."""
from nudge import data

if __name__ == "__main__":
    print("Verified", data.download())
