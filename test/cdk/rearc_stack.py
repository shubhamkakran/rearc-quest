from aws_cdk import (
    Stack,
    Duration,
    aws_s3 as s3,
    aws_sqs as sqs,
    aws_lambda as _lambda,
    aws_iam as iam,
    aws_events as events,
    aws_events_targets as targets,
    aws_s3_notifications as s3n
)
from constructs import Construct
import os

class RearcStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs):
        super().__init__(scope, construct_id, **kwargs)

        project_ctx = self.node.try_get_context("project_name") or "rearc-quest-pipeline"
        bucket_name = self.node.try_get_context("bucket_name") or f"{project_ctx}-bucket"
        queue_name = self.node.try_get_context("queue_name") or f"{project_ctx}-queue"

        # S3 Bucket
        data_bucket = s3.Bucket(self, "DataBucket",
                               bucket_name=bucket_name,
                               versioned=True,
                               removal_policy=cdk.RemovalPolicy.DESTROY,
                               auto_delete_objects=True)

        # SQS Queue
        queue = sqs.Queue(self, "DataQueue",
                          queue_name=queue_name,
                          visibility_timeout=Duration.seconds(300))

        # Lambda 1: sync (Part1 + Part2)
        sync_lambda = _lambda.Function(self, "SyncLambda",
                                      runtime=_lambda.Runtime.PYTHON_3_9,
                                      handler="handler.lambda_handler",
                                      code=_lambda.Code.from_asset(os.path.join("lambda_code", "sync_lambda")),
                                      timeout=Duration.minutes(5),
                                      memory_size=512,
                                      environment={
                                          "TARGET_BUCKET": data_bucket.bucket_name,
                                          "BLS_PREFIX": "bls/raw/",
                                          "POP_PREFIX": "api/",
                                      })

        # Grant necessary permissions to sync lambda
        data_bucket.grant_read_write(sync_lambda)
        queue.grant_send_messages(sync_lambda)

        # Schedule sync lambda daily
        rule = events.Rule(self, "DailySyncRule",
                           schedule=events.Schedule.rate(Duration.days(1)))
        rule.add_target(targets.LambdaFunction(sync_lambda))

        # Lambda 2: processor (Part3 analytics)
        proc_lambda = _lambda.Function(self, "ProcessorLambda",
                                      runtime=_lambda.Runtime.PYTHON_3_9,
                                      handler="handler.handler",
                                      code=_lambda.Code.from_asset(os.path.join("lambda_code", "processor_lambda")),
                                      timeout=Duration.minutes(5),
                                      memory_size=1024,
                                      environment={
                                          "TARGET_BUCKET": data_bucket.bucket_name,
                                          "BLS_PREFIX": "bls/raw/",
                                          "POP_PREFIX": "api/",
                                      })

        # Grant read access
        data_bucket.grant_read(proc_lambda)
        queue.grant_consume_messages(proc_lambda)

        # S3 → SQS notification: when new JSON written under POP_PREFIX, send to queue
        data_bucket.add_event_notification(
            s3.EventType.OBJECT_CREATED,
            s3n.SqsDestination(queue),
            s3.NotificationKeyFilter(prefix="api/", suffix=".json")
        )
