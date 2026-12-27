"""Optional off-host witness. The default path is a local preview."""

from pathlib import Path
from chain import Chain
import argparse, json


def checkpoint(home, bucket=None, client=None):
    state = Chain(home).status()
    if not state["height"]:
        raise ValueError("No signed event yet")
    doc = {k: state[k] for k in ("height", "head")}
    if bucket:
        if client is None:
            import boto3

            client = boto3.client("s3")
        client.put_object(
            Bucket=bucket,
            Key=f"checkpoints/{doc['height']}-{doc['head']}.json",
            Body=json.dumps(doc).encode(),
            IfNoneMatch="*",
            ServerSideEncryption="AES256",
        )
    return doc


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--home", type=Path, default=Path(".sieve"))
    p.add_argument("--bucket")
    args = p.parse_args()
    print(json.dumps(checkpoint(args.home, args.bucket)))
