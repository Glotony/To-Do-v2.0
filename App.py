
import sys
import os
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime
from PyQt6.QtWidgets import (
    QApplication,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,
    QFrame,QListWidget,QListWidgetItem,QInputDialog,QMessageBox,QAbstractItemView,QSplitter,QDialog)
from PyQt6.QtCore import Qt, QMimeData, QStandardPaths, QTimer
from PyQt6.QtGui import QColor, QBrush, QDrag


# ==================================================
# CONFIGURATION
# ==================================================
SECTIONS = ["To Do", "On Going", "Done"]

COLORS = {
    "To Do": "#C55883",
    "On Going": "#127DC0",
    "Done": "#048F1B",
}
# ==========================================
# APP APPEARANCE
# ==========================================
APP_BACKGROUND = "#1E2028"
FRAME_BACKGROUND = "#292C36"
FRAME_BORDER = "#414653"

TEXT_COLOR = "#FFFFFF"
BUTTON_BACKGROUND = "#393E4B"
BUTTON_TEXT = "#FFFFFF"
BUTTON_HOVER = "#50596A"
HISTORY_BACKGROUND = "#000000"
HISTORY_SELECTION = "#50596A"

APP_FONT = "Segoe UI"
APP_FONT_SIZE = "10pt"

# ==========================================
# GLTONYTODO DATA STORAGE
# ==========================================
# Find Windows Local AppData
local_app_data = QStandardPaths.writableLocation(
    QStandardPaths.StandardLocation.DocumentsLocation
)
if local_app_data:
    APP_DATA_DIR = Path(local_app_data) / "GlotonyTodo"
else:
    fallback = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.AppLocalDataLocation
    )
    APP_DATA_DIR = Path(fallback) / "GlotonyTodo"
DATA_DIR = APP_DATA_DIR / "data"
CURRENT_DIR = DATA_DIR / "Current"
ARCHIVES_DIR = DATA_DIR / "Dates"

# Custom extension, but XML content
CURRENT_FILE = CURRENT_DIR / "board.gtd"

def get_today():
    return datetime.now().strftime("%Y-%m-%d")
def get_archive_file(date_string):
    return ARCHIVES_DIR / date_string / "board.gtd"
# ==================================================
# TASK ITEM
# ==================================================
def create_task_item(text, section):
    item = QListWidgetItem(text)
    item.setBackground(
        QBrush(QColor(COLORS[section]))
    )
    item.setForeground(
        QBrush(QColor("#FFFFFF"))
    )
    item.setTextAlignment(
        Qt.AlignmentFlag.AlignCenter
    )
    return item
# ==================================================
# KANBAN LIST
# ==================================================
class KanbanList(QListWidget):
    def __init__(self, section, save_callback, read_only=False):
        super().__init__()
        self.section = section
        self.save_callback = save_callback
        self.read_only = read_only
        self.setObjectName(section)
        self.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        if not read_only:
            self.setAcceptDrops(True)
            self.setDragEnabled(True)
            self.setDropIndicatorShown(True)
            self.setDragDropMode(
                QAbstractItemView.DragDropMode.DragDrop
            )
            self.setDefaultDropAction(
                Qt.DropAction.MoveAction
            )

    def startDrag(self, supported_actions):
        if self.read_only:
            return
        item = self.currentItem()
        if item is None:
            return
        drag = QDrag(self)
        mime = QMimeData()
        mime.setText(item.text())
        drag.setMimeData(mime)
        drag.exec(Qt.DropAction.MoveAction)

    def dragEnterEvent(self, event):
        if self.read_only:
            event.ignore()
            return
        if isinstance(event.source(), KanbanList):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if self.read_only:
            event.ignore()
            return
        if isinstance(event.source(), KanbanList):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        if self.read_only:
            event.ignore()
            return
        source = event.source()
        if not isinstance(source, KanbanList):
            event.ignore()
            return
        source_item = source.currentItem()
        if source_item is None:
            event.ignore()
            return
        drop_row = self.indexAt(
            event.position().toPoint()
        ).row()
        if drop_row < 0:
            drop_row = self.count()
        source_row = source.row(source_item)

        # Reordering within the same column
        if source is self:
            moved_item = self.takeItem(source_row)
            if drop_row > source_row:
                drop_row -= 1
            self.insertItem(drop_row, moved_item)
            self.setCurrentItem(moved_item)

        # Moving to another column
        else:
            new_item = create_task_item(
                source_item.text(),
                self.section
            )
            self.insertItem(drop_row, new_item)
            source.takeItem(source_row)
            self.setCurrentItem(new_item)
        self.save_callback()
        event.acceptProposedAction()


# ==================================================
# BOARD VIEW
# ==================================================
class BoardView(QWidget):
    def __init__(
        self,
        title="GlotonyTodo",
        read_only=False,
        save_callback=None
    ):
        super().__init__()
        self.read_only = read_only
        self.save_callback = save_callback
        self.sections = {}
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(4, 4, 4, 4)
        main_layout.setSpacing(6)

        for section in SECTIONS:
            column_layout = QVBoxLayout()
            label = QLabel(section)
            label.setAlignment(
                Qt.AlignmentFlag.AlignCenter
            )

            label.setStyleSheet(
                "font-weight: bold; font-size: 16px;"
            )

            column_layout.addWidget(label)

            list_widget = KanbanList(
                section,
                self.save_callback,
                read_only=self.read_only
            )

            column_layout.addWidget(list_widget)
            self.sections[section] = list_widget

            if not read_only:
                add_button = QPushButton("Add Task")
                add_button.clicked.connect(
                    lambda checked=False, s=section:
                    self.add_task(s)
                )
                column_layout.addWidget(add_button)
                remove_button = QPushButton("Remove Task")
                remove_button.clicked.connect(
                    lambda checked=False, lw=list_widget:
                    self.remove_task(lw)
                )
                column_layout.addWidget(remove_button)
            frame = QFrame()

            frame.setFrameShape(
                QFrame.Shape.StyledPanel
            )
            frame.setLayout(column_layout)
            main_layout.addWidget(frame)

    def add_task(self, section):
        if self.read_only:
            return

        dialog = QInputDialog(self)
        dialog.setWindowTitle("Add Task")
        dialog.setLabelText("Task name:")
        dialog.setInputMode(QInputDialog.InputMode.TextInput)

        dialog.setStyleSheet("""
            QInputDialog {
                background-color: #1E2028;
                color: #FFFFFF;
                font-family: 'Segoe UI';
                font-size: 10pt;
            }

            QLabel {
                color: #FFFFFF;
                background-color: #1E2028;
                font-family: 'Segoe UI';
                font-size: 10pt;
            }

            QLineEdit {
                background-color: #000000;
                color: #FFFFFF;
                font-family: 'Segoe UI';
                font-size: 10pt;
                padding: 6px;
                border: 1px solid #414653;
                border-radius: 4px;
            }

            QPushButton {
                background-color: #393E4B;
                color: #FFFFFF;
                font-family: 'Segoe UI';
                border: 1px solid #414653;
                border-radius: 6px;
                padding: 6px 18px;
            }

            QPushButton:hover {
                background-color: #50596A;
            }
        """)

        ok = dialog.exec() == QDialog.DialogCode.Accepted
        if ok:
            text = dialog.textValue()
            if text.strip():
                item = create_task_item(
                    text.strip(),
                    section
                )
                self.sections[section].addItem(item)
                if self.save_callback:
                    self.save_callback()

    def remove_task(self, list_widget):
        if self.read_only:
            return
        selected_items = list_widget.selectedItems()
        if not selected_items:
            return
        for item in selected_items:
            list_widget.takeItem(
                list_widget.row(item)
            )
        if self.save_callback:
            self.save_callback()

    def get_board_data(self):
        data = {}
        for section, list_widget in self.sections.items():
            data[section] = [
                list_widget.item(i).text()
                for i in range(list_widget.count())
                ]
        return data

    def load_board_data(self, data):
        for section in SECTIONS:
            list_widget = self.sections[section]
            list_widget.clear()
            tasks = data.get(section, [])
            for text in tasks:
                item = create_task_item(
                    text,
                    section
                )
                list_widget.addItem(item)


# ==================================================
# XML SAVE / LOAD
# ==================================================
def save_xml(file_path, board_data, date_string):
    file_path.parent.mkdir(
        parents=True,
        exist_ok=True
        )
    root = ET.Element(
        "Board",{
            "name": "GlotonyTodo",
            "date": date_string,
            "version": "1.0"
        })
    for section in SECTIONS:
        column = ET.SubElement(
            root,
            "Column",
            {"name": section}
        )
        for task_text in board_data.get(section, []):
            task = ET.SubElement(column, "Task")
            task.text = task_text
    tree = ET.ElementTree(root)
    ET.indent(tree, space="    ")
    temp_file = file_path.with_suffix(".tmp")
    tree.write(
        temp_file,
        encoding="utf-8",
        xml_declaration=True
    )
    temp_file.replace(file_path)


def load_xml(file_path):
    if not file_path.exists():
        return None
    tree = ET.parse(file_path)
    root = tree.getroot()
    if root.tag != "Board":
        raise ValueError("Invalid board XML file.")
    data = {
        section: []
        for section in SECTIONS
    }
    for column in root.findall("Column"):
        section = column.get("name")
        if section not in data:
            continue
        for task in column.findall("Task"):
            data[section].append(
                task.text or "")
    return data


# ==================================================
# HISTORY PREVIEW
# ==================================================

class HistoryWindow(QDialog):
    def __init__(self, date_string, board_data, parent=None):
        super().__init__(parent)
        self.setWindowTitle(
            f"GlotonyTodo - Archive - {date_string}"
        )
        self.resize(850, 400)
        layout = QVBoxLayout(self)
        title = QLabel(
            f"Archived Board — {date_string}"
        )
        title.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        title.setStyleSheet(
            "font-size: 18px; font-weight: bold;"
        )
        layout.addWidget(title)
        # Read-only board
        board = BoardView(
            read_only=True
        )
        board.load_board_data(board_data)
        layout.addWidget(board)
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.close)
        layout.addWidget(close_button)

def get_saved_board_date(file_path):
    if not file_path.exists():
        return None
    root = ET.parse(file_path).getroot()
    return root.get("date")


# ==================================================
# MAIN APPLICATION
# ==================================================
class KanbanApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("KanbanApp")
        self.setWindowTitle("GlotonyTodo")
        self.resize(1000, 700)
        self.current_date = get_today()
        # ==========================================
        # APPLICATION THEME
        # ==========================================
        self.setStyleSheet(f"""
            QWidget#KanbanApp {{
                background-color: {APP_BACKGROUND};
                color: {TEXT_COLOR};
                font-family: "{APP_FONT}";
                font-size: {APP_FONT_SIZE};
            }}

            QFrame {{
                background-color: {FRAME_BACKGROUND};
                border: 1px solid {FRAME_BORDER};
                border-radius: 8px;
            }}

            QLabel {{
                color: {TEXT_COLOR};
                background: transparent;
                border: none;
                padding: 0px;
                margin: 0px;
                font-family: "{APP_FONT}";
            }}

            QPushButton {{
                background-color: {BUTTON_BACKGROUND};
                color: {BUTTON_TEXT};
                border: 1px solid {FRAME_BORDER};
                border-radius: 6px;
                padding: 7px 12px;
                font-family: "{APP_FONT}";
            }}

            QPushButton:hover {{
                background-color: {BUTTON_HOVER};
            }}

            QPushButton:pressed {{
                background-color: {FRAME_BORDER};
            }}

            QListWidget {{
                background-color: {APP_BACKGROUND};
                color: {TEXT_COLOR};
                border: 1px solid {FRAME_BORDER};
                border-radius: 6px;
                outline: none;
            }}

            QListWidget::item {{
                padding: 6px;
            }}

            QListWidget#HistoryList {{
                background-color: {HISTORY_BACKGROUND};
                color: {TEXT_COLOR};
            }}

            QListWidget#HistoryList::item {{
                padding: 10px;
                margin: 3px;
                border-radius: 5px;
            }}

            QListWidget#HistoryList::item:selected {{
                background-color: {HISTORY_SELECTION};
                color: #FFFFFF;
            }}

            QSplitter::handle:vertical {{
                background-color: {FRAME_BORDER};
                height: 5px;
            }}

            QScrollBar:vertical {{
                background-color: {APP_BACKGROUND};
                width: 10px;
                margin: 0px;
            }}

            QScrollBar::handle:vertical {{
                background-color: {FRAME_BORDER};
                min-height: 25px;
                border-radius: 4px;
            }}

            QScrollBar::handle:vertical:hover {{
                background-color: {BUTTON_HOVER};
            }}

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
        """)

        # ==========================================
        # MAIN LAYOUT
        # ==========================================
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(8)
        splitter = QSplitter(Qt.Orientation.Vertical)
        # ==========================================
        # ACTIVE BOARD
        # ==========================================
        self.board = BoardView(
            save_callback=self.save_everything
        )
        splitter.addWidget(self.board)
        # ==========================================
        # HISTORY PANEL
        # ==========================================
        history_widget = QWidget()
        history_layout = QVBoxLayout(history_widget)
        history_layout.setContentsMargins(4, 4, 4, 4)
        history_header = QHBoxLayout()
        history_label = QLabel("Board History")
        history_label.setStyleSheet(
            "font-weight: bold; font-size: 16px;"
        )
        history_header.addWidget(history_label)
        history_header.addStretch()
        refresh_button = QPushButton("Refresh")
        refresh_button.clicked.connect(self.refresh_history)
        history_header.addWidget(refresh_button)
        open_button = QPushButton("Open Archive")
        open_button.clicked.connect(self.open_selected_archive)
        history_header.addWidget(open_button)
        history_layout.addLayout(history_header)
        self.history_list = QListWidget()
        self.history_list.setObjectName("HistoryList")
        self.history_list.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.history_list.itemDoubleClicked.connect(
            lambda item: self.open_selected_archive()
        )
        history_layout.addWidget(self.history_list)
        splitter.addWidget(history_widget)
        # Initial top/bottom proportions: approximately 2/3 and 1/3.
        splitter.setSizes([450, 220])
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 1)
        main_layout.addWidget(splitter)
        # ==========================================
        # LOAD AND INITIALIZE DATA
        # ==========================================        
        self.load_current_board()
        self.save_everything()
        self.refresh_history()
        # Detect date changes while the application stays open.
        self.date_timer = QTimer(self)
        self.date_timer.timeout.connect(self.check_day_rollover)
        self.date_timer.start(30_000)
    # ==========================================
    # LOAD CURRENT BOARD
    # ==========================================
    def load_current_board(self):
        try:
            data = load_xml(CURRENT_FILE)
            if data is None:
                return
            saved_date = get_saved_board_date(CURRENT_FILE)
            today = get_today()

            # If the app was closed overnight, archive the last saved
            # board under its original date and start today's board empty.
            if saved_date and saved_date != today:
                save_xml(
                    get_archive_file(saved_date),
                    data,
                    saved_date
                )
                data = {section: [] for section in SECTIONS}
            self.board.load_board_data(data)
        except (ET.ParseError, OSError, ValueError) as error:
            QMessageBox.warning(
                self,
                "Load Error",
                "Could not load your current board.\n\n"
                f"{error}"
            )
    # ==========================================
    # SAVE CURRENT BOARD + TODAY'S ARCHIVE
    # ==========================================
    def save_everything(self):
        board_data = self.board.get_board_data()
        try:
            save_xml(
                CURRENT_FILE,
                board_data,
                self.current_date
            )
            archive_file = get_archive_file(self.current_date)
            save_xml(
                archive_file,
                board_data,
                self.current_date
            )
            self.refresh_history()
        except (OSError, ValueError) as error:
            QMessageBox.warning(
                self,
                "Save Error",
                f"Could not save your board:\n\n{error}"
            )
    # ==========================================
    # DAILY DATE ROLLOVER
    # ==========================================
    def check_day_rollover(self):
        today = get_today()
        if today == self.current_date:
            return
        # Preserve the finished board under yesterday's date.
        previous_data = self.board.get_board_data()
        save_xml(
            get_archive_file(self.current_date),
            previous_data,
            self.current_date
        )
        # Start the new day with an empty board.
        self.current_date = today
        empty_board = {section: [] for section in SECTIONS}
        self.board.load_board_data(empty_board)
        self.save_everything()
    # ==========================================
    # HISTORY LIST
    # ==========================================
    def refresh_history(self):
        self.history_list.clear()
        if not ARCHIVES_DIR.exists():
            return
        dates = []
        for folder in ARCHIVES_DIR.iterdir():
            if not folder.is_dir():
                continue
            archive_file = folder / "board.gtd"
            if archive_file.exists():
                dates.append(folder.name)
        dates.sort(reverse=True)
        for date_string in dates:
            archive_file = get_archive_file(date_string)
            try:
                data = load_xml(archive_file)
                if data is None:
                    continue
                task_count = sum(
                    len(tasks) for tasks in data.values()
                )
                item = QListWidgetItem(
                    f"{date_string}    |    {task_count} tasks"
                )
                item.setData(
                    Qt.ItemDataRole.UserRole,
                    date_string
                )
                self.history_list.addItem(item)
            except (ET.ParseError, OSError, ValueError):
                item = QListWidgetItem(
                    f"{date_string}    |    Archive could not be read"
                )
                item.setData(
                    Qt.ItemDataRole.UserRole,
                    date_string
                )
                self.history_list.addItem(item)

    # ==========================================
    # OPEN ARCHIVED BOARD 
    # ==========================================
    def open_selected_archive(self):
        selected_item = self.history_list.currentItem()
        if selected_item is None:
            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Icon.Information)
            msg.setWindowTitle("Board History")
            msg.setText("Please select an archived date first.")

            msg.setStyleSheet(f"""
                QMessageBox {{
                    background-color: {APP_BACKGROUND};
                    color: {TEXT_COLOR};
                }}

                QMessageBox QLabel {{
                    color: {TEXT_COLOR};
                    background: transparent;
                    border: none;
                    font-family: "{APP_FONT}";
                    font-size: {APP_FONT_SIZE};
                }}

                QMessageBox QPushButton {{
                    background-color: {BUTTON_BACKGROUND};
                    color: {BUTTON_TEXT};
                    border: 1px solid {FRAME_BORDER};
                    border-radius: 6px;
                    padding: 6px 18px;
                }}

                QMessageBox QPushButton:hover {{
                    background-color: {BUTTON_HOVER};
                }}
            """)
            msg.exec()
            return
        date_string = selected_item.data(
            Qt.ItemDataRole.UserRole
        )
        archive_file = get_archive_file(date_string)

        try:
            board_data = load_xml(archive_file)
            if board_data is None:
                return
            history_window = HistoryWindow(
                date_string,
                board_data,
                self
            )
            history_window.exec()
        except (ET.ParseError, OSError, ValueError) as error:
            QMessageBox.warning(
                self,
                "Archive Error",
                f"Could not open this archive:\n\n{error}"
            )
# ==========================================
# CLOSE APPLICATION
    # ==========================================
    def closeEvent(self, event):
        self.save_everything()
        event.accept()
# ==================================================
# RUN APPLICATION
# ==================================================
if __name__ == "__main__":

    app = QApplication(sys.argv)
    app.setApplicationName("GlotonyTodo")

    window = KanbanApp()
    window.show()
    sys.exit(app.exec())
