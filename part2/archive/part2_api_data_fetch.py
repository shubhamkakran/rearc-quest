import os
import json
import requests
import boto3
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
# FETCH DATA FROM SOURCE
# -----------------------------
def fetch_from_api(api_url):
    print(f"Fetching data from API: {api_url}")
    response = requests.get(api_url)
    response.raise_for_status()
    return response.json()


def read_from_local(path):
    print(f"Reading data from local: {path}")
    with open(path, "r") as f:
        return json.load(f)


# -----------------------------
# WRITE DATA TO TARGET
# -----------------------------
def save_to_local(data, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    print(f"✅ Data saved locally at: {path}")


def save_to_s3(data, bucket, key):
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
# MAIN SCRIPT LOGIC
# -----------------------------
def main():
    source = CONFIG["source_type"]
    target = CONFIG["target_type"]

    # Step 1: Fetch data
    if source == "api":
        data = fetch_from_api(CONFIG["api_url"])
    elif source == "local":
        data = read_from_local(CONFIG["local_output_path"])
    else:
        raise ValueError("Unsupported source type!")

    # Step 2: Save data
    if target == "local":
        save_to_local(data, CONFIG["local_output_path"])
    elif target == "s3":
        save_to_s3(data, CONFIG["s3_bucket"], CONFIG["s3_key"])
    else:
        raise ValueError("Unsupported target type!")


if __name__ == "__main__":
    main()
