import json
from pathlib import Path
import os
from datetime import datetime, timezone, timedelta


root_dir = Path(__file__).resolve().parent.parent.parent

def save_to_pretty_json(json_data, file_name, path):
    file_path = path / file_name
    if file_path.exists():
        file_path.parent.mkdir(parents=True, exist_ok=True)

    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(json_data, f, ensure_ascii=False, indent=4)



if __name__ == "__main__":
    pass