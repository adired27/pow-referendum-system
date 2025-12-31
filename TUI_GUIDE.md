# Terminal UI (TUI) Guide

The Referendum System includes a modern, interactive terminal UI built with Textual. This provides a split-screen interface for monitoring votes and casting votes in real-time.

## Features

- **Split-Panel Interface**: Admin dashboard on the left, voting interface on the right
- **Real-Time Updates**: Dashboard auto-refreshes every 5 seconds
- **Interactive Voting**: Cast votes directly from the UI with guided inputs
- **Event Logging**: Bottom panel shows all system events and activities
- **Mouse & Keyboard Support**: Fully interactive with both mouse and keyboard
- **Professional UI**: Modern terminal interface with colors, borders, and live updates

## Interface Layout

```
┌─────────────────────────────────────────────────────────────┐
│                    Referendum System - Interactive TUI       │
├──────────────────────────┬──────────────────────────────────┤
│                          │                                   │
│    ADMIN DASHBOARD       │     VOTING INTERFACE             │
│    (Left Panel)          │     (Right Panel)                │
│                          │                                   │
│  • Live Results          │  • Referendum ID input           │
│  • Vote Statistics       │  • Choice input                  │
│  • Auto-refresh          │  • Difficulty selector           │
│  • Manual refresh button │  • Submit button                 │
│                          │  • Status messages               │
│                          │                                   │
├──────────────────────────┴──────────────────────────────────┤
│                    EVENT LOG                                 │
│  📋 System messages, vote submissions, updates               │
└─────────────────────────────────────────────────────────────┘
│ Q: Quit  R: Refresh                                          │
└─────────────────────────────────────────────────────────────┘
```

## Quick Start

### 1. Launch the TUI

```bash
# Activate your virtual environment
source venv/bin/activate

# Launch interactive mode
python -m referendum interactive \
    --referendum-id "2024-proposal-001" \
    --bucket my-referendum-bucket
```

### 2. Monitor & Vote

Once launched:

**Left Panel (Admin Dashboard):**
- Shows live vote statistics
- Updates automatically every 5 seconds
- Click "Refresh Now" for immediate update
- Click "Stop Auto-Refresh" to pause updates

**Right Panel (Voting Interface):**
- Enter referendum ID (or use same as monitoring)
- Enter your choice (e.g., "yes", "no", "option-a")
- Set difficulty (12-24, default is 16)
- Click "Submit Vote" to cast your vote
- Watch the proof-of-work computation in real-time

**Bottom Panel (Event Log):**
- See all system events
- Vote submissions
- Refresh updates
- Errors and warnings

### 3. Keyboard Shortcuts

- **Q** or **Ctrl+C**: Quit the application
- **R**: Manual refresh of dashboard
- **Tab**: Navigate between input fields
- **Enter**: Submit forms/click buttons
- **Mouse**: Click on buttons and input fields

## Use Cases

### Scenario 1: Live Voting Event

Run the TUI on a projector during a live voting event:

```bash
python -m referendum interactive \
    --referendum-id "town-hall-2024" \
    --bucket public-referendum
```

Participants can see results update in real-time as votes come in.

### Scenario 2: Testing with Multiple Voters

Terminal 1 - Voter 1:
```bash
python -m referendum interactive \
    --referendum-id "test-001" \
    --bucket test-votes \
    --key-dir .referendum/voter1
```

Terminal 2 - Voter 2:
```bash
python -m referendum interactive \
    --referendum-id "test-001" \
    --bucket test-votes \
    --key-dir .referendum/voter2
```

Both terminals will show the same live results, with each able to vote independently.

### Scenario 3: Admin Monitoring Only

If you just want to monitor without voting capability, simply launch the TUI and use only the left panel. The right panel can be ignored.

## Features in Detail

### Admin Dashboard

**Live Statistics:**
- Total votes received
- Valid vs invalid vote counts
- Vote breakdown by choice
- Leading option highlighted
- Last update timestamp

**Controls:**
- "Refresh Now" - Immediate manual refresh
- "Stop/Start Auto-Refresh" - Toggle automatic updates
- Refresh interval display

**Vote Results Table:**
- Each choice with vote count
- Percentage of total
- Visual indication of leader (🏆)
- Sorted by vote count

### Voting Interface

**Input Fields:**
- **Referendum ID**: Which referendum to vote on
- **Choice**: Your vote (e.g., "yes", "no", "alice", "bob")
- **Difficulty**: PoW difficulty (12=fast, 16=normal, 20+=slow)

**Voting Process:**
1. Fill in all fields
2. Click "Submit Vote"
3. Watch PoW computation progress
4. See confirmation when complete
5. Vote appears in dashboard (after refresh)

**Status Messages:**
- 🔑 Loading keypair
- ⛏️ Computing proof-of-work
- ✍️ Signing vote
- 📤 Uploading to S3
- ✅ Success confirmation
- ❌ Error messages

### Event Log

The event log shows timestamped messages with color coding:

- 🔵 **Blue** - Info messages (refreshes, status updates)
- 🟢 **Green** - Success messages (votes cast, successful operations)
- 🟡 **Yellow** - Warnings (refresh paused, validation issues)
- 🔴 **Red** - Errors (failures, exceptions)

Messages format: `[HH:MM:SS] ● Message text`

## Advanced Usage

### Custom Refresh Interval

The default refresh interval is 5 seconds. To change it, you'll need to modify the TUI code:

```python
# In referendum/tui.py, DashboardView class:
self.refresh_interval = 10  # Change to 10 seconds
```

### Using Different Keypairs

Run multiple TUI instances with different keypairs:

```bash
# Terminal 1 - Alice's instance
python -m referendum interactive \
    --referendum-id "election-2024" \
    --bucket votes \
    --key-dir ~/.referendum/alice

# Terminal 2 - Bob's instance
python -m referendum interactive \
    --referendum-id "election-2024" \
    --bucket votes \
    --key-dir ~/.referendum/bob
```

### Network Access

The TUI requires:
- **AWS S3 access** - To read/write votes
- **AWS credentials** - Configured via `aws configure` or environment variables
- **Internet connection** - For S3 API calls

No other network services are required. The TUI is completely self-contained.

## Troubleshooting

### "Textual library not installed"

Install the required dependencies:
```bash
pip install textual rich
```

Or reinstall all requirements:
```bash
pip install -r requirements.txt
```

### "No keypair found"

Generate a keypair before voting:
```bash
python -m referendum generate-key --key-dir .referendum/keys
```

### Dashboard not updating

- Check your internet connection
- Verify S3 bucket access
- Check AWS credentials: `aws s3 ls s3://your-bucket`
- Click "Refresh Now" for manual update
- Check event log for error messages

### Terminal display issues

- Ensure terminal is at least 80x24 characters
- Try maximizing your terminal window
- Use a modern terminal emulator (iTerm2, Windows Terminal, GNOME Terminal)
- Check that your terminal supports colors (most modern terminals do)

### PoW taking too long

- Reduce difficulty (use 12-16 for testing)
- Difficulty 20+ can take 30+ seconds
- PoW progress is shown in the status message
- The UI remains responsive during PoW computation

## Comparison: TUI vs CLI

| Feature | TUI (interactive) | CLI (traditional) |
|---------|-------------------|-------------------|
| Vote monitoring | Real-time, auto-refresh | Manual refresh needed |
| Vote casting | Interactive form | Command-line arguments |
| Multiple actions | Single interface | Multiple commands |
| Visual appeal | Modern, colorful | Plain text output |
| Learning curve | Visual, intuitive | Requires command knowledge |
| Automation | Manual use only | Scriptable |
| Remote use | Terminal only | Works anywhere |

**When to use TUI:**
- Live voting events
- Interactive demos
- Learning and exploration
- Visual monitoring needed

**When to use CLI:**
- Automation and scripts
- CI/CD integration
- Minimal environments
- Programmatic access

## Tips & Tricks

1. **Multiple Windows**: Run multiple TUI instances side-by-side to simulate multiple voters
2. **Screen Recording**: The TUI looks great in demos and screencasts
3. **Pausing Updates**: Stop auto-refresh to freeze results for screenshots
4. **Tab Navigation**: Use Tab key to quickly move between input fields
5. **Copy Results**: The event log shows full vote details you can copy

## Future Enhancements

Planned features for future versions:
- Export results to file from UI
- Vote history view
- Voter identity management
- Custom color themes
- Configurable refresh intervals via UI
- Vote verification panel
- Chart/graph visualizations

## Getting Help

For issues or questions:
1. Check the event log for error messages
2. Review TROUBLESHOOTING.md
3. Verify AWS credentials and S3 access
4. Ensure virtual environment is activated
5. Check that dependencies are installed

The TUI provides a modern, user-friendly interface for the referendum system while maintaining all the security and verification features of the CLI!
