from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import QDialog,QVBoxLayout,QLabel,QLineEdit,QTableWidget,QTableWidgetItem,QAbstractItemView,QHeaderView,QHBoxLayout,QPushButton,QMessageBox
from .testing_repository import list_all_versions


class TestVersionDialog(QDialog):
    def __init__(self,parent,params,catalog):
        super().__init__(parent);self.params=params;self.catalog=catalog;self.selected_version=None
        self.setWindowTitle('PRUEBAS · Todas las versiones SQL');self.resize(1150,500)
        layout=QVBoxLayout(self);layout.addWidget(QLabel('Incluye versiones publicadas, no marcadas, borradores y archivadas. Seleccione explícitamente la versión y su origen.'))
        self.search=QLineEdit();self.search.setPlaceholderText('Filtrar por versión, descripción, origen o estado…');self.search.textChanged.connect(self.filter_rows);layout.addWidget(self.search)
        self.table=QTableWidget(0,7);self.table.setHorizontalHeaderLabels(['Versión','Origen SQL','Descripción','Estado / marca','Fecha','Activas','Inactivas'])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows);self.table.setSelectionMode(QAbstractItemView.SingleSelection);self.table.setEditTriggers(QAbstractItemView.NoEditTriggers);self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents);self.table.itemDoubleClicked.connect(lambda _:self.accept_selection());layout.addWidget(self.table)
        row=QHBoxLayout();refresh=QPushButton('Actualizar');refresh.clicked.connect(self.load_versions);row.addWidget(refresh);row.addStretch();cancel=QPushButton('Cancelar');cancel.clicked.connect(self.reject);row.addWidget(cancel);use=QPushButton('Probar esta versión');use.clicked.connect(self.accept_selection);row.addWidget(use);layout.addLayout(row);self.load_versions()

    def load_versions(self):
        self.table.setRowCount(0)
        try:
            for item in list_all_versions(self.params,self.catalog):
                row=self.table.rowCount();self.table.insertRow(row)
                for column,value in enumerate((item['codigo'],item['source']['label'],item['description'],item['state'],item['date'] or '',item['active'],item['inactive'])):
                    cell=QTableWidgetItem(str(value))
                    if column==0:cell.setData(Qt.UserRole,item)
                    self.table.setItem(row,column,cell)
            self.filter_rows()
        except Exception as error:QMessageBox.warning(self,'No se consultaron las versiones de prueba',str(error))

    def filter_rows(self):
        needle=self.search.text().casefold().strip()
        for row in range(self.table.rowCount()):self.table.setRowHidden(row,bool(needle) and needle not in ' '.join(self.table.item(row,column).text().casefold() for column in range(self.table.columnCount())))

    def accept_selection(self):
        row=self.table.currentRow()
        if row<0 or self.table.isRowHidden(row):return
        self.selected_version=self.table.item(row,0).data(Qt.UserRole);self.accept()
