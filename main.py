import sqlite3
from pathlib import Path

from textual.app import App, ComposeResult
from textual.screen import ModalScreen
from textual.widgets import (
    Header,
    Footer,
    DataTable,
    Input,
    Button,
    Label,
    Static,
)
from textual.containers import Center, Horizontal, Vertical

DB_PATH = Path("app.db")


# -------------------------
# Database helpers
# -------------------------
def get_connection():
    return sqlite3.connect(DB_PATH)


def init_db():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL
            )
            """
        )


def fetch_items():
    with get_connection() as conn:
        return conn.execute(
            "SELECT id, title FROM items ORDER BY id"
        ).fetchall()


def get_item(item_id: int):
    with get_connection() as conn:
        return conn.execute(
            "SELECT id, title FROM items WHERE id = ?",
            (item_id,)
        ).fetchone()


def add_item(title: str):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO items (title) VALUES (?)",
            (title,),
        )

def delete_item(item_id: int):
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM items WHERE id = ?",
            (item_id,),
        )


class DeleteItemDialog(ModalScreen):
    DEFAULT_CSS = """
    DeleteItemDialog {
        align: center middle;
        background: $primary-lighten-1 30%;

        #delete_dialog{
            width: 50%;
            height: auto;
            border: thick $background 70%;
            background: $surface-lighten-1;
            Button {
                width: 32%;
                margin: 1;
            }
        }

        Horizontal {
            height: auto;
        }

        Label {
            margin: 1;
        }

        Button {
            width: 50%;
            margin: 1;
        }
    }
    """

    def __init__(self, item_id: int, title: str):
        super().__init__()
        self.item_id = item_id
        self.title = title

    def compose(self) -> ComposeResult:
        yield Vertical(
            Center(Label("Delete Item")),
            Center(Label(f"Are you sure you want to delete '{self.title}'?")),
            Horizontal(
                Button("Delete", id="confirm_delete"),
                Button("Cancel", id="cancel_delete"),
            ),
            id="delete_dialog",
        )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "confirm_delete":
            delete_item(self.item_id)
            self.dismiss()
        elif event.button.id == "cancel_delete":
            self.dismiss()

    def key_enter(self) -> None:
        delete_item(self.item_id)

    def key_escape(self) -> None:
        self.dismiss()


class AddItemDialog(ModalScreen):
    DEFAULT_CSS = """
    AddItemDialog {
        align: center middle;
        background: $primary-lighten-1 30%;

        #add_dialog{
            width: 50%;
            height: auto;
            border: thick $background 70%;
            background: $surface-lighten-1;
            Button {
                width: 32%;
                margin: 1;
            }
        }

        Horizontal {
            height: auto;
        }

        Label {
            margin: 1;
        }

        Button {
            width: 50%;
            margin: 1;
        }
    }
    """

    def compose(self) -> ComposeResult:
        yield Vertical(
            Center(Label("Add New Item")),
            Input(placeholder="New item title...", id="add_input"),
            Horizontal(
                Button("Add", id="confirm_add"),
                Button("Cancel", id="cancel_add"),
            ),
            id="add_dialog",
        )
    
    def add_input_item(self) -> None:
        input_box = self.query_one("#add_input", Input)
        title = input_box.value.strip()
        if title:
            add_item(title)
            self.dismiss()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "confirm_add":
            self.add_input_item()
        elif event.button.id == "cancel_add":
            self.dismiss()

    def key_enter(self) -> None:
        self.add_input_item()

    def key_escape(self) -> None:
        self.dismiss()


# -------------------------
# Textual App
# -------------------------
class SQLiteApp(App):
    BINDINGS = [
        ("a", "add_item", "Add Item"),
        ("q", "quit", "Quit"),
    ]

    def compose(self) -> ComposeResult:
        yield Header()
        yield DataTable(id="table", cursor_type="row")
        yield Footer()

    def on_mount(self) -> None:
        init_db()
        table = self.query_one(DataTable)
        table.add_columns("ID", "Title")
        self.refresh_table()

    def refresh_table(self, value: None | bool = None) -> None:
        table = self.query_one(DataTable)
        table.clear()
        for item_id, title in fetch_items():
            table.add_row(str(item_id), title, key=item_id)

    # -------------------------
    # Actions
    # -------------------------
    def action_add_item(self) -> None:
        self.push_screen(AddItemDialog(), self.refresh_table)
        self.refresh_table()
    
    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        row_key = event.row_key
        if row_key.value is None:
            return

        item = get_item(int(row_key.value))
        if not item:
            return

        item_id = item[0]
        title = item[1]
        self.push_screen(DeleteItemDialog(item_id, title), self.refresh_table)


if __name__ == "__main__":
    SQLiteApp().run()
