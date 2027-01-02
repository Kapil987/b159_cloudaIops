"""Deletes everything deploy.py created in AWS, so you stop paying.

    uv run cleanup.py
"""
import boto3
from botocore.exceptions import ClientError

from deploy import AGENT_NAME, BUCKET, HERE, KEYS_NAME, REGION, ROLE_NAME

NOT_FOUND = {"NoSuchBucket", "NoSuchEntity", "ResourceNotFoundException", "ParameterNotFound", "404"}


def delete(what: str, action) -> None:
    try:
        action()
        print("Deleted", what)
    except ClientError as error:
        if error.response["Error"]["Code"] not in NOT_FOUND:
            raise
        print("Already gone:", what)


control = boto3.client("bedrock-agentcore-control", region_name=REGION)
s3 = boto3.client("s3", region_name=REGION)
ssm = boto3.client("ssm", region_name=REGION)
iam = boto3.client("iam")

if __name__ == "__main__":
    print(f"This deletes from AWS: agent {AGENT_NAME}, bucket {BUCKET}, keys {KEYS_NAME}, role {ROLE_NAME}")
    if input("Type yes to continue: ") != "yes":
        raise SystemExit("Nothing deleted.")

    for page in control.get_paginator("list_agent_runtimes").paginate():
        for agent in page["agentRuntimes"]:
            if agent["agentRuntimeName"] == AGENT_NAME:
                delete("agent", lambda: control.delete_agent_runtime(agentRuntimeId=agent["agentRuntimeId"]))

    delete("zip in S3", lambda: s3.delete_object(Bucket=BUCKET, Key="agent.zip"))
    delete("bucket", lambda: s3.delete_bucket(Bucket=BUCKET))
    delete("keys", lambda: ssm.delete_parameter(Name=KEYS_NAME))
    delete("role policy", lambda: iam.delete_role_policy(RoleName=ROLE_NAME, PolicyName="hr-agent"))
    delete("role", lambda: iam.delete_role(RoleName=ROLE_NAME))
    (HERE / "agent_arn.txt").unlink(missing_ok=True)
    print("CloudWatch logs stay. Delete the /aws/bedrock-agentcore/runtimes/hr_agent-... log group by hand.")
