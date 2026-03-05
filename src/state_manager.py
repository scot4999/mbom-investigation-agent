"""
State Management Module

Tracks execution state including last run time to avoid reprocessing emails.
"""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any
import pytz


class StateManager:
    """Manages persistent state for the MBOM Investigation Agent."""

    def __init__(self, state_file: Optional[Path] = None):
        """
        Initialize state manager.

        Args:
            state_file: Path to state file (defaults to config/last_run.json)
        """
        if state_file is None:
            project_root = Path(__file__).parent.parent
            config_dir = project_root / 'config'
            config_dir.mkdir(parents=True, exist_ok=True)
            state_file = config_dir / 'last_run.json'

        self.state_file = state_file
        self.state = self._load_state()

    def _load_state(self) -> Dict[str, Any]:
        """Load state from file."""
        if not self.state_file.exists():
            return {
                'last_run_time': None,
                'last_run_success': None,
                'total_runs': 0,
                'parts_investigated_total': 0,
                'last_error': None
            }

        try:
            with open(self.state_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Warning: Failed to load state file: {e}")
            return {}

    def _save_state(self):
        """Save state to file."""
        try:
            with open(self.state_file, 'w') as f:
                json.dump(self.state, f, indent=2)
        except Exception as e:
            print(f"Error: Failed to save state file: {e}")

    def get_last_run_time(self, tz: Optional[pytz.tzinfo.BaseTzInfo] = None) -> Optional[datetime]:
        """
        Get the last successful run time.

        Args:
            tz: Timezone to convert to (optional)

        Returns:
            Datetime of last run, or None if never run
        """
        last_run_str = self.state.get('last_run_time')

        if not last_run_str:
            return None

        try:
            dt = datetime.fromisoformat(last_run_str)
            if tz and dt.tzinfo:
                return dt.astimezone(tz)
            return dt
        except Exception:
            return None

    def set_last_run_time(self, run_time: Optional[datetime] = None):
        """
        Set the last run time.

        Args:
            run_time: Run time (defaults to now)
        """
        if run_time is None:
            run_time = datetime.now(pytz.UTC)

        self.state['last_run_time'] = run_time.isoformat()
        self._save_state()

    def mark_run_start(self, run_id: Optional[str] = None):
        """
        Mark the start of a run.

        Args:
            run_id: Optional run identifier
        """
        self.state['current_run_id'] = run_id
        self.state['current_run_start'] = datetime.now(pytz.UTC).isoformat()
        self._save_state()

    def mark_run_complete(
        self,
        success: bool = True,
        parts_investigated: int = 0,
        error: Optional[str] = None
    ):
        """
        Mark a run as complete.

        Args:
            success: Whether the run was successful
            parts_investigated: Number of parts investigated
            error: Error message if failed
        """
        self.state['last_run_success'] = success
        self.state['last_run_time'] = datetime.now(pytz.UTC).isoformat()
        self.state['total_runs'] = self.state.get('total_runs', 0) + 1
        self.state['parts_investigated_total'] = (
            self.state.get('parts_investigated_total', 0) + parts_investigated
        )

        if error:
            self.state['last_error'] = error

        # Clear current run tracking
        self.state.pop('current_run_id', None)
        self.state.pop('current_run_start', None)

        self._save_state()

    def should_check_emails_since(
        self,
        default_hours_back: int = 24,
        tz: Optional[pytz.tzinfo.BaseTzInfo] = None
    ) -> datetime:
        """
        Determine how far back to check for emails.

        Args:
            default_hours_back: Default hours to look back if no last run
            tz: Timezone for the returned datetime

        Returns:
            Datetime to start checking emails from
        """
        last_run = self.get_last_run_time(tz=tz)

        if last_run:
            # Check since last run, but with 1-hour overlap to be safe
            since_time = last_run - timedelta(hours=1)
        else:
            # No previous run, use default
            if tz:
                now = datetime.now(tz)
            else:
                now = datetime.now(pytz.UTC)
            since_time = now - timedelta(hours=default_hours_back)

        return since_time

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get execution statistics.

        Returns:
            Dictionary of statistics
        """
        return {
            'total_runs': self.state.get('total_runs', 0),
            'parts_investigated_total': self.state.get('parts_investigated_total', 0),
            'last_run_time': self.state.get('last_run_time'),
            'last_run_success': self.state.get('last_run_success'),
            'last_error': self.state.get('last_error')
        }

    def reset_statistics(self):
        """Reset all statistics (keeps last_run_time)."""
        last_run = self.state.get('last_run_time')
        self.state = {
            'last_run_time': last_run,
            'last_run_success': None,
            'total_runs': 0,
            'parts_investigated_total': 0,
            'last_error': None
        }
        self._save_state()


if __name__ == "__main__":
    # Test state manager
    print("State Manager Test")
    print("=" * 60)

    # Create test state manager
    test_state_file = Path("../config/test_state.json")
    test_state_file.parent.mkdir(parents=True, exist_ok=True)

    sm = StateManager(state_file=test_state_file)

    print("Initial state:")
    print(json.dumps(sm.get_statistics(), indent=2))

    print("\nMarking run start...")
    sm.mark_run_start(run_id="TEST-001")

    print("\nSimulating email check time calculation...")
    est = pytz.timezone('America/New_York')
    since_time = sm.should_check_emails_since(default_hours_back=24, tz=est)
    print(f"Should check emails since: {since_time}")

    print("\nMarking run complete...")
    sm.mark_run_complete(success=True, parts_investigated=10)

    print("\nFinal statistics:")
    print(json.dumps(sm.get_statistics(), indent=2))

    print("\n" + "=" * 60)
    print("✓ State manager test complete!")

    # Cleanup test file
    if test_state_file.exists():
        test_state_file.unlink()
        print("✓ Test state file cleaned up")
