import json
import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
input_file = os.path.join(REPO_ROOT, 'tools', 'salts.json')
output_file = os.path.join(REPO_ROOT, 'src', 'uin_hash_salt.py')

try:
    with open(input_file, 'r') as file:
        try:
            data = json.load(file)
        except json.JSONDecodeError as e:
            print(f"Error reading JSON: {e}")
            exit(1)

    if "uin_hash_salt" in data and isinstance(data["uin_hash_salt"], list):
        transformed_data = {str(entry["id"]): entry["salt"] for entry in data["uin_hash_salt"] if "id" in entry and "salt" in entry}

        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        with open(output_file, 'w') as file:
            file.write("salt = {\n")
            for key, value in transformed_data.items():
                file.write(f'    "{key}": "{value}",\n')
            file.write("}\n")

        print(f"Transformation complete. Output saved to '{output_file}'.")
    else:
        print("Invalid input JSON structure: Missing or malformed 'uin_hash_salt'.")
except FileNotFoundError:
    print(f"File '{input_file}' not found.")

