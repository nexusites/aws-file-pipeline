\# Event-Driven File Upload Pipeline



\[!\[CI/CD](https://github.com/nexusites/aws-file-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/nexusites/aws-file-pipeline/actions/workflows/ci.yml)

!\[AWS Free Tier](https://img.shields.io/badge/AWS-Free%20Tier-orange?logo=amazon-aws)

!\[Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)



An event-driven serverless pipeline on AWS. Upload a file to S3 and a Lambda function automatically extracts its metadata and stores it in DynamoDB. Stays within the AWS Free Tier.



\## Architecture



​```mermaid

graph LR

&#x20;   User -->|Upload file| S3\[(S3 Bucket)]

&#x20;   S3 -->|ObjectCreated event| Lambda\[Lambda Python 3.12]

&#x20;   Lambda -->|Store record| DDB\[(DynamoDB)]

&#x20;   Lambda -->|Logs| CW\[CloudWatch]

​```



| Component     | Service            | Free Tier limit                  |

|---------------|--------------------|----------------------------------|

| Storage       | S3                 | 5 GB, 20K GET, 2K PUT / month    |

| Compute       | Lambda             | 1M invocations / month           |

| Database      | DynamoDB On-Demand | 25 WCU, 25 RCU, 25 GB storage    |

| Observability | CloudWatch         | 5 GB logs                        |



\## How It Works



1\. A file is uploaded to the S3 bucket.

2\. S3 emits an ObjectCreated event that triggers the Lambda function.

3\. The function reads object metadata, classifies the file, and builds a record.

4\. The record is stored in DynamoDB, giving a queryable history of every upload.



\## Deploy



​```bash

git clone https://github.com/nexusites/aws-file-pipeline.git

cd aws-file-pipeline

sam build --template infrastructure/template.yaml

sam deploy --guided

​```



\## Try It



​```bash

aws s3 cp ./photo.jpg s3://YOUR\_BUCKET\_NAME/

aws dynamodb scan --table-name file-pipeline-metadata-prod

​```



\## Key Design Decisions



\- Event-driven architecture means the pipeline scales to zero when idle and costs nothing.

\- S3 lifecycle rule auto-deletes uploads after 30 days to stay within free tier.

\- DynamoDB On-Demand billing - no capacity planning, pay only for what you use.

\- Least-privilege IAM - the Lambda can only read the upload bucket and write to its table.



\## AWS Services Used



S3, Lambda, DynamoDB, CloudWatch, IAM, SAM



\## Author



Riccardo Lotronto - https://github.com/nexusites

