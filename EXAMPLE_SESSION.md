# Example TUI Session

This document shows what a typical session looks like using the Interactive Terminal UI.

## Starting the TUI

```bash
$ source venv/bin/activate
$ python -m referendum interactive \
    --referendum-id "2024-climate-action" \
    --bucket climate-votes

Launching interactive TUI for referendum '2024-climate-action'...
Press Q or Ctrl+C to exit.
```

## The Interface

Once launched, you'll see a split-screen interface like this:

```
╔════════════════════════════════════════════════════════════════════════════════════╗
║        Referendum System - Interactive Terminal UI                                 ║
║        Monitoring: 2024-climate-action | Bucket: climate-votes                     ║
╠════════════════════════════════════╦═══════════════════════════════════════════════╣
║                                    ║                                               ║
║  Admin Dashboard                   ║  Cast Your Vote                               ║
║                                    ║                                               ║
║  ╭─ 📊 Live Results ──────────╮   ║  Referendum ID:                              ║
║  │ Referendum: 2024-climate-  │   ║  ┌─────────────────────────────────────────┐ ║
║  │            action           │   ║  │2024-climate-action                      │ ║
║  │ Total Votes: 127           │   ║  └─────────────────────────────────────────┘ ║
║  │ (Valid: 124, Invalid: 3)   │   ║                                               ║
║  │ Last Update: 15:23:45      │   ║  Your Choice:                                 ║
║  │                             │   ║  ┌─────────────────────────────────────────┐ ║
║  │ ┏━━━━━━━━━┳━━━━━━┳━━━━━━┓ │   ║  │support                                  │ ║
║  │ ┃ Choice  ┃Votes ┃  %   ┃ │   ║  └─────────────────────────────────────────┘ ║
║  │ ┡━━━━━━━━━╇━━━━━━╇━━━━━━┩ │   ║                                               ║
║  │ │ support │  78  │62.9% │ │   ║  Difficulty (12-24):                          ║
║  │ │         │      │ 🏆   │ │   ║  ┌─────────────────────────────────────────┐ ║
║  │ │ oppose  │  46  │37.1% │ │   ║  │16                                       │ ║
║  │ └─────────┴──────┴──────┘ │   ║  └─────────────────────────────────────────┘ ║
║  ╰─────────────────────────────╯   ║                                               ║
║                                    ║  ┌─────────────────────┐                      ║
║  [ Refresh Now ]                   ║  │   Submit Vote       │                      ║
║  [ Stop Auto-Refresh ]             ║  └─────────────────────┘                      ║
║  Auto-refresh every 5s             ║                                               ║
║                                    ║  ⛏️ Computing proof-of-work...                ║
║                                    ║  This may take a moment...                    ║
╠════════════════════════════════════╩═══════════════════════════════════════════════╣
║  📋 Event Log                                                                       ║
║  15:23:45 ● TUI application started                                                ║
║  15:23:45 ● Monitoring referendum: 2024-climate-action                             ║
║  15:23:45 ● Connected to S3 bucket: climate-votes                                  ║
║  15:23:50 ● Refreshed: 124 valid votes, 3 invalid                                  ║
║  15:24:02 ● Voter ID: 4f0d829ea482...                                              ║
║  15:24:02 ● Starting PoW computation for '2024-climate-action' - 'support'         ║
║  15:24:04 ● PoW completed! Nonce: 45231                                            ║
║  15:24:04 ● Vote cast: 2024-climate-action - support (by 4f0d829ea482...)          ║
║  15:24:10 ● Refreshed: 125 valid votes, 3 invalid                                  ║
╠════════════════════════════════════════════════════════════════════════════════════╣
║  Q: Quit  R: Refresh                                                               ║
╚════════════════════════════════════════════════════════════════════════════════════╝
```

## Workflow Example

### Step 1: Launch and Observe

When you first launch the TUI, you'll see:
- Admin dashboard on the left showing current results
- Empty voting form on the right
- Event log showing connection status

### Step 2: Cast a Vote

1. Fill in the referendum ID (auto-filled if monitoring)
2. Enter your choice (e.g., "support", "oppose", "yes", "no")
3. Set difficulty (16 is good for normal voting)
4. Click "Submit Vote" button
5. Watch the progress:
   - 🔑 Loading keypair...
   - ⛏️ Computing proof-of-work...
   - ✍️ Signing vote...
   - 📤 Uploading to S3...
   - ✅ Vote submitted successfully!

### Step 3: See Live Updates

After submitting your vote:
- Wait for the next auto-refresh (every 5 seconds)
- Or click "Refresh Now" for immediate update
- Watch the vote counts update in the results table
- See your vote appear in the event log

### Step 4: Multiple Voters

Open another terminal with a different keypair:

```bash
# Terminal 2
$ python -m referendum interactive \
    --referendum-id "2024-climate-action" \
    --bucket climate-votes \
    --key-dir .referendum/voter2
```

Both terminals will show the same live results, updating as votes come in!

## Real-World Example: Town Hall Meeting

Imagine using this during a live town hall meeting:

**Projector Screen (Terminal 1):**
```bash
python -m referendum interactive \
    --referendum-id "town-budget-2024" \
    --bucket town-votes
```
- Large display showing live results
- Everyone can see votes coming in
- Transparency in real-time

**Voting Stations (Multiple Terminals):**
```bash
# Station 1
python -m referendum interactive \
    --referendum-id "town-budget-2024" \
    --bucket town-votes \
    --key-dir /kiosks/station1

# Station 2
python -m referendum interactive \
    --referendum-id "town-budget-2024" \
    --bucket town-votes \
    --key-dir /kiosks/station2

# ... etc
```
- Each station has its own keypair
- Voters use the right panel to cast votes
- Results appear on projector automatically

## Event Log Examples

The event log shows color-coded messages:

```
15:23:45 ● TUI application started                        [GREEN - Success]
15:23:45 ● Monitoring referendum: 2024-proposal           [BLUE - Info]
15:23:50 ● Refreshed: 124 valid votes, 3 invalid          [GREEN - Success]
15:24:02 ● Starting PoW computation...                     [BLUE - Info]
15:24:04 ● Vote cast: 2024-proposal - yes                 [GREEN - Success]
15:24:15 ● Auto-refresh paused                            [YELLOW - Warning]
15:24:20 ● Error refreshing votes: Network timeout        [RED - Error]
```

## Keyboard Shortcuts

While the TUI is running:

- **Q** or **Ctrl+C**: Quit the application
- **R**: Refresh dashboard immediately
- **Tab**: Navigate between input fields
- **Enter**: Submit forms
- **Mouse Click**: Click buttons and input fields

## Tips

1. **Maximize Terminal**: The TUI works best in a full-screen terminal (at least 100x30 characters)

2. **Multiple Monitors**: Run dashboard on one screen, voting interface on another

3. **Remote Voting**: Each voter can run the TUI on their own machine, all connecting to the same S3 bucket

4. **Pause and Resume**: Click "Stop Auto-Refresh" to freeze results for screenshots or discussion

5. **Event History**: Scroll the event log to see full history of the session

## Transitioning to Web Dashboard

The current TUI provides:
- ✅ Real-time monitoring
- ✅ Interactive voting
- ✅ Event logging
- ✅ Split-screen interface

Future web dashboard will add:
- 📊 Charts and graphs
- 📱 Mobile access
- 🌐 Public viewing (no voting from browser)
- 📄 Export to PDF/CSV
- 🔗 Shareable links

But the TUI provides the core functionality today, with no web server needed!

## Comparison: Before and After

**Before TUI (CLI only):**
```bash
# Terminal 1: Monitor (manual refresh)
$ python -m referendum count-votes --referendum-id "test-001" --bucket votes
# Wait...
$ python -m referendum count-votes --referendum-id "test-001" --bucket votes
# Repeat...

# Terminal 2: Vote
$ python -m referendum vote --referendum-id "test-001" --choice "yes" --difficulty 16 --bucket votes
# Long command every time...
```

**After TUI:**
```bash
# Single terminal with everything!
$ python -m referendum interactive --referendum-id "test-001" --bucket votes
# Auto-refresh, guided forms, event log, all in one!
```

Much better! 🎉
