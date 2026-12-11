# ToDo : v2.0


## Download

GitHub cannot preview `.exe` files directly. 
Its on github side of fault, To download the application, open the `dist` folder, select `GlotonyTodo_Setup.exe`, 
and click the **Raw** button. Or click the **Download Raw File** Button
Download GlotonyTodo Setup (.exe)
The download will start automatically.
thank you for understooding

ToDo : v2.0 is a revival of desktop to-do application built with **Python** and **PyQt6**. It organizes tasks into three columns and in this update keeps a dated history of previous boards.

## Features

- **Three task columns:** `To Do`, `On Going`, and `Done`.
- **Add tasks:** Create a task in the selected column.
- **Remove tasks:** Select a task and remove it.
- **Drag and drop:** Move tasks between columns and reorder tasks within a column.
- **Automatic saving:** Changes are saved when tasks are added, removed, or moved. The current board is also saved when the application closes.
- **Daily board history:** The application stores an archive for each date.
- **Archive preview:** Select a date and open a read-only preview.
- **Automatic date rollover:** The application checks for a date change every 30 seconds. When a new day is detected, it archives the previous board and starts the new day with empty columns.

## Requirements

- Python
- PyQt6

Install PyQt6:

```bash
pip install PyQt6
```

## Run the application

Save the application source as `App.py` and run:

```bash
python App.py
```

## Storage location

GlotonyTodo uses the Windows **Documents** folder when available.

```text
Documents/
└── GlotonyTodo/
    └── data/
        ├── Current/
        │   └── board.gtd
        └── Dates/
            ├── YYYY-MM-DD/
            │   └── board.gtd
            └── ...
```

If Documents is unavailable, the application falls back to Qt's `AppLocalDataLocation`.

## File format

The `.gtd` extension is GlotonyTodo's custom file extension. The contents of these files are XML, not PowerPoint files.

Each saved board contains its date, columns, and task names.

## Using GlotonyTodo

1. Click **Add Task** under the desired column.
2. Select a task and click **Remove Task** to delete it.
3. Drag tasks between columns to change their status.
4. Drag tasks within a column to reorder them.
5. Use **Refresh** to refresh Board History.
6. Select an archived date and click **Open Archive**, or double-click it, to view the archived board.

## Notes

- The columns represent task status.
- There are no separate completion checkboxes.
- Archive previews are read-only.
- The main board remains editable.
- Keep your `.gtd` files to preserve your saved boards and history.
