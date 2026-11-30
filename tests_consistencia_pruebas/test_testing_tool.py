import unittest
from unittest.mock import MagicMock,patch
from qgis.core import QgsApplication
from qgis.PyQt.QtWidgets import QWidget,QDialog
from qgis_consistencia_pruebas import dialog as module
from qgis_consistencia_pruebas import classFactory
from qgis_consistencia_pruebas import access
from qgis_consistencia_pruebas.testing_repository import discover_sources,list_all_versions,load_version_rules

app=QgsApplication.instance() or QgsApplication([],False);app.initQgis()


def render(value):
    from psycopg2 import sql
    if isinstance(value,sql.SQL):return value.string
    if isinstance(value,sql.Identifier):return '.'.join('"'+v+'"' for v in value.strings)
    return ''.join(render(part) for part in value)


TABLE={'kind':'tables','schema':'public','tables':['reglas_cica_v99_prueba'],'columns':['version','componente','codigo_regla','tipo','sentencia_sql','descripcion_regla','descripcion_version','version_publicada','activa','orden','fecha_actualizacion'],'label':'public.reglas_cica_v99_prueba','snc':False}
VERSION={'id':{'table':'reglas_cica_v99_prueba','version':'V99'},'codigo':'V99','source':TABLE,'state':'No marcada'}


class TestingRepositoryTests(unittest.TestCase):
    def test_discovery_includes_new_tables_and_production_and_draft_schemas(self):
        conn=MagicMock();cur=conn.cursor.return_value.__enter__.return_value
        rows=[('public','reglas_cica_v99_prueba',c) for c in TABLE['columns']]
        rows += [('public','reglas_interno_v99',c) for c in TABLE['columns']]
        rows += [('public','reglas_cargue_snc_cica',c) for c in TABLE['columns']]
        for schema in ('sql_cica','sql_cica_prueba'):
            rows += [(schema,'versiones',c) for c in ('id','codigo','estado')]
            rows += [(schema,'reglas',c) for c in ('version_id','componente','codigo_regla','tipo','sentencia_sql')]
        cur.fetchall.return_value=rows
        with patch('psycopg2.connect',return_value=conn):catalog=discover_sources({},'CICA')
        self.assertEqual(len(catalog['sources']),3)
        self.assertIn('sql_cica_prueba.reglas',[s['label'] for s in catalog['sources']])
        conn.set_session.assert_called_once_with(readonly=True);conn.close.assert_called_once()
        with patch('psycopg2.connect',return_value=conn):snc=discover_sources({},'CICA',True)
        self.assertEqual([s['tables'][0] for s in snc['sources']],['reglas_cargue_snc_cica'])

    def test_unmarked_versions_with_only_inactive_rules_are_listed(self):
        conn=MagicMock();cur=conn.cursor.return_value.__enter__.return_value
        cur.fetchall.return_value=[('V99','Prueba',False,False,None,0,3),('V98','Publicada',True,True,None,2,0)]
        with patch('psycopg2.connect',return_value=conn):versions=list_all_versions({}, {'sources':[TABLE]})
        self.assertEqual(versions[0]['state'],'No marcada');self.assertEqual(versions[0]['inactive'],3)
        self.assertEqual(versions[1]['state'],'Publicada')
        query=render(cur.execute.call_args.args[0])
        self.assertIn('GROUP BY version',query);self.assertNotIn('cabecera',query)
        conn.set_session.assert_called_once_with(readonly=True)

    def test_schema_versions_include_draft_and_archived(self):
        source={'kind':'schema','schema':'sql_cica_prueba','label':'sql_cica_prueba.reglas','columns':['version_id','componente','codigo_regla','tipo','sentencia_sql','activa'],'version_columns':['id','codigo','descripcion','estado','fecha_publicacion']}
        conn=MagicMock();cur=conn.cursor.return_value.__enter__.return_value;cur.fetchall.return_value=[(1,'V1','Borrador','BORRADOR',None,0,2),(2,'V2','Vieja','ARCHIVADA',None,1,0)]
        with patch('psycopg2.connect',return_value=conn):versions=list_all_versions({}, {'sources':[source]})
        self.assertEqual([v['state'] for v in versions],['BORRADOR','ARCHIVADA'])
        query=render(cur.execute.call_args.args[0]);self.assertNotIn("estado = 'PUBLICADA'",query)

    def test_rules_keep_exact_sql_and_can_include_inactive_without_publishing(self):
        conn=MagicMock();cur=conn.cursor.return_value.__enter__.return_value
        sentence='select * from {esquema}.ilc_predio\nwhere numero_predial is null'
        cur.fetchall.return_value=[('Administrativas','regla_1','CONTROL',sentence,'Prueba',False)]
        with patch('psycopg2.connect',return_value=conn):rules=load_version_rules({},VERSION,True)
        self.assertEqual(rules[0]['sql'],sentence);self.assertFalse(rules[0]['active'])
        query=render(cur.execute.call_args.args[0]);self.assertNotIn('version_publicada',query);self.assertNotIn('AND activa',query)
        with patch('psycopg2.connect',return_value=conn):load_version_rules({},VERSION,False)
        self.assertIn('AND activa IS TRUE',render(cur.execute.call_args.args[0]))
        self.assertEqual(cur.execute.call_args.args[1],('V99',))
        conn.set_session.assert_called_with(readonly=True)


class TestingUiTests(unittest.TestCase):
    def setUp(self):
        self.widget=module.ControlCalidadDialog();self.addCleanup(self.widget.close)

    def test_inactive_rule_is_executable_only_after_key_gate(self):
        self.widget.repository_rules=[{'type':'CONTROL','component':'Administrativas','sql':'SELECT 1','rule':'prueba','active':False}]
        self.widget.selected_sql_version=VERSION;self.widget.refresh_categories()
        self.assertFalse(self.widget.run_button.isEnabled())
        self.widget._authorized=True;self.widget.update_run_availability()
        self.assertTrue(self.widget.run_button.isEnabled())
        self.assertIn('PRUEBAS',self.widget.windowTitle());self.assertIn('#7C3AED',self.widget.styleSheet())
        self.widget.include_inactive.setChecked(False)
        self.assertIsNone(self.widget.selected_sql_version)

    def test_environment_does_not_hide_unmarked_controls(self):
        with patch('qgis_consistencia_pruebas.dialog.authorize',return_value=True):self.widget._authorized=True
        self.widget.model.blockSignals(True);self.widget.model.setCurrentText('CICA');self.widget.model.blockSignals(False)
        with patch.object(self.widget,'repository_connection_params',side_effect=AssertionError('No consulta marcas para ocultar ambientes')):self.widget.refresh_environment_choices()
        self.assertGreaterEqual(self.widget.environment.findText('Validaciones de consistencia lógica'),0)
        self.assertGreaterEqual(self.widget.environment.findText(module.SNC_ENVIRONMENT),0)

    def test_snc_uses_explicit_picker_and_can_load_unmarked_version(self):
        self.widget.model.blockSignals(True);self.widget.model.setCurrentText('CICA');self.widget.model.blockSignals(False)
        self.widget.environment.blockSignals(True);self.widget.environment.setCurrentText(module.SNC_ENVIRONMENT);self.widget.environment.blockSignals(False)
        version=dict(VERSION,source=dict(TABLE,snc=True))
        rules=[{'type':'CONTROL','component':module.SNC_CATEGORY,'source_component':'Fisicas','rule':'r1','sql':'SELECT 1','description':'','active':False}]
        with patch.object(self.widget,'repository_connection_params',return_value={}),patch.object(self.widget,'repository_source',return_value={'kind':'catalog','sources':[version['source']]}),patch('qgis_consistencia_pruebas.dialog.TestVersionDialog') as picker,patch('qgis_consistencia_pruebas.dialog.load_version_rules',return_value=rules):
            picker.return_value.exec_.return_value=QDialog.Accepted;picker.return_value.selected_version=version
            self.widget.open_sql_version_dialog()
        self.assertEqual(self.widget.selected_sql_version['codigo'],'V99')
        self.assertFalse(self.widget.repository_rules[0]['active'])
        self.assertIn('No marcada',self.widget.sql_version_label.text())

    def test_wrong_or_cancelled_key_does_not_open_plugin_or_start_worker(self):
        window=QWidget();iface=MagicMock();iface.mainWindow.return_value=window;plugin=classFactory(iface);plugin.initGui()
        try:
            with patch('qgis_consistencia_pruebas.plugin.authorize',return_value=False):plugin.open_dialog()
            self.assertIsNone(plugin.dialog)
            with patch('qgis_consistencia_pruebas.dialog.authorize',return_value=False),patch.object(module.RuleWorker,'run') as run:self.widget.run_rules();run.assert_not_called()
            with patch('qgis_consistencia_pruebas.access.QInputDialog.getText',return_value=('bad',True)),patch('qgis_consistencia_pruebas.access.QMessageBox.warning') as warning:
                self.assertFalse(access.authorize());warning.assert_called_once()
            with patch('qgis_consistencia_pruebas.access.QInputDialog.getText',return_value=('',False)):self.assertFalse(access.authorize())
        finally:plugin.unload();window.close()

    def test_gate_allows_correct_verification_and_coexists_with_stable(self):
        self.assertFalse(access.valid_key('una-clave-incorrecta'))
        with patch('qgis_consistencia_pruebas.access.valid_key',return_value=True),patch('qgis_consistencia_pruebas.access.QInputDialog.getText',return_value=('entrada-local',True)):
            self.assertTrue(access.authorize())
        from qgis_control_calidad.dialog import ControlCalidadDialog as Stable
        self.assertNotEqual(Stable.__module__,module.ControlCalidadDialog.__module__)
        stable=Stable()
        try:self.assertNotIn('PRUEBAS',stable.windowTitle())
        finally:stable.close()

    def test_inactive_loaded_sql_reaches_worker_unchanged(self):
        from types import SimpleNamespace
        conn=MagicMock();conn.__enter__.return_value=conn
        cur=conn.cursor.return_value.__enter__.return_value
        cur.description=[SimpleNamespace(name='numero_predial')];cur.fetchall.return_value=[('4102001000000000100010000000000',)]
        statement='SELECT numero_predial FROM {esquema}.ilc_predio'
        worker=module.RuleWorker({},'modelo','','',[('Administrativas','inactiva',statement,'Control de prueba')],model='Modelo Interno de Levantamiento 1.0')
        results=[];errors=[];worker.result.connect(results.append);worker.fatal_error.connect(errors.append)
        with patch('psycopg2.connect',return_value=conn),patch('qgis_consistencia_pruebas.dialog.optimize_temporary_tables'):
            worker.run()
        self.assertEqual(errors,[]);self.assertEqual(len(results),1)
        self.assertEqual(results[0].rule,'inactiva');self.assertEqual(results[0].findings,1)
        cur.execute.assert_called_with('SELECT numero_predial FROM modelo.ilc_predio')

    def test_report_names_and_metadata_identify_testing_tool(self):
        import tempfile
        from pathlib import Path
        from openpyxl import load_workbook
        self.widget.results=[module.RuleResult('prueba','Administrativas','Correcta',0,rows=[])]
        self.widget.execution_info={'Modelo':'CICA','Versión SQL':'V99','Marca/estado de la versión':'No marcada','Incluir reglas no activas':'Sí'}
        with tempfile.TemporaryDirectory() as directory,patch('qgis_consistencia_pruebas.dialog.QFileDialog.getExistingDirectory',return_value=directory),patch('qgis_consistencia_pruebas.dialog.QMessageBox.information'):
            self.widget.export_excel()
            paths=list(Path(directory).glob('*.xlsx'))
            self.assertTrue(paths)
            self.assertTrue(all(path.name.startswith('PRUEBAS_') for path in paths))
            book=load_workbook(next(path for path in paths if 'resumen' in path.name),read_only=True)
            values=[str(value) for row in book.active.values for value in row if value is not None]
            self.assertIn('CONSISTENCIA LÓGICA · PRUEBAS',values);self.assertIn('No marcada',values);book.close()

    def test_reopening_closed_tool_requires_key_again(self):
        window=QWidget();iface=MagicMock();iface.mainWindow.return_value=window;plugin=classFactory(iface);plugin.initGui()
        try:
            with patch('qgis_consistencia_pruebas.plugin.authorize',return_value=True):plugin.open_dialog()
            self.assertTrue(plugin.dialog._authorized)
            plugin.dialog.close();self.assertFalse(plugin.dialog._authorized)
            with patch('qgis_consistencia_pruebas.plugin.authorize',return_value=False) as gate:plugin.open_dialog();gate.assert_called_once()
            self.assertFalse(plugin.dialog.isVisible())
        finally:
            if plugin.dialog:plugin.dialog.close()
            plugin.unload();window.close()

    def test_picker_distinguishes_same_version_in_two_sources(self):
        from qgis_consistencia_pruebas.version_picker import TestVersionDialog
        first=dict(VERSION,description='Uno',date=None,active=0,inactive=1)
        other=dict(TABLE,tables=['reglas_cica_otras'],label='public.reglas_cica_otras')
        second=dict(first,id={'table':'reglas_cica_otras','version':'V99'},source=other)
        with patch('qgis_consistencia_pruebas.version_picker.list_all_versions',return_value=[first,second]):picker=TestVersionDialog(self.widget,{}, {'sources':[TABLE,other]})
        try:
            picker.table.selectRow(1);picker.accept_selection()
            self.assertEqual(picker.selected_version['source']['tables'],['reglas_cica_otras'])
        finally:picker.close()
