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

Keep your production `.env` file on EC2; **do not commit it**. Compose reads it
automatically when run from the project directory.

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
