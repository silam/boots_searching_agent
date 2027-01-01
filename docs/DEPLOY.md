# Deploy to EC2 with GitHub Actions

This setup deploys `main` to EC2 whenever code is pushed to `main`, and supports
manual deployment. Changes on another branch deploy after they are merged into
`main`.

## 1. Prepare EC2

Connect to EC2 using your existing SSH key. On the instance, verify:

```bash
docker --version
docker compose version
git --version
```

Confirm that the deployment user can run Docker without `sudo`:

```bash
docker compose ps
```

> Docker access effectively grants root-level privileges. Use a dedicated
> deployment user and protect its SSH key.

Make sure the repository is already cloned on EC2, for example:

```bash
cd /home/ubuntu/dev/boots_searching_agent
git branch --show-current
git status
```

The branch should be `main`, and tracked files should not have local
modifications. Update the path in the workflow below if your checkout is
elsewhere.

Keep only non-secret configuration in the production `.env` file on EC2;
**do not commit it**. Compose reads it automatically when run from the
project directory. Configure backend credentials using
[AWS Secrets Manager](#backend-secrets-with-aws-secrets-manager).

## Backend secrets with AWS Secrets Manager

The EC2 Compose backend can fetch one JSON secret at startup using the EC2
instance role; AWS access keys are not needed in `.env`, the image, or
GitHub Actions. This integration is opt-in. Grafana's administrator
credentials and the GitHub Actions SSH secrets are **not** managed by this
integration; configure those separately. Grafana's `admin` default must not
be used in production.

1. In AWS Secrets Manager, in the intended AWS Region, choose **Store a new
   secret** and **Other type of secret**. Add the keys you actually need,
   using these exact uppercase names:

   | Key | Purpose |
   |---|---|
   | `ANTHROPIC_API_KEY` | Anthropic API credential |
   | `HF_TOKEN` | Hugging Face model-download token |
   | `QDRANT_API_KEY` | API key for an authenticated Qdrant server |
   | `REDIS_URL` | Redis URL, if it contains credentials |
   | `DATABASE_URL` | Database URL, if it contains credentials |
   | `SECRET_KEY` | Application secret key, if used |

   Omit unused keys; at least one key is required. Each supplied value must
   be a non-empty string. Use the Secrets Manager console to enter values;
   do not put real values in source control, terminal history, or logs. Name
   the secret, for example, `boots-search/production/backend`. Record its
   **full ARN** and Region for the following steps.

   The bundled Compose Qdrant server does not require an API key and Compose
   hardcodes its URL to `http://qdrant:6333`; adding `QDRANT_API_KEY` alone
   does not connect to Qdrant Cloud. Likewise, storing `REDIS_URL` does not
   configure authentication on the bundled Redis container.

2. Create or update an **EC2 instance role**, and attach it to the EC2
   instance as an instance profile. Give the role permission to read only
   the intended secret, replacing the placeholder with its full ARN:

   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Action": "secretsmanager:GetSecretValue",
         "Resource": "arn:aws:secretsmanager:REGION:ACCOUNT_ID:secret:FULL_SECRET_NAME"
       }
     ]
   }
   ```

   The full ARN includes the Secrets Manager-generated suffix. If the secret
   uses a customer-managed KMS key, grant this role `kms:Decrypt` for that
   key too, and ensure the key policy permits it. Cross-account secrets
   also require an appropriate resource policy.

3. Ensure the instance can reach Secrets Manager in that Region, through
   outbound HTTPS or a Secrets Manager VPC endpoint. Enable IMDS and require
   IMDSv2. For Docker bridge networking, set the EC2 metadata response hop
   limit to **2** if needed so the backend container can obtain instance-role
   credentials. These are EC2 instance metadata settings, not application
   environment variables. Access to IMDS can make the instance role available
   to other containers on the host; run only trusted containers and restrict
   metadata access and the role's permissions as appropriate.

4. On EC2, set only the non-secret identifier and Region in the project-root
   `.env` file:

   ```dotenv
   ENVIRONMENT=production
   AWS_SECRETS_MANAGER_SECRET_ID=boots-search/production/backend
   AWS_REGION=us-east-1
   S3_IMAGE_BUCKET=YOUR_BUCKET_NAME
   ```

   Replace both values for your setup. Remove backend credential values such
   as `ANTHROPIC_API_KEY` and `HF_TOKEN` from the production `.env` and
   shell environment after transferring them to Secrets Manager. Keep local
   development environment variables if needed. Do not copy AWS access keys
   into the container.

5. Deploy the updated code and rebuild the backend on EC2. The
   `compose.aws.yaml` override sends backend logs to CloudWatch; it requires
   an existing `/aws/fastapi/ai-backend` log group in `us-east-1`, and an
   instance role allowing `logs:CreateLogStream` and `logs:PutLogEvents`.
   Local runs omit the override.

   ```bash
   export COMPOSE_FILE=compose.yaml:compose.aws.yaml
   docker compose up -d --build --wait --wait-timeout 900
   curl --fail --silent --show-error http://localhost:8000/ready
   ```

   `docker compose logs backend` reports startup errors. Never print the
   secret's value while troubleshooting. If access, network, JSON format, or
   Region configuration is wrong, the backend fails startup rather than
   falling back silently. With `ENVIRONMENT=production`, a missing secret ID
   or Region also fails startup. For a direct non-Compose production run,
   export all three settings in the process environment.

When enabled, keys present in Secrets Manager override the corresponding
environment values. Omitted keys retain their existing environment/default
values. `HF_TOKEN` is placed in the backend process environment for the
Hugging Face libraries. Secrets are cached in process memory until the backend
restarts. After rotating a value, restart or redeploy the backend to load it;
this application's startup also rebuilds the Qdrant collections. Protect
Docker, host and process access accordingly. The setup has not been validated
against your AWS account; Secrets Manager and KMS usage may incur charges.

## Catalog images in S3

The backend uses local `data/raw/images` files in local mode, and a private
S3 bucket in production. It reads image bytes into memory for indexing and
serves catalog images through the existing `/images/` URLs; it does not write
them to EC2 disk. Search uploads are processed in memory and are not uploaded
to S3. Keep the bucket private: the EC2 role reads objects, and the backend's
image URLs remain accessible to anyone who can reach the API.

1. Create a private bucket in the configured `AWS_REGION`. From the project
   root on the machine that already has the photos, use an AWS CLI identity
   authorized to upload them (replace the bucket name):

   ```powershell
   aws s3 sync .\data\raw\images s3://YOUR_BUCKET_NAME/images/
   ```

   The object keys must match the paths in `data/raw/catalog.json`, for
   example `images/BOOT-001/side_left.png`. The current catalog references
   some files that are not in the local image folder. Missing files are
   reported in backend warnings and skipped during indexing, as in local mode;
   if none of the referenced files exist in S3, startup fails. Upload missing
   or changed files before restarting the app: the object listing is cached
   and the index is rebuilt on startup.

2. Grant the EC2 instance role permission to list the image prefix and read
   its objects. For example, replace the bucket name in this role policy:

   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Action": "s3:ListBucket",
         "Resource": "arn:aws:s3:::YOUR_BUCKET_NAME",
         "Condition": {"StringEquals": {"s3:prefix": "images/"}}
       },
       {
         "Effect": "Allow",
         "Action": "s3:GetObject",
         "Resource": "arn:aws:s3:::YOUR_BUCKET_NAME/images/*"
       }
     ]
   }
   ```

   Ensure bucket and any applicable VPC endpoint policies also allow access.
   For SSE-KMS objects, grant `kms:Decrypt` and allow the role in the KMS key
   policy. The instance must have network access to S3. No public bucket
   access or AWS access keys in the container are needed. This is separate
   from the Secrets Manager and CloudWatch permissions described above.

3. Set `S3_IMAGE_BUCKET` and `AWS_REGION` in the EC2 project `.env` along with
   `ENVIRONMENT=production` and the Secrets Manager configuration. Use
   `COMPOSE_FILE=compose.yaml:compose.aws.yaml` on EC2, as in the deployment
   workflow; this excludes the automatically loaded local bind-mount override.
   Redeploy and check `/ready` and the backend logs.

Catalog images are no longer tracked in new commits, and the backend Docker
image and build context exclude them. Your existing local files remain in
place; a fresh local checkout needs a copy. For example, with an AWS CLI
identity that can list and read the bucket:

```powershell
aws s3 sync s3://YOUR_BUCKET_NAME/images/ .\data\raw\images
docker compose up --build
```

Old Git history, existing clones, Docker images and build caches may still
contain image data. Removing files from tracking does not erase those copies;
review and clean them separately according to your retention requirements.
Existing local changes to tracked images should be backed up before updating
other checkouts, as Git may remove tracked working-tree files during checkout.

## 2. Create a deployment SSH key

On your Windows computer, open PowerShell:

```powershell
ssh-keygen -t ed25519 -f "$HOME\.ssh\boots_deploy"
```

For unattended GitHub Actions, leave the passphrase empty when prompted. This
key is dedicated to deployment; protect its private half.

Add the public key to the EC2 user's authorized keys, using your **existing**
EC2 SSH key:

```powershell
Get-Content -Raw "$HOME\.ssh\boots_deploy.pub" |
  ssh -i "$HOME\.ssh\your-existing-ec2-key.pem" ubuntu@YOUR_EC2_HOST `
    "umask 077; mkdir -p ~/.ssh; cat >> ~/.ssh/authorized_keys"
```

Replace the key path, username and host. Test the new key:

```powershell
ssh -i "$HOME\.ssh\boots_deploy" ubuntu@YOUR_EC2_HOST
```

GitHub-hosted runners also need network access to EC2's SSH port. Avoid opening
port 22 publicly to everyone for production; consider AWS Systems Manager or a
suitably secured self-hosted runner if you cannot restrict SSH access.

## 3. Verify the EC2 host key

On Windows:

```powershell
ssh-keyscan -t ed25519 YOUR_EC2_HOST |
  Out-File -Encoding ascii "$HOME\.ssh\boots_known_hosts"

ssh-keygen -lf "$HOME\.ssh\boots_known_hosts"
```

Compare the fingerprint with the instance's host-key fingerprint obtained
through an **independently trusted** EC2 session:

```bash
sudo ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

Only use the `boots_known_hosts` contents after the fingerprints match. This
prevents the workflow from blindly trusting an SSH server.

## 4. Add GitHub secrets

In GitHub, open your repository:

**Settings > Secrets and variables > Actions > New repository secret**

Create:

| Secret | Value |
|---|---|
| `EC2_HOST` | EC2 public DNS name or Elastic IP |
| `EC2_USER` | SSH username, for example `ubuntu` |
| `EC2_SSH_KEY` | Full contents of `boots_deploy` - the **private** key |
| `EC2_KNOWN_HOSTS` | Verified contents of `boots_known_hosts` |

Keep the private key out of source control and chat.

## 5. Create the workflow

In the repository, create:

```text
.github/workflows/deploy-ec2.yml
```

Add:

```yaml
name: Deploy to EC2

on:
  push:
    branches:
      - main
  workflow_dispatch:

permissions:
  contents: read

concurrency:
  group: ec2-production-deploy
  cancel-in-progress: false

jobs:
  deploy:
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    timeout-minutes: 45

    steps:
      - name: Configure SSH
        env:
          SSH_PRIVATE_KEY: ${{ secrets.EC2_SSH_KEY }}
          SSH_KNOWN_HOSTS: ${{ secrets.EC2_KNOWN_HOSTS }}
        run: |
          install -d -m 700 "$HOME/.ssh"
          printf '%s\n' "$SSH_PRIVATE_KEY" > "$HOME/.ssh/deploy_key"
          printf '%s\n' "$SSH_KNOWN_HOSTS" > "$HOME/.ssh/known_hosts"
          chmod 600 "$HOME/.ssh/deploy_key" "$HOME/.ssh/known_hosts"

      - name: Deploy commit to EC2
        env:
          EC2_HOST: ${{ secrets.EC2_HOST }}
          EC2_USER: ${{ secrets.EC2_USER }}
          DEPLOY_SHA: ${{ github.sha }}
        run: |
          ssh -i "$HOME/.ssh/deploy_key" \
            -o BatchMode=yes \
            -o StrictHostKeyChecking=yes \
            -o ConnectTimeout=20 \
            "$EC2_USER@$EC2_HOST" \
            bash -s -- "$DEPLOY_SHA" <<'REMOTE'
          set -euo pipefail

          # Change this path to your existing checkout on EC2.
          cd /home/ubuntu/dev/boots_searching_agent

          deploy_sha="$1"

          if [[ ! "$deploy_sha" =~ ^[0-9a-f]{40}$ ]]; then
            echo "Invalid deployment commit."
            exit 1
          fi

          if [[ "$(git branch --show-current)" != "main" ]]; then
            echo "EC2 checkout must be on main."
            exit 1
          fi

          if [[ -n "$(git status --porcelain --untracked-files=no)" ]]; then
            echo "EC2 has modified tracked files; refusing to overwrite them."
            exit 1
          fi

          git fetch --no-tags origin refs/heads/main:refs/remotes/origin/main

          # Deploy only commits in main and never move the server backwards.
          git merge-base --is-ancestor "$deploy_sha" refs/remotes/origin/main
          git merge-base --is-ancestor HEAD "$deploy_sha"
          git merge --ff-only "$deploy_sha"

          # Add the EC2-only CloudWatch logging override.
          export COMPOSE_FILE=compose.yaml:compose.aws.yaml

          docker compose up -d --build --wait --wait-timeout 900
          docker compose ps

          # Check the backend and both frontends.
          curl --fail --silent --show-error http://localhost:8000/ready > /dev/null
          curl --fail --silent --show-error http://localhost:8502/ > /dev/null
          curl --fail --silent --show-error http://localhost:8501/_stcore/health > /dev/null

          echo "Deployed commit $deploy_sha"
          REMOTE
```

If the GitHub repository is private, EC2 must also have **read-only GitHub
access** configured for `git fetch`, such as a separate read-only deploy key.

## 6. Commit and start the pipeline

Commit the workflow to your branch and merge it into `main`. Once the workflow
is on `main`:

1. Push a commit to `main`, **or**
2. Open **GitHub > Actions > Deploy to EC2 > Run workflow**, select `main`, and
   click **Run workflow**.
3. Open the run to follow the deployment logs.

The workflow deploys the commit that triggered it. It refuses to overwrite
tracked EC2 changes or move the server backwards.

## 7. Check the deployment

From your browser, open your EC2 address on the configured ports:

- Streamlit: `http://YOUR_EC2_HOST:8501`
- React: `http://YOUR_EC2_HOST:8502`

If deployment fails, inspect the GitHub Actions log. On EC2, these commands show
container status and logs:

```bash
cd /home/ubuntu/dev/boots_searching_agent
docker compose ps
docker compose logs --tail=100 backend
```

**Important:** this rebuilds containers on the running instance, so expect a
short interruption. Compose stores Qdrant data in a named volume, but the
backend deletes and rebuilds its text and image collections on startup. Add a
separate test job before `deploy` if you want deployment gated on automated
tests.
