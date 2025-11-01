# Part 4 – AWS CDK Infrastructure for Rearc Quest

## Setup

```bash
cd cdk
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cdk bootstrap
cdk deploy --require-approval never
```