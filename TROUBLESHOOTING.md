# Troubleshooting Guide

## Common Issues and Solutions

### Issue: "ModuleNotFoundError: No module named 'click'"

**Symptoms:**
```bash
python3 -m referendum generate-key
# Error: ModuleNotFoundError: No module named 'click'
```

**Cause:**
You haven't installed the dependencies, OR you're using Python 3.10+ which requires a virtual environment.

**Solution:**

1. Create and activate a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # macOS/Linux
   # OR
   venv\Scripts\activate      # Windows
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the command again:
   ```bash
   python -m referendum generate-key
   ```

**Why this happens:**
- Python 3.14+ (and some 3.10+ distributions) implement PEP 668 which prevents installing packages globally
- Running `pip3 install` might install to a different Python version than `python3` uses
- Solution: Always use a virtual environment

---

### Issue: "error: externally-managed-environment"

**Symptoms:**
```bash
pip install -r requirements.txt
# Error: externally-managed-environment
```

**Cause:**
Python 3.10+ requires using a virtual environment for package installation.

**Solution:**
Create and use a virtual environment as shown above. Do NOT use `--break-system-packages` as it can break your system Python.

---

### Issue: "Private key not found"

**Symptoms:**
```bash
python -m referendum vote ...
# Error: Private key not found at .referendum/keys/private_key.pem
```

**Cause:**
You haven't generated a keypair yet.

**Solution:**
```bash
python -m referendum generate-key
```

---

### Issue: "Bucket does not exist"

**Symptoms:**
```bash
python -m referendum vote --bucket my-bucket ...
# Error: The specified bucket does not exist
```

**Cause:**
The S3 bucket hasn't been created yet.

**Solution:**
```bash
python -m referendum create-bucket --bucket my-bucket --region us-east-1
```

---

### Issue: "AWS credentials not configured"

**Symptoms:**
```bash
python -m referendum create-bucket ...
# Error: Unable to locate credentials
```

**Cause:**
AWS credentials are not configured.

**Solution:**

Option 1 - AWS CLI configuration:
```bash
aws configure
# Enter your AWS access key ID
# Enter your AWS secret access key
# Enter default region (e.g., us-east-1)
```

Option 2 - Environment variables:
```bash
export AWS_ACCESS_KEY_ID=your_key_here
export AWS_SECRET_ACCESS_KEY=your_secret_here
export AWS_DEFAULT_REGION=us-east-1
```

Option 3 - AWS credentials file:
Create `~/.aws/credentials`:
```
[default]
aws_access_key_id = your_key_here
aws_secret_access_key = your_secret_here
```

---

### Issue: Proof-of-work is taking too long

**Symptoms:**
The `vote` command is taking minutes or hours to complete.

**Cause:**
Difficulty is set too high.

**Solution:**
Use lower difficulty for testing:
- `--difficulty 12`: ~0.1 seconds
- `--difficulty 16`: ~1-2 seconds (recommended for testing)
- `--difficulty 20`: ~10-30 seconds
- `--difficulty 24`: ~3-5 minutes (production use)

---

### Issue: Multiple Python versions confusion

**Symptoms:**
Packages install successfully but still get "module not found" errors.

**Cause:**
Your system has multiple Python installations, and `pip3` installs to a different Python than `python3` runs.

**Solution:**
Always use a virtual environment. This isolates your project dependencies.

```bash
# Create venv
python3 -m venv venv

# Activate it
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Now python and pip refer to the venv's Python
python -m referendum generate-key  # Works!
```

---

## Verification Checklist

Before reporting an issue, verify:

- [ ] Virtual environment is created (`python3 -m venv venv`)
- [ ] Virtual environment is activated (`source venv/bin/activate`)
- [ ] Dependencies are installed (`pip install -r requirements.txt`)
- [ ] AWS credentials are configured (`aws configure` or env vars)
- [ ] Keypair is generated (`python -m referendum generate-key`)
- [ ] S3 bucket exists (or will be created on first vote)

---

## Getting Help

If you're still having issues:

1. Check which Python you're using:
   ```bash
   which python3
   python3 --version
   ```

2. Verify virtual environment is active:
   ```bash
   which python  # Should show path to venv/bin/python
   ```

3. List installed packages:
   ```bash
   pip list | grep -E "click|boto3|cryptography"
   ```

4. Test import:
   ```bash
   python -c "import click, boto3, cryptography; print('All imports work!')"
   ```
