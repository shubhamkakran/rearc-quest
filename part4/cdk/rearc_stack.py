from aws_cdk import (
    Stack,
    aws_s3 as s3,
    aws_sqs as sqs,
    aws_lambda as _lambda,
    aws_iam as iam,
    aws_events as events,
    aws_events_targets as targets,
    aws_s3_notifications as s3n,
)
from constructs import Construct
import os

class RearcStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs):
        super().__init__(scope, construct_id, **kwargs)

        bucket = s3.Bucket(self, "RearcDataBucket",
                           bucket_name="rearc-demo-bucket-yourid")

        queue = sqs.Queue(self, "RearcQueue",
                          queue_name="rearc-demo-queue")

        # Allow S3 to send messages to SQS via Bucket Notification - CDK handles wiring
        bucket.add_event_notification(s3.EventType.OBJECT_CREATED, s3n.SqsDestination(queue), s3.NotificationKeyFilter(prefix="api/"))

        # Sync Lambda (Part1+Part2)
        sync_fn = _lambda.Function(self, "SyncLambda",
            runtime=_lambda.Runtime.PYTHON_3_9,
            handler="handler.lambda_handler",
            code=_lambda.Code.from_asset(os.path.join("lambda_code","sync_lambda")),
            timeout=cdk.Duration.seconds(300),
            environment={
                "TARGET_BUCKET": bucket.bucket_name,
                "BLS_PREFIX": "bls/raw/",
                "POP_PREFIX": "api/"
            },
            memory_size=512
        )

        # permissions for sync lambda
        bucket.grant_read_write(sync_fn)

        # schedule daily
        rule = events.Rule(self, "DailyRule", schedule=events.Schedule.rate(cdk.Duration.days(1)))
        rule.add_target(targets.LambdaFunction(sync_fn))

        # Processor Lambda
        proc_fn = _lambda.Function(self, "ProcessorLambda",
            runtime=_lambda.Runtime.PYTHON_3_9,
            handler="handler.handler",
            code=_lambda.Code.from_asset(os.path.join("lambda_code","processor_lambda")),
            timeout=cdk.Duration.seconds(300),
            memory_size=1024,
            environment={
                "TARGET_BUCKET": bucket.bucket_name,
                "BLS_PREFIX": "bls/raw/",
                "POP_PREFIX": "api/"
            }
        )
        bucket.grant_read(proc_fn)
        queue.grant_consume_messages(proc_fn)

        # Event source mapping SQS -> Lambda
        proc_fn.add_event_source_mapping("SQSMapping", event_source_arn=queue.queue_arn, batch_size=1)
