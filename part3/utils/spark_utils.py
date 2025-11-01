import os
import boto3

def write_output(df, file_name, config, spark):
    """Write DataFrame to target (local or S3)."""
    tgt = config["target"]
    output_path = None

    try:
        if tgt["type"] == "local":
            os.makedirs(tgt["path"], exist_ok=True)
            output_path = os.path.join(tgt["path"], file_name)
            df.coalesce(1).write.mode("overwrite").option("header", "true").csv(output_path)
            print(f"✅ Written locally: {output_path}")

        elif tgt["type"] == "s3":
            output_path = f"s3a://{tgt['s3_bucket']}/{tgt['s3_prefix']}{file_name}"
            df.coalesce(1).write.mode("overwrite").option("header", "true").csv(output_path)
            print(f"✅ Written to S3: {output_path}")

        else:
            raise ValueError("Invalid target type in config.")

    except Exception as e:
        print(f"❌ Error writing output {file_name}: {e}")

    return output_path
