# AWS Secrets Manager setup for the EC2 backend

The Docker Compose backend can retrieve credentials from AWS Secrets Manager
using an EC2 instance role. This is opt-in and applies to the backend only;
Grafana and GitHub Actions credentials must be configured separately.

## 1. Create a secret

In the AWS Console, open **Secrets Manager**, choose your AWS Region, and
select **Store a new secret → Other type of secret**.

Add the keys you need, using these exact names:

| Key | Value |
|---|---|
| `ANTHROPIC_API_KEY` | Anthropic API key |
| `HF_TOKEN` | Hugging Face token |
| `QDRANT_API_KEY` | API key for an authenticated Qdrant server |
| `REDIS_URL` | Redis URL, if it contains credentials |
| `DATABASE_URL` | Database URL, if it contains credentials |
| `SECRET_KEY` | Application secret key, if used |

Omit unused keys, but include at least one. Each value must be a non-empty
string. Enter real values in the console, not in source control, terminal
history, or logs.

Name the secret, for example `boots-search/production/backend`. Save it and
record its **full ARN** and Region.

The bundled Compose Qdrant server does not require an API key. Adding
`QDRANT_API_KEY` alone does not connect it to Qdrant Cloud. Storing
`REDIS_URL` does not configure authentication on the bundled Redis container.

## 2. Give EC2 permission

In **IAM**, create or update an **EC2 instance role** and attach a policy like
this, replacing the placeholder with your secret's full ARN, including its
generated suffix:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "secretsmanager:GetSecretValue",
      "Resource": "YOUR_SECRET_FULL_ARN"
    }
  ]
}
```

Attach the role to the instance in **EC2 → Instances → Actions → Security →
Modify IAM role**.

If you use a customer-managed KMS key, grant the role `kms:Decrypt` for that
key and ensure its key policy permits access. Cross-account secrets also need
an appropriate secret resource policy.

## 3. Configure EC2 networking

The instance must reach Secrets Manager in the secret's Region, either through
outbound HTTPS or a Secrets Manager VPC endpoint.

Enable the EC2 Instance Metadata Service (IMDS) and require IMDSv2. With
Docker bridge networking, set the EC2 metadata response hop limit to **2** if
needed for the backend container to obtain instance-role credentials.
Other containers may also be able to access the instance role: run only
trusted containers and restrict metadata access and role permissions.

## 4. Configure the app

On EC2, add these **non-secret** settings to the project-root `.env` file:

```dotenv
ENVIRONMENT=production
AWS_SECRETS_MANAGER_SECRET_ID=boots-search/production/backend
AWS_REGION=us-east-1
```

Replace them with your secret name or ARN and its Region. Remove backend
credential values such as `ANTHROPIC_API_KEY` and `HF_TOKEN` from the
production `.env` and shell environment after transferring them. Do not put
AWS access keys in the container.

Compose passes these settings to the backend. In production the backend
does not read `.env` itself, and fails startup if the secret ID or Region is
missing. For a direct non-Compose production run, export all three variables
in the process environment. In local mode, backend settings and `HF_TOKEN`
come from the project-root `.env`, with process environment values taking
precedence.

The backend uses keys present in Secrets Manager in preference to environment
values. Omitted keys retain existing environment or default values.
`HF_TOKEN` is placed in the backend process environment for Hugging Face.

## 5. Deploy and verify

Deploy the updated code, then run on EC2 from the project root:

```bash
docker compose up -d --build --wait --wait-timeout 900
curl --fail --silent --show-error http://localhost:8000/ready
```

If the backend fails to start, check `docker compose logs backend` and verify
the secret ID, Region, IAM permissions, network access, and JSON key names.
Do not print secret values while troubleshooting. If secret retrieval is
enabled but fails, backend startup fails instead of silently falling back.

## Rotation and security

Secrets are cached in backend process memory. After rotating a value, restart
or redeploy the backend to load it. Backend startup also rebuilds the Qdrant
collections. Protect Docker, host, and process access accordingly.

Grafana's administrator password is not handled by this integration; do not
use its default password in production. Secrets Manager and KMS usage may
incur charges. This setup has not been validated against your AWS account.
