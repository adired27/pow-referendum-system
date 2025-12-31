"""
Terminal User Interface for the referendum system.

This module provides a modern, interactive terminal UI using Textual framework.
Features include:
- Split-pane interface with admin dashboard and voting panel
- Real-time vote monitoring with auto-refresh
- Interactive voting wizard
- Event logging
- Keyboard shortcuts and mouse support
"""

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from collections import Counter

from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical, ScrollableContainer
from textual.widgets import (
    Header, Footer, Static, Button, Input, Label,
    DataTable, Log, TabbedContent, TabPane, Select
)
from textual.binding import Binding
from textual.reactive import reactive
from textual import work
from textual.worker import Worker
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from referendum import crypto, pow as pow_module, verify, count
from referendum.storage import VoteStorage, create_vote_object


class VoteStats(Static):
    """Widget displaying vote statistics and results."""

    referendum_id: reactive[str] = reactive("")
    total_votes: reactive[int] = reactive(0)
    valid_votes: reactive[int] = reactive(0)
    invalid_votes: reactive[int] = reactive(0)
    vote_counts: reactive[Dict[str, int]] = reactive({})
    last_update: reactive[str] = reactive("")

    def render(self) -> Panel:
        """Render the vote statistics panel."""
        if not self.referendum_id:
            return Panel(
                "[yellow]No referendum selected[/yellow]\n\n"
                "Use the dashboard to monitor a referendum.",
                title="📊 Vote Statistics",
                border_style="blue"
            )

        # Create results table
        table = Table(show_header=True, header_style="bold magenta", expand=True)
        table.add_column("Choice", style="cyan", no_wrap=True)
        table.add_column("Votes", justify="right", style="green")
        table.add_column("Percentage", justify="right")
        table.add_column("Status")

        if self.vote_counts:
            # Sort by vote count (descending)
            sorted_choices = sorted(
                self.vote_counts.items(),
                key=lambda x: (-x[1], x[0])
            )

            max_votes = max(self.vote_counts.values()) if self.vote_counts else 0

            for choice, vote_count in sorted_choices:
                percentage = (vote_count / self.valid_votes * 100) if self.valid_votes > 0 else 0
                is_leader = vote_count == max_votes
                status = "🏆 LEADING" if is_leader else ""

                table.add_row(
                    choice,
                    str(vote_count),
                    f"{percentage:.1f}%",
                    status
                )
        else:
            table.add_row("-", "0", "0%", "No votes yet")

        # Build info text
        info = Text()
        info.append(f"Referendum: ", style="bold")
        info.append(f"{self.referendum_id}\n", style="cyan")
        info.append(f"Total Votes: ", style="bold")
        info.append(f"{self.total_votes} ", style="green")
        info.append(f"(Valid: {self.valid_votes}, Invalid: {self.invalid_votes})\n")
        info.append(f"Last Update: ", style="bold")
        info.append(f"{self.last_update}\n\n", style="dim")

        # Combine
        from rich.console import Group
        content = Group(info, table)

        return Panel(
            content,
            title="📊 Live Results",
            border_style="blue"
        )


class EventLog(Static):
    """Widget for displaying system events and messages."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.events: List[str] = []
        self.max_events = 100

    def add_event(self, message: str, level: str = "info") -> None:
        """Add an event to the log."""
        timestamp = datetime.now().strftime("%H:%M:%S")

        # Color based on level
        color_map = {
            "info": "blue",
            "success": "green",
            "warning": "yellow",
            "error": "red"
        }
        color = color_map.get(level, "white")

        event = f"[dim]{timestamp}[/dim] [{color}]●[/{color}] {message}"
        self.events.append(event)

        # Keep only recent events
        if len(self.events) > self.max_events:
            self.events.pop(0)

        self.update(self._render_events())

    def _render_events(self) -> Panel:
        """Render events as a panel."""
        if not self.events:
            content = "[dim]No events yet...[/dim]"
        else:
            # Show most recent events (last 20)
            content = "\n".join(self.events[-20:])

        return Panel(
            content,
            title="📋 Event Log",
            border_style="green",
            height=12
        )

    def render(self) -> Panel:
        """Render the event log."""
        return self._render_events()


class DashboardView(Container):
    """Admin dashboard for monitoring referendum results."""

    def __init__(self, referendum_id: str, bucket: str, region: Optional[str] = None, **kwargs):
        super().__init__(**kwargs)
        self.referendum_id = referendum_id
        self.bucket = bucket
        self.region = region
        self.storage = VoteStorage(bucket, region)
        self.refresh_interval = 5  # seconds
        self.is_running = True

    def compose(self) -> ComposeResult:
        """Compose the dashboard widgets."""
        yield Static("[bold cyan]Admin Dashboard[/bold cyan]\n", id="dashboard-title")
        yield VoteStats(id="vote-stats")
        yield Button("Refresh Now", id="refresh-btn", variant="primary")
        yield Button("Stop Auto-Refresh", id="toggle-refresh-btn")
        yield Static(f"[dim]Auto-refresh every {self.refresh_interval}s[/dim]", id="refresh-status")

    async def on_mount(self) -> None:
        """Start auto-refresh when mounted."""
        self.start_auto_refresh()

    @work(exclusive=True, thread=True)
    def start_auto_refresh(self) -> None:
        """Start auto-refreshing vote data."""
        while self.is_running:
            try:
                self.refresh_votes()
            except Exception as e:
                pass  # Silently continue on errors

            # Sleep in small increments to allow stopping
            for _ in range(self.refresh_interval * 10):
                if not self.is_running:
                    break
                import time
                time.sleep(0.1)

    def refresh_votes(self) -> None:
        """Fetch and update vote statistics."""
        try:
            # Download votes
            votes = self.storage.download_all_votes(self.referendum_id)

            # Verify votes
            report = verify.verify_ledger(votes, self.referendum_id)

            # Count votes
            if report.valid_vote_list:
                tally = count.count_votes(report.valid_vote_list, self.referendum_id)
                vote_counts = tally.vote_counts
            else:
                vote_counts = {}

            # Update UI (must be called from main thread)
            self.app.call_from_thread(self._update_stats, report, vote_counts)

        except Exception as e:
            error_msg = str(e)
            if "does not exist" not in error_msg and "NoSuchKey" not in error_msg:
                self.app.call_from_thread(
                    self._log_event,
                    f"Error refreshing votes: {error_msg}",
                    "error"
                )

    def _update_stats(self, report, vote_counts) -> None:
        """Update statistics widgets (must be called from main thread)."""
        stats_widget = self.query_one("#vote-stats", VoteStats)
        stats_widget.referendum_id = self.referendum_id
        stats_widget.total_votes = report.total_votes
        stats_widget.valid_votes = report.valid_votes
        stats_widget.invalid_votes = report.invalid_votes
        stats_widget.vote_counts = vote_counts
        stats_widget.last_update = datetime.now().strftime("%H:%M:%S")

        # Log successful update
        self._log_event(
            f"Refreshed: {report.valid_votes} valid votes, {report.invalid_votes} invalid",
            "success"
        )

    def _log_event(self, message: str, level: str = "info") -> None:
        """Log an event to the event log."""
        try:
            event_log = self.app.query_one(EventLog)
            event_log.add_event(message, level)
        except:
            pass  # Event log might not exist in all views

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "refresh-btn":
            self._log_event("Manual refresh requested", "info")
            self.refresh_votes()
        elif event.button.id == "toggle-refresh-btn":
            self.is_running = not self.is_running
            if self.is_running:
                event.button.label = "Stop Auto-Refresh"
                self.query_one("#refresh-status", Static).update(
                    f"[dim]Auto-refresh every {self.refresh_interval}s[/dim]"
                )
                self._log_event("Auto-refresh enabled", "info")
                self.start_auto_refresh()
            else:
                event.button.label = "Start Auto-Refresh"
                self.query_one("#refresh-status", Static).update(
                    "[yellow]Auto-refresh paused[/yellow]"
                )
                self._log_event("Auto-refresh paused", "warning")


class VotingView(Container):
    """Interactive voting interface."""

    def __init__(self, bucket: str, region: Optional[str] = None,
                 key_dir: str = ".referendum/keys", **kwargs):
        super().__init__(**kwargs)
        self.bucket = bucket
        self.region = region
        self.key_dir = Path(key_dir)
        self.storage = VoteStorage(bucket, region)

    def compose(self) -> ComposeResult:
        """Compose the voting widgets."""
        yield Static("[bold green]Cast Your Vote[/bold green]\n", id="voting-title")
        yield Label("Referendum ID:")
        yield Input(placeholder="e.g., 2024-proposal-001", id="referendum-input")
        yield Label("Your Choice:")
        yield Input(placeholder="e.g., yes, no, option-a", id="choice-input")
        yield Label("Difficulty (12-24):")
        yield Input(placeholder="16", value="16", id="difficulty-input")
        yield Label("")
        yield Button("Submit Vote", id="vote-btn", variant="success")
        yield Static("", id="vote-status")

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle vote submission."""
        if event.button.id == "vote-btn":
            await self.submit_vote()

    async def submit_vote(self) -> None:
        """Submit a vote with proof-of-work."""
        try:
            # Get inputs
            referendum_id = self.query_one("#referendum-input", Input).value.strip()
            choice = self.query_one("#choice-input", Input).value.strip()
            difficulty_str = self.query_one("#difficulty-input", Input).value.strip()

            # Validate inputs
            if not referendum_id:
                self._update_status("❌ Please enter a referendum ID", "error")
                return

            if not choice:
                self._update_status("❌ Please enter your choice", "error")
                return

            try:
                difficulty = int(difficulty_str)
                if difficulty < 1 or difficulty > 30:
                    self._update_status("❌ Difficulty must be between 1-30", "error")
                    return
            except ValueError:
                self._update_status("❌ Difficulty must be a number", "error")
                return

            # Check for keypair
            private_key_path = self.key_dir / "private_key.pem"
            if not private_key_path.exists():
                self._update_status(
                    "❌ No keypair found. Run 'referendum generate-key' first.",
                    "error"
                )
                return

            # Load keys
            self._update_status("🔑 Loading keypair...", "info")
            private_key = crypto.load_private_key(private_key_path)
            public_key = private_key.public_key()
            public_key_hex = crypto.get_public_key_hex(public_key)

            self._log_event(f"Voter ID: {public_key_hex[:16]}...", "info")

            # Compute PoW
            self._update_status(
                f"⛏️  Computing proof-of-work (difficulty {difficulty})...\n"
                "This may take a moment...",
                "info"
            )
            self._log_event(
                f"Starting PoW computation for '{referendum_id}' - '{choice}'",
                "info"
            )

            # Run PoW in worker thread to avoid blocking UI
            nonce, pow_hash = await self.run_pow(
                referendum_id, public_key_hex, choice, difficulty
            )

            self._log_event(f"PoW completed! Nonce: {nonce}", "success")
            pow_hash_hex = pow_hash.hex()

            # Sign vote
            self._update_status("✍️  Signing vote...", "info")
            message = verify.create_vote_message(
                referendum_id, public_key_hex, choice, nonce, pow_hash_hex
            )
            signature = crypto.sign_message(private_key, message)
            signature_hex = signature.hex()

            # Create vote object
            vote_obj = create_vote_object(
                referendum_id=referendum_id,
                public_key_hex=public_key_hex,
                choice=choice,
                nonce=nonce,
                difficulty=difficulty,
                signature_hex=signature_hex,
                pow_hash_hex=pow_hash_hex
            )

            # Upload to S3
            self._update_status("📤 Uploading vote to S3...", "info")
            object_key = self.storage.upload_vote(vote_obj)

            # Success!
            self._update_status(
                f"✅ Vote submitted successfully!\n"
                f"S3 Key: {object_key}",
                "success"
            )
            self._log_event(
                f"Vote cast: {referendum_id} - {choice} (by {public_key_hex[:16]}...)",
                "success"
            )

            # Clear inputs
            self.query_one("#referendum-input", Input).value = ""
            self.query_one("#choice-input", Input).value = ""

        except Exception as e:
            self._update_status(f"❌ Error: {str(e)}", "error")
            self._log_event(f"Vote submission failed: {str(e)}", "error")

    @work(thread=True)
    async def run_pow(self, referendum_id: str, public_key_hex: str,
                      choice: str, difficulty: int):
        """Run proof-of-work in a worker thread."""
        return pow_module.find_valid_nonce(
            referendum_id, public_key_hex, choice, difficulty
        )

    def _update_status(self, message: str, level: str = "info") -> None:
        """Update the voting status message."""
        color_map = {
            "info": "blue",
            "success": "green",
            "error": "red"
        }
        color = color_map.get(level, "white")

        status_widget = self.query_one("#vote-status", Static)
        status_widget.update(f"[{color}]{message}[/{color}]")

    def _log_event(self, message: str, level: str = "info") -> None:
        """Log an event to the event log."""
        try:
            event_log = self.app.query_one(EventLog)
            event_log.add_event(message, level)
        except:
            pass


class ReferendumTUI(App):
    """Main TUI application for referendum system."""

    CSS = """
    Screen {
        layout: grid;
        grid-size: 2 2;
        grid-rows: 1fr 12;
    }

    #left-panel {
        column-span: 1;
        row-span: 1;
        padding: 1;
        border: solid blue;
    }

    #right-panel {
        column-span: 1;
        row-span: 1;
        padding: 1;
        border: solid green;
    }

    #event-log {
        column-span: 2;
        row-span: 1;
    }

    Button {
        margin: 1 0;
    }

    Input {
        margin: 0 0 1 0;
    }

    Label {
        padding: 1 0 0 0;
    }
    """

    BINDINGS = [
        Binding("q", "quit", "Quit", priority=True),
        Binding("r", "refresh", "Refresh"),
        ("ctrl+c", "quit", "Quit"),
    ]

    def __init__(self, referendum_id: str, bucket: str, region: Optional[str] = None,
                 key_dir: str = ".referendum/keys"):
        super().__init__()
        self.referendum_id = referendum_id
        self.bucket = bucket
        self.region = region
        self.key_dir = key_dir
        self.title = "Referendum System - Interactive Terminal UI"
        self.sub_title = f"Monitoring: {referendum_id} | Bucket: {bucket}"

    def compose(self) -> ComposeResult:
        """Create child widgets for the app."""
        yield Header()

        # Left panel: Admin Dashboard
        with ScrollableContainer(id="left-panel"):
            yield DashboardView(
                self.referendum_id,
                self.bucket,
                self.region
            )

        # Right panel: Voting Interface
        with ScrollableContainer(id="right-panel"):
            yield VotingView(
                self.bucket,
                self.region,
                self.key_dir
            )

        # Bottom: Event Log
        yield EventLog(id="event-log")

        yield Footer()

    def on_mount(self) -> None:
        """Initialize the application."""
        event_log = self.query_one(EventLog)
        event_log.add_event("TUI application started", "success")
        event_log.add_event(f"Monitoring referendum: {self.referendum_id}", "info")
        event_log.add_event(f"Connected to S3 bucket: {self.bucket}", "info")

    def action_refresh(self) -> None:
        """Refresh the dashboard."""
        dashboard = self.query_one(DashboardView)
        dashboard.refresh_votes()


def run_tui(referendum_id: str, bucket: str, region: Optional[str] = None,
            key_dir: str = ".referendum/keys") -> None:
    """
    Launch the Textual TUI application.

    Args:
        referendum_id: Referendum to monitor
        bucket: S3 bucket name
        region: AWS region
        key_dir: Directory containing keypair
    """
    app = ReferendumTUI(referendum_id, bucket, region, key_dir)
    app.run()
