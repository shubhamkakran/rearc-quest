import os
import yaml
import boto3
import requests
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from botocore.exceptions import ClientError

# -------------------------------------------------------------------
# CONFIG LOADER
# -------------------------------------------------------------------
def load_config(path="config.yaml"):
    with open(path, "r") as f:
        return yaml.safe_load(f)

# -------------------------------------------------------------------
# S3 UTILITIES
# -------------------------------------------------------------------
def list_s3_objects(bucket, prefix, s3_client):
    keys = set()
    paginator = s3_client.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        for item in page.get("Contents", []):
            keys.add(item["Key"])
    return keys

def upload_s3_object(local_path, bucket, key, s3_client):
    s3_client.upload_file(local_path, bucket, key)
    print(f"✅ Uploaded to S3: {key}")

def delete_s3_object(bucket, key, s3_client):
    s3_client.delete_object(Bucket=bucket, Key=key)
    print(f"🗑️ Deleted from S3: {key}")

# -------------------------------------------------------------------
# HTTP UTILITIES (FIXED)
# -------------------------------------------------------------------
def get_http_file_list(base_url, headers):
    resp = requests.get(base_url, headers=headers)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    links = [
        a["href"] for a in soup.find_all("a", href=True)
        if not a["href"].endswith("/") and not a["href"].startswith("?")
    ]
    return links

def download_http_file(url, local_path, headers):
    r = requests.get(url, headers=headers, stream=True)
    r.raise_for_status()
    os.makedirs(os.path.dirname(local_path), exist_ok=True)
    with open(local_path, "wb") as f:
        for chunk in r.iter_content(chunk_size=8192):
            f.write(chunk)
    print(f"⬇️ Downloaded: {os.path.basename(local_path)}")

# -------------------------------------------------------------------
# FILE UTILITIES
# -------------------------------------------------------------------
def list_local_files(directory):
    os.makedirs(directory, exist_ok=True)
    return {f for f in os.listdir(directory) if os.path.isfile(os.path.join(directory, f))}

def delete_local_file(path):
    os.remove(path)
    print(f"🗑️ Deleted local file: {os.path.basename(path)}")

# -------------------------------------------------------------------
# SOURCE FETCHER
# -------------------------------------------------------------------
def fetch_source_files(config, s3_client):
    src = config["source"]
    headers = config.get("headers", {})
    temp_dir = "./tmp_source"
    os.makedirs(temp_dir, exist_ok=True)
    local_paths = []

    if src["type"] == "http":
        files = get_http_file_list(src["base_url"], headers)
        for f in files:
            url = urljoin(src["base_url"], f)
            local_path = os.path.join(temp_dir, f)
            download_http_file(url, local_path, headers)
            local_paths.append(local_path)

    elif src["type"] == "local":
        directory = src["local_path"]
        files = list_local_files(directory)
        local_paths = [os.path.join(directory, f) for f in files]

    elif src["type"] == "s3":
        paginator = s3_client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=src["s3_bucket"], Prefix=src["s3_prefix"]):
            for item in page.get("Contents", []):
                key = item["Key"]
                file_name = os.path.basename(key)
                local_path = os.path.join(temp_dir, file_name)
                s3_client.download_file(src["s3_bucket"], key, local_path)
                local_paths.append(local_path)
    else:
        raise ValueError("Invalid source type")

    return local_paths, [os.path.basename(p) for p in local_paths]

# -------------------------------------------------------------------
# TARGET SYNC
# -------------------------------------------------------------------
def sync_to_target(local_paths, file_names, config, s3_client):
    tgt = config["target"]

    if tgt["type"] == "local":
        os.makedirs(tgt["local_path"], exist_ok=True)
        existing_files = list_local_files(tgt["local_path"])

        for path, name in zip(local_paths, file_names):
            dest_path = os.path.join(tgt["local_path"], name)
            if name not in existing_files:
                os.replace(path, dest_path)
                print(f"✅ Copied to local target: {name}")
            else:
                print(f"⚙️ Skipped (already exists locally): {name}")

        # Delete files no longer in source
        for name in existing_files - set(file_names):
            delete_local_file(os.path.join(tgt["local_path"], name))

    elif tgt["type"] == "s3":
        current_s3_keys = list_s3_objects(tgt["s3_bucket"], tgt["s3_prefix"], s3_client)
        for path, name in zip(local_paths, file_names):
            key = f"{tgt['s3_prefix']}{name}"
            if key not in current_s3_keys:
                upload_s3_object(path, tgt["s3_bucket"], key, s3_client)
            else:
                print(f"⚙️ Skipped (already exists in S3): {name}")
        expected_keys = {f"{tgt['s3_prefix']}{n}" for n in file_names}
        for obsolete in current_s3_keys - expected_keys:
            delete_s3_object(tgt["s3_bucket"], obsolete, s3_client)
    else:
        raise ValueError("Invalid target type")

# -------------------------------------------------------------------
# MAIN
# -------------------------------------------------------------------
def main():
    config = load_config()
    s3_client = boto3.client("s3", region_name=config["aws"]["region"])
    local_paths, file_names = fetch_source_files(config, s3_client)
    sync_to_target(local_paths, file_names, config, s3_client)
    print("✅ Sync completed successfully!")

# -------------------------------------------------------------------
if __name__ == "__main__":
    main()
