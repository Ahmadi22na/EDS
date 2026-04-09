## Setup

Before you start working on the project, you need to set up your environment file.

1. Copy the example environment file:
```bash
cp .env.example .env
```

2. Edit `.env` with your configuration (default values are included for local development)

3. Start Docker containers:
```bash
docker-compose up --build
```

**Important:** Never commit your `.env` file to version control as it contains sensitive credentials. The `.env` file is already in `.gitignore`.

## Step 1: Write Code and Save (Commit)
As you work, save your progress locally.

```bash
# Check which files you've changed
git status

# Stage all changed files (DO NOT USE 'git add .' OR 'git add *' UNLESS YOU KNOW EXACTLY WHAT YOU'RE ADDING, HINT: YOU DON'T)
git add <changed_file(s)_name>

# Save the changes with a clear, descriptive message
git commit -m "<descriptive message about what you did>"

# Push your changes to the remote repository on GitHub
git push
```

## Step 2: Open the Pull Request (On GitHub)
1. Go to the repository on `GitHub.com` and choose your branch.
2. You will see a green button that says **"Compare & pull request"** for your recently pushed branch. Click it.
3. Fill in the title and description of your pull request.
4. Click **Create pull request**.

## Step 3: Clean Up (After the PR is merged) on VS Code
Once a teammate approves the PR and it is merged into `main` on GitHub, clean up your local machine so you are ready for the next task.

```bash
# Go back to main
git checkout main

# Get the newly merged code
git pull origin main

# Delete your old local feature branch to keep things tidy
git branch -d feature/issue-3-lab-schema
```