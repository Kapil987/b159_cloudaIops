"""Puts the agent on Amazon Bedrock AgentCore. No Docker needed.

    uv run deploy.py

Run it again after you change the code. It updates the same agent.
"""
import json
import os
import shutil
import subprocess
import time
import zipfile
from pathlib import Path

import boto3
from botocore.exceptions import ClientError
from dotenv import load_dotenv

HERE = Path(__file__).parent
load_dotenv(HERE / ".env")

REGION = os.getenv("AWS_REGION") or "us-east-1"
MODEL_ID = os.getenv("MODEL_ID") or "us.amazon.nova-2-lite-v1:0"
ACCOUNT = boto3.client("sts", region_name=REGION).get_caller_identity()["Account"]

AGENT_NAME = "hr_agent"
ROLE_NAME = "hr-agent-role"
KEYS_NAME = "hr-agent-keys"
BUCKET = f"hr-agent-code-{ACCOUNT}-{REGION}"
ZIP_FILE = HERE / "agent.zip"

# These .env values go to SSM Parameter Store, never into the zip.
KEYS = [
    "BREVO_API_KEY", "BREVO_SENDER_EMAIL", "BREVO_SENDER_NAME", "DEMO_EMAIL", "SEND_TO_CANDIDATES",
    "LANGSMITH_API_KEY", "LANGSMITH_PROJECT", "LANGSMITH_ENDPOINT",
    "ZOOM_ACCOUNT_ID", "ZOOM_CLIENT_ID", "ZOOM_CLIENT_SECRET",
]


def step1_build_zip():
    """Our code + all libraries in one zip."""
    build = HERE / "build"
    shutil.rmtree(build, ignore_errors=True)
    # AgentCore runs on Linux ARM machines, so download the libraries for that, not for Windows.
    subprocess.run(
        ["uv", "pip", "install", "--quiet", "--target", str(build),
         "--python-platform", "aarch64-manylinux2014", "--python-version", "3.13",
         "--only-binary", ":all:", "-r", str(HERE / "agent" / "requirements.txt")],
        check=True,
    )
    for file in (HERE / "agent").glob("*.py"):
        shutil.copy(file, build)

    with zipfile.ZipFile(ZIP_FILE, "w", zipfile.ZIP_DEFLATED) as z:
        for file in sorted(build.rglob("*")):
            if file.is_file() and "__pycache__" not in file.parts:
                info = zipfile.ZipInfo(file.relative_to(build).as_posix(), (2026, 1, 1, 0, 0, 0))
                info.external_attr = 0o100755 << 16  # Linux file permissions (Windows has none)
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, file.read_bytes())
    print(f"   {ZIP_FILE.stat().st_size / 1e6:.0f} MB (limit is 250 MB)")


def step2_upload_zip():
    s3 = boto3.client("s3", region_name=REGION)
    try:
        s3.head_bucket(Bucket=BUCKET, ExpectedBucketOwner=ACCOUNT)
    except ClientError as error:
        if error.response["Error"]["Code"] != "404":
            raise
        # us-east-1 is special: it does not accept a location
        extra = {} if REGION == "us-east-1" else {"CreateBucketConfiguration": {"LocationConstraint": REGION}}
        s3.create_bucket(Bucket=BUCKET, **extra)
    s3.upload_file(str(ZIP_FILE), BUCKET, "agent.zip", ExtraArgs={"ExpectedBucketOwner": ACCOUNT})


def step3_save_keys():
    """SecureString means AWS encrypts the value. Standard parameters are free."""
    value = json.dumps({key: os.environ[key] for key in KEYS if os.getenv(key)})  # skip empty ones
    ssm = boto3.client("ssm", region_name=REGION)
    ssm.put_parameter(Name=KEYS_NAME, Value=value, Type="SecureString", Overwrite=True)


def step4_create_role() -> str:
    """What the agent is allowed to do in AWS: use a model, read its keys, write logs."""
    iam = boto3.client("iam")
    trust = {
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Principal": {"Service": "bedrock-agentcore.amazonaws.com"},
            "Action": "sts:AssumeRole",
            "Condition": {
                "StringEquals": {"aws:SourceAccount": ACCOUNT},
                "ArnLike": {"aws:SourceArn": f"arn:aws:bedrock-agentcore:{REGION}:{ACCOUNT}:*"},
            },
        }],
    }
    logs = f"arn:aws:logs:{REGION}:{ACCOUNT}:log-group"
    allow = {
        "Version": "2012-10-17",
        "Statement": [
            {"Effect": "Allow",
             "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
             "Resource": ["arn:aws:bedrock:*::foundation-model/*",
                          f"arn:aws:bedrock:{REGION}:{ACCOUNT}:inference-profile/*"]},
            {"Effect": "Allow", "Action": "ssm:GetParameter",
             "Resource": f"arn:aws:ssm:{REGION}:{ACCOUNT}:parameter/{KEYS_NAME}"},
            {"Effect": "Allow", "Action": "s3:GetObject", "Resource": f"arn:aws:s3:::{BUCKET}/*"},
            {"Effect": "Allow",
             "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents",
                        "logs:DescribeLogStreams"],
             "Resource": f"{logs}:/aws/bedrock-agentcore/runtimes/*"},
            {"Effect": "Allow", "Action": "logs:DescribeLogGroups", "Resource": f"{logs}:*"},
        ],
    }
    try:
        iam.create_role(RoleName=ROLE_NAME, AssumeRolePolicyDocument=json.dumps(trust))
        is_new = True
    except iam.exceptions.EntityAlreadyExistsException:
        is_new = False
    iam.put_role_policy(RoleName=ROLE_NAME, PolicyName="hr-agent", PolicyDocument=json.dumps(allow))
    if is_new:
        time.sleep(15)  # a new role needs a few seconds before AWS services can use it
    return f"arn:aws:iam::{ACCOUNT}:role/{ROLE_NAME}"


def step5_create_agent(role_arn: str) -> str:
    client = boto3.client("bedrock-agentcore-control", region_name=REGION)
    settings = {
        "agentRuntimeArtifact": {"codeConfiguration": {
            "code": {"s3": {"bucket": BUCKET, "prefix": "agent.zip"}},
            "runtime": "PYTHON_3_13",
            "entryPoint": ["main.py"],
        }},
        "roleArn": role_arn,
        "networkConfiguration": {"networkMode": "PUBLIC"},
        "environmentVariables": {"MODEL_ID": MODEL_ID, "KEYS_NAME": KEYS_NAME, "AWS_REGION": REGION},
        "lifecycleConfiguration": {"idleRuntimeSessionTimeout": 300, "maxLifetime": 1800},  # seconds
    }
    pages = client.get_paginator("list_agent_runtimes").paginate()
    existing = [a for page in pages for a in page["agentRuntimes"] if a["agentRuntimeName"] == AGENT_NAME]
    if existing:
        agent = client.update_agent_runtime(agentRuntimeId=existing[0]["agentRuntimeId"], **settings)
    else:
        agent = client.create_agent_runtime(agentRuntimeName=AGENT_NAME, **settings)

    for _ in range(60):
        status = client.get_agent_runtime(agentRuntimeId=agent["agentRuntimeId"])
        print("  ", status["status"])
        if status["status"] == "READY":
            return agent["agentRuntimeArn"]
        if "FAILED" in status["status"]:
            raise RuntimeError(status.get("failureReason", "Deployment failed"))
        time.sleep(5)
    raise TimeoutError("The agent was not ready after 5 minutes. Look at it in the AgentCore console.")


if __name__ == "__main__":
    print("1. Building the zip")
    step1_build_zip()
    print("2. Uploading to S3")
    step2_upload_zip()
    print("3. Saving keys in SSM Parameter Store")
    step3_save_keys()
    print("4. Creating the IAM role")
    role_arn = step4_create_role()
    print("5. Creating the agent on AgentCore")
    arn = step5_create_agent(role_arn)
    (HERE / "agent_arn.txt").write_text(arn)
    print("\nDone:", arn)
    print("Now run:  uv run streamlit run app.py   and choose AgentCore in the sidebar.")
