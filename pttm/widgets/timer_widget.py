from textual.widget import Widget
from textual.app import ComposeResult
from textual.widgets import Label, Static
from textual.reactive import reactive
from pttm.analytics import make_event
from pttm.clock import make_clock_ascii
from pttm.config import save_config
from pttm.sound import play_ding

MODE_CONFIG_KEYS = {
    "Focus": "focus_time",
    "Short Break": "short_break_time",
    "Long Break": "long_break_time"
}

class TimerWidget(Widget):
    """Widget to display the large digital countdown timer and control panel."""

    mode = reactive("Focus")
    time_remaining = reactive(25 * 60)
    is_running = reactive(False) #type: ignore

    def compose(self) -> ComposeResult:
        yield Label("FOCUS SESSION", id="timer-title")
        yield Label("No task active", id="active-task-display")
        yield Static(id="timer-clock")
        yield Label("", id="session-count-display")

    def on_mount(self) -> None:
        self.set_interval(1.0, self.tick)

        # Load values from config
        focus_mins = self.app.config["settings"].get("focus_time", 25) #type: ignore
        self.time_remaining = focus_mins * 60
        self.completed_focus_sessions = self.app.config.get("completed_focus_sessions", 0) #type: ignore

        # Force initial display updates
        self.watch_mode(self.mode)
        self.watch_time_remaining(self.time_remaining)
        self.watch_is_running(self.is_running)
        self.refresh_session_display()

    def watch_mode(self, mode: str) -> None:
        try:
            title = self.query_one("#timer-title", Label)
            title.update(f"{mode.upper()} SESSION")

            self.remove_class("mode-focus", "mode-short", "mode-long")
            if mode == "Focus":
                self.add_class("mode-focus")
            elif mode == "Short Break":
                self.add_class("mode-short")
            elif mode == "Long Break":
                self.add_class("mode-long")
        except Exception:
            pass

    def watch_time_remaining(self, seconds: int) -> None:
        try:
            self.query_one("#timer-clock", Static).update(make_clock_ascii(seconds))
        except Exception:
            pass
        if seconds <= 60:
            self.add_class("timer-alert")
        else:
            self.remove_class("timer-alert")

    def watch_is_running(self, is_running: bool) -> None:
        self.set_class(not is_running, "is-paused")

    def tick(self) -> None:
        if self.is_running:
            if self.time_remaining > 0:
                self.time_remaining -= 1
            else:
                self.timer_finished()

    def timer_finished(self) -> None:
        self.is_running = False #type: ignore
        self.update_controls()

        # Terminal visual/audio beep
        print("\a", end="", flush=True)

        self.transition_to_next(auto_start=True)

    def transition_to_next(self, auto_start: bool = False) -> None:
        play_ding()
        if self.mode == "Focus":
            focus_minutes = self.app.config["settings"].get("focus_time", 25) # type: ignore
            history = self.app.config.setdefault("focus_session_history", []) # type: ignore
            history.append(make_event(int(focus_minutes)))
            self.completed_focus_sessions += 1
            self.app.config["completed_focus_sessions"] = self.completed_focus_sessions #type: ignore
            save_config(self.app.config) #type: ignore
            self.app.refresh_analytics() # type: ignore

            self.refresh_session_display()

            if self.app.active_task_id: #type: ignore
                self.app.increment_active_task_pomodoro() #type: ignore

            interval = self.app.config["settings"].get("long_break_interval", 4) #type: ignore
            if self.completed_focus_sessions % interval == 0:
                self.mode = "Long Break"
                self.app.notify("Focus session completed! Time for a long break.", title="Pomodoro Finished", severity="information")
            else:
                self.mode = "Short Break"
                self.app.notify("Focus session completed! Time for a short break.", title="Pomodoro Finished", severity="information")
        else:
            self.mode = "Focus"
            self.app.notify("Break finished! Time to start focusing.", title="Break Finished", severity="warning")

        self.reset_timer_to_mode(auto_start=auto_start)

    def reset_timer_to_mode(self, auto_start: bool = False) -> None:
        key = MODE_CONFIG_KEYS[self.mode]
        minutes = self.app.config["settings"].get(key, 25) #type: ignore
        self.time_remaining = minutes * 60
        should_auto_start = auto_start and self.app.config["settings"].get("auto_start_next", False) #type: ignore
        self.is_running = should_auto_start #type: ignore
        self.update_controls()

    def interval_progress(self) -> tuple[int, int]:
        """Return (sessions done in current interval, interval size)."""
        interval = self.app.config["settings"].get("long_break_interval", 4) #type: ignore
        done_in_interval = self.completed_focus_sessions % interval
        return done_in_interval, interval

    def refresh_session_display(self) -> None:
        """Update the session-count label with pip-style interval progress and total."""
        try:
            done, total = self.interval_progress()
            pips = f"\\[{'|' * done}{'.' * (total - done)}]"
            grand_total = self.completed_focus_sessions
            label_text = f"{pips}  {done} / {total}  ({grand_total} total)"
            self.query_one("#session-count-display", Label).update(label_text)
        except Exception:
            pass

    def reset_interval(self) -> None:
        """Reset only the current interval's sessions (Ctrl+R)."""
        interval = self.app.config["settings"].get("long_break_interval", 4) #type: ignore
        # Roll back to the start of the current interval
        sessions_in_interval = self.completed_focus_sessions % interval
        self.completed_focus_sessions -= sessions_in_interval
        self.app.config["completed_focus_sessions"] = self.completed_focus_sessions #type: ignore
        save_config(self.app.config) #type: ignore
        self.refresh_session_display()

    def update_controls(self) -> None:
        pass
