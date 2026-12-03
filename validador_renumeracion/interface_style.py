"""Shared visual hierarchy for the read-only renumbering workflow."""
STYLE='''
QDialog { background:#F3F6FA; }
QLabel { color:#17324D; }
QGroupBox { background:white; border:1px solid #D9E5EF; border-radius:8px; margin-top:12px; padding:14px; font-weight:bold; color:#0066B3; }
QGroupBox::title { subcontrol-origin:margin; left:12px; padding:0 5px; }
QComboBox,QLineEdit { background:white; border:1px solid #CDDFEF; border-radius:4px; padding:6px; min-height:20px; }
QComboBox QAbstractItemView { background:white; color:#17324D; selection-background-color:#0066B3; selection-color:white; font-weight:normal; }
QComboBox QAbstractItemView::item { min-height:26px; padding:4px; }
QPushButton { background:#0066B3; color:white; border:1px solid #0066B3; border-radius:5px; padding:8px 12px; }
QPushButton:hover { background:#005491; }
QPushButton[role="secondary"] { background:white; color:#0066B3; border-color:#BDD2E6; }
QPushButton[role="secondary"]:hover { background:#E8F1FA; }
QPushButton[role="primary"] { background:#207548; border-color:#207548; font-weight:bold; }
QPushButton[role="primary"]:hover { background:#185D39; }
QPushButton:disabled { background:#E9ECEF; border-color:#E0E4E8; color:#7B8490; }
QTreeWidget { background:white; alternate-background-color:#F3F8FC; border:1px solid #D9E5EF; }
QHeaderView::section { background:#0066B3; color:white; padding:7px; }
QScrollArea { background:transparent; border:none; }
QLabel[role="guide"] { background:#E8F1FA; color:#005491; border-left:4px solid #0066B3; padding:10px; }
QTabWidget::pane { border:1px solid #D9E5EF; }
QTabBar::tab { background:#E8F1FA; color:#17324D; padding:8px 14px; }
QTabBar::tab:selected { background:white; color:#0066B3; }
'''


def secondary(*buttons):
    for button in buttons:button.setProperty('role','secondary')
