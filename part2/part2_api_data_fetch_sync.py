import os
import json
import requests
import boto3
import hashlib
from botocore.exceptions import NoCredentialsError

# -----------------------------
# CONFIGURATION
# -----------------------------
CONFIG = {
    "source_type": "api",  # options: api, local
    "target_type": "local",  # options: local, s3
    "api_url": "https://honolulu-api.datausa.io/tesseract/data.jsonrecords?cube=acs_yg_total_population_1&drilldowns=Year%2CNation&locale=en&measures=Population",
    "local_output_path": "./data/acs_population.json",
    "s3_bucket": "your-target-bucket-name",
    "s3_key": "rearc/part2/acs_population.json"
}


# -----------------------------
# HELPERS
# -----------------------------
def get_hash(data):
    """Generate a simple hash to detect content changes."""
    return hashlib.md5(json.dumps(data, sort_keys=True).encode("utf-8")).hexdigest()


def file_exists(path):
    return os.path.exists(path)


def read_local_file(path):
    with open(path, "r") as f:
        return json.load(f)


def read_s3_file(bucket, key):
    s3 = boto3.client("s3")
    try:
        response = s3.get_object(Bucket=bucket, Key=key)
        return json.loads(response["Body"].read().decode("utf-8"))
    except s3.exceptions.NoSuchKey:
        return None
    except NoCredentialsError:
        print("❌ AWS credentials not found.")
        return None


def write_local_file(data, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    print(f"✅ Data saved locally at: {path}")


def write_s3_file(data, bucket, key):
    s3 = boto3.client("s3")
    try:
        s3.put_object(
            Bucket=bucket,
            Key=key,
            Body=json.dumps(data, indent=2),
            ContentType="application/json"
        )
        print(f"✅ Data saved to S3: s3://{bucket}/{key}")
    except NoCredentialsError:
        print("❌ AWS credentials not found. Please configure them using `aws configure`.")


# -----------------------------
# CORE LOGIC
# -----------------------------
def fetch_from_api(api_url):
    print(f"📡 Fetching data from API: {api_url}")
    response = requests.get(api_url)
    response.raise_for_status()
    return response.json()


def main():
    source = CONFIG["source_type"]
    target = CONFIG["target_type"]

    # Step 1: Fetch new data
    if source == "api":
        new_data = fetch_from_api(CONFIG["api_url"])
    elif source == "local":
        new_data = read_local_file(CONFIG["local_output_path"])
    else:
        raise ValueError("Unsupported source type!")

    new_hash = get_hash(new_data)

    # Step 2: Read existing data (if any)
    old_data = None
    if target == "local" and file_exists(CONFIG["local_output_path"]):
        old_data = read_local_file(CONFIG["local_output_path"])
    elif target == "s3":
        old_data = read_s3_file(CONFIG["s3_bucket"], CONFIG["s3_key"])

    old_hash = get_hash(old_data) if old_data else None

    # Step 3: Compare hashes
    if old_hash == new_hash:
        print("✅ No changes detected — skipping update.")
        return

    print("🔁 Data has changed — updating target...")

    # Step 4: Write updated data
    if target == "local":
        write_local_file(new_data, CONFIG["local_output_path"])
    elif target == "s3":
        write_s3_file(new_data, CONFIG["s3_bucket"], CONFIG["s3_key"])
    else:
        raise ValueError("Unsupported target type!")

    print("✅ Sync complete.")


if __name__ == "__main__":
    main()
