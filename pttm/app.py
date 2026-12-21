import json
import os
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import Footer, Header, TabbedContent, TabPane, Label, Tab, Tabs
from pttm.config import load_config, save_config
from pttm.widgets.dashboard import Dashboard
from pttm.widgets.settings_tab import SettingsTab
from pttm.widgets.analytics_tab import AnalyticsTab
from pttm.widgets.shortcuts_screen import ShortcutsTab
from pttm.widgets.timer_widget import TimerWidget
from pttm.widgets.task_list_widget import TaskListWidget

class PomodoroApp(App):
    CSS_PATH = "pttm.css"
    TITLE = "PTTM"
    COMMANDS = set()
    ENABLE_COMMAND_PALETTE = False

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("s,space", "toggle_timer", "Start/Pause"),
        ("r", "reset_timer", "Reset"),
        ("ctrl+r", "reset_session", "Reset Session"),
        ("k", "skip_timer", "Skip"),
        ("f", "set_mode_focus", "Focus Mode"),
        ("g", "set_mode_short", "Short Break"),
        ("b", "set_mode_long", "Long Break"),
        ("t", "go_to_todo", "Todo Tab"),
        ("h", "focus_settings", "Settings"),
        ("p", "toggle_shortcuts", "Shortcuts"),
        ("a", "focus_analytics", "Analytics"),
        ("escape", "focus_tab_bar", "Focus Tab Bar"),
    ]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.config = load_config()
        # Log config to startup file next to config file
        from pttm.config import CONFIG_FILE
        log_dir = os.path.dirname(CONFIG_FILE)
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)
            log_file = os.path.join(log_dir, "pttm_startup.log")
        else:
            log_file = "pttm_startup.log"
        try:
            with open(log_file, "w") as f:
                f.write(json.dumps(self.config, indent=4))
        except Exception:
            pass
        self.active_task_id = None

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with TabbedContent(initial="timer-tab"):
            with TabPane("Timer", id="timer-tab"):
                yield TimerWidget()
            with TabPane("Tasks", id="tasks-tab"):
                yield TaskListWidget()
            with TabPane("Analytics", id="analytics-tab"):
                yield AnalyticsTab()
            with TabPane("Settings", id="settings-tab", classes="right-tab"):
                yield SettingsTab()
            with TabPane("Shortcuts", id="shortcuts-tab", classes="right-tab"):
                yield ShortcutsTab()
        # yield Footer(show_command_palette=False, compact=True)

    def on_mount(self) -> None:
        tabs = self.query_one(TabbedContent).query_one(Tabs)
        for tab in tabs.query(Tab):
            if tab.id in ("--content-tab-settings-tab", "--content-tab-shortcuts-tab"):
                tab.add_class("right-tab")
            if tab.id == "--content-tab-settings-tab":
                tab.add_class("settings-right-tab")

    def action_toggle_timer(self) -> None:
        try:
            timer_widget = self.query_one(TimerWidget)
            timer_widget.is_running = not timer_widget.is_running #type: ignore
        except Exception:
            pass

    def action_reset_timer(self) -> None:
        try:
            timer_widget = self.query_one(TimerWidget)
            timer_widget.reset_timer_to_mode()
        except Exception:
            pass

    def action_skip_timer(self) -> None:
        try:
            timer_widget = self.query_one(TimerWidget)
            timer_widget.transition_to_next()
        except Exception:
            pass

    def action_set_mode_focus(self) -> None:
        try:
            timer_widget = self.query_one(TimerWidget)
            timer_widget.mode = "Focus"
            timer_widget.reset_timer_to_mode()
        except Exception:
            pass

    def action_set_mode_short(self) -> None:
        try:
            timer_widget = self.query_one(TimerWidget)
            timer_widget.mode = "Short Break"
            timer_widget.reset_timer_to_mode()
        except Exception:
            pass

    def action_set_mode_long(self) -> None:
        try:
            timer_widget = self.query_one(TimerWidget)
            timer_widget.mode = "Long Break"
            timer_widget.reset_timer_to_mode()
        except Exception:
            pass

    def action_go_to_todo(self) -> None:
        try:
            self.query_one(TabbedContent).active = "tasks-tab"
            self.action_focus_tab_bar()
        except Exception:
            pass

    def action_focus_settings(self) -> None:
        try:
            self.query_one(TabbedContent).active = "settings-tab"
        except Exception:
            pass

    def action_focus_analytics(self) -> None:
        try:
            self.query_one(TabbedContent).active = "analytics-tab"
        except Exception:
            pass

    def action_toggle_shortcuts(self) -> None:
        try:
            self.query_one(TabbedContent).active = "shortcuts-tab"
        except Exception:
            pass

    def action_focus_tab_bar(self) -> None:
        """Focus the tab bar when in the Tasks or Settings tab."""
        try:
            tabbed = self.query_one(TabbedContent)
            if tabbed.active in ("tasks-tab", "settings-tab", "analytics-tab", "shortcuts-tab"):
                from textual.widgets import Tabs
                tabbed.query_one(Tabs).focus()
        except Exception:
            pass

    def action_reset_session(self) -> None:
        try:
            timer_widget = self.query_one(TimerWidget)
            timer_widget.is_running = False #type: ignore
            timer_widget.reset_interval()
            timer_widget.mode = "Focus"
            timer_widget.reset_timer_to_mode()
            self.notify("Interval reset. Back to the start of this cycle.", title="Interval Reset", severity="information")
        except Exception:
            pass

    def update_active_task_display(self) -> None:
        try:
            timer_widget = self.query_one(TimerWidget)
            active_label = timer_widget.query_one("#active-task-display", Label)

            active_task = None
            if self.active_task_id:
                for task in self.config.get("tasks", []):
                    if task["id"] == self.active_task_id:
                        active_task = task
                        break

            if active_task:
                active_label.update(f"Active Task: [bold #50FA7B]{active_task['title']}[/bold #50FA7B]")
                timer_widget.query_one("#timer-clock").add_class("timer-clock-active")
            else:
                active_label.update("No active task selected")
                timer_widget.query_one("#timer-clock").remove_class("timer-clock-active")
        except Exception:
            pass

    def increment_active_task_pomodoro(self) -> None:
        if not self.active_task_id:
            return

        for task in self.config["tasks"]:
            if task["id"] == self.active_task_id:
                task["pomodoros"] += 1
                self.notify(f"Pomodoro recorded for: {task['title']}", title="Task Updated", severity="success") #type: ignore
                break
        save_config(self.config)

        try:
            task_list_widget = self.query_one(TaskListWidget)
            task_list_widget.refresh_tasks()
        except Exception:
            pass

    def on_settings_updated(self) -> None:
        try:
            timer_widget = self.query_one(TimerWidget)
            # Always reset — if running, this stops and resets to the new duration
            timer_widget.reset_timer_to_mode()
            # Reflect any change to long_break_interval in the pip display
            timer_widget.refresh_session_display()
        except Exception:
            pass

    def refresh_analytics(self) -> None:
        try:
            self.query_one(AnalyticsTab).refresh_analytics()
        except Exception:
            pass

def main():
    app = PomodoroApp()
    app.run()

if __name__ == "__main__":
    main()
