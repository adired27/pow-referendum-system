# Testing the TUI

Quick steps to test the Interactive Terminal UI locally without S3.

## Important Note

The TUI **requires** S3 for storing/retrieving votes. However, you can test the interface itself without any votes by creating a bucket and referendum ID.

## Quick Test (With AWS)

If you have AWS credentials configured:

```bash
# 1. Activate environment
source venv/bin/activate

# 2. Generate keypair (if not already done)
python -m referendum generate-key

# 3. Create test bucket
python -m referendum create-bucket --bucket tui-test-$(date +%s)

# 4. Launch TUI
python -m referendum interactive \
    --referendum-id "tui-test-001" \
    --bucket tui-test-TIMESTAMP
```

Replace `TIMESTAMP` with the value from step 3.

## What You'll See

When launched, the TUI will show:

1. **Left Panel**: Admin dashboard
   - Will show "0 votes" initially
   - Auto-refreshes every 5 seconds
   - Shows "Refreshed: 0 valid votes, 0 invalid"

2. **Right Panel**: Voting form
   - Fill in: referendum ID, choice, difficulty
   - Click "Submit Vote"
   - Watch PoW computation
   - See success message

3. **Bottom Panel**: Event log
   - Shows TUI startup messages
   - Displays refresh events
   - Logs vote submissions

## Testing Multiple Voters

### Terminal 1 - Voter Alice:
```bash
# Generate Alice's keys
python -m referendum generate-key --key-dir .referendum/alice

# Launch Alice's TUI
python -m referendum interactive \
    --referendum-id "tui-test-001" \
    --bucket your-test-bucket \
    --key-dir .referendum/alice
```

### Terminal 2 - Voter Bob:
```bash
# Generate Bob's keys
python -m referendum generate-key --key-dir .referendum/bob

# Launch Bob's TUI
python -m referendum interactive \
    --referendum-id "tui-test-001" \
    --bucket your-test-bucket \
    --key-dir .referendum/bob
```

Now:
- Vote from Alice's terminal → See it appear in both terminals after refresh
- Vote from Bob's terminal → See both votes in the results
- Watch the live results update in real-time!

## Testing Without S3 (Limited)

Unfortunately, the TUI requires S3 for full functionality. However, you can:

1. **Check that it launches**:
   ```bash
   python -m referendum interactive \
       --referendum-id "test" \
       --bucket "fake-bucket"
   ```

   The interface will open but show errors when trying to fetch votes.

2. **View the interface**: You can see the layout, panels, and buttons even without S3.

3. **Test voting**: Voting will fail at the S3 upload step, but you can see PoW computation work.

## Expected Behavior

### On First Launch:
- Dashboard shows "0 votes"
- Event log shows startup messages
- Auto-refresh starts (updates every 5s)

### After Voting:
- Status shows PoW progress
- Event log shows vote details
- After ~5 seconds, dashboard updates with new vote
- Results table shows your choice

### With Multiple Voters:
- All terminals show same results
- Each voter can cast exactly one vote
- Duplicates are rejected
- Dashboard updates for everyone

## Troubleshooting

### TUI won't start:
```bash
# Reinstall dependencies
pip install -r requirements.txt

# Verify installation
python -c "from referendum.tui import run_tui; print('OK')"
```

### "No module named textual":
```bash
pip install textual rich
```

### Terminal too small:
- Maximize your terminal window
- Minimum size: 100 columns × 30 rows
- Recommended: Full screen

### Can't see colors:
- Use a modern terminal (iTerm2, Windows Terminal, etc.)
- Check terminal color settings
- Most terminals from 2015+ support colors

## Next Steps

Once you've tested the TUI:

1. **Read TUI_GUIDE.md** for complete documentation
2. **Try different scenarios**: Multiple voters, different choices, varying difficulty
3. **Monitor a real referendum**: Use an actual bucket and referendum ID
4. **Share with others**: Have multiple people test from different machines

## Demo Mode

For presentations or demos:

1. **Pre-populate votes** using CLI:
   ```bash
   # Cast several votes beforehand
   for choice in yes yes yes no no; do
       python -m referendum vote \
           --referendum-id "demo" \
           --choice "$choice" \
           --difficulty 12 \
           --bucket demo-votes
       sleep 2
   done
   ```

2. **Launch TUI on projector**:
   ```bash
   python -m referendum interactive \
       --referendum-id "demo" \
       --bucket demo-votes
   ```

3. **Cast votes live** from voting stations while audience watches results update in real-time!

## Performance Notes

- **Auto-refresh**: Every 5 seconds by default
- **PoW computation**:
  - Difficulty 12: ~0.1 seconds
  - Difficulty 16: ~1-2 seconds
  - Difficulty 20: ~10-30 seconds
- **UI responsiveness**: Remains responsive during PoW
- **S3 latency**: Depends on your network connection

Enjoy the TUI! 🎉
