#!/usr/bin/env python3
import os
import aws_cdk as cdk
from rearc_stack import RearcStack

# read context
project_name = cdk.App().node.try_get_context("project_name") or "rearc-quest-pipeline"
env = cdk.Environment(account=os.getenv("CDK_DEFAULT_ACCOUNT"), region=os.getenv("CDK_DEFAULT_REGION"))

app = cdk.App()
RearcStack(app, f"{project_name}-stack", env=env)
app.synth()
