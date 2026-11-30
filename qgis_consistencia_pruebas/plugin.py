from qgis.PyQt.QtWidgets import QAction
from qgis.PyQt.QtGui import QIcon
from pathlib import Path

from .dialog import ControlCalidadDialog
from .access import authorize


class ControlCalidadPlugin:
    def __init__(self, iface):
        self.iface = iface
        self.action = None
        self.dialog = None

    def initGui(self):
        icon = QIcon(str(Path(__file__).resolve().parent / "icon.svg"))
        self.action = QAction(icon, "Consistencia Lógica · PRUEBAS", self.iface.mainWindow())
        self.action.setWhatsThis("Probar cualquier versión SQL sin cambiar sus marcas en el servidor")
        self.action.triggered.connect(self.open_dialog)
        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToDatabaseMenu("Consistencia Lógica · PRUEBAS", self.action)

    def unload(self):
        if self.action:
            self.iface.removeToolBarIcon(self.action)
            self.iface.removePluginDatabaseMenu("Consistencia Lógica · PRUEBAS", self.action)

    def open_dialog(self):
        if self.dialog is None or not self.dialog.isVisible():
            if not authorize(self.iface.mainWindow()):return
        if self.dialog is None:
            self.dialog = ControlCalidadDialog(self.iface.mainWindow())
        self.dialog._authorized=True
        self.dialog.update_run_availability()
        if self.dialog.isMinimized():
            self.dialog.showNormal()
        else:
            self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()
