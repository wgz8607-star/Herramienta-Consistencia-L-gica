import unittest
from unittest.mock import MagicMock,patch
from test_maximos import npn
from validador_renumeracion.database import estado_database_records

class EstadoPublicTests(unittest.TestCase):
    def test_read_only_reader_filters_in_sql_and_preserves_text_identifiers(self):
        connection=MagicMock();cursor=connection.cursor.return_value.__enter__.return_value
        cursor.fetchall.return_value=[('MUNICIPIO_CODIGO','character varying'),('NUMERO_PREDIAL','text'),('ESTADO','text')]
        cursor.__iter__.return_value=iter([(npn(),)])
        with patch('validador_renumeracion.database.psycopg2.connect',return_value=connection):
            self.assertEqual(list(estado_database_records({},'tabla con espacios',npn()[:5])),[(1,npn())])
        connection.set_session.assert_called_once_with(readonly=True,isolation_level='REPEATABLE READ')
        query,values=cursor.execute.call_args.args
        self.assertEqual(values,(npn()[:5],npn()[:5]))
        self.assertIn('ACTIVO',str(query));self.assertIn('CANCELADO',str(query))
        self.assertIn('tabla con espacios',str(query));connection.close.assert_called_once()

    def test_missing_columns_or_numeric_npn_are_rejected(self):
        for columns in ([],[('municipio_codigo','text'),('numero_predial','numeric'),('estado','text')]):
            connection=MagicMock();cursor=connection.cursor.return_value.__enter__.return_value;cursor.fetchall.return_value=columns
            with patch('validador_renumeracion.database.psycopg2.connect',return_value=connection):
                with self.assertRaises(ValueError):list(estado_database_records({},'estado_predios','08421'))

    def test_option_three_refreshes_reference_and_clears_it_on_error_or_table_change(self):
        from test_ui import app
        from validador_renumeracion.dialog import MaximaDialog
        from validador_renumeracion.candidate_dialog import CandidateDialog
        owner=MaximaDialog();dialog=CandidateDialog(owner);code=npn()[:5]
        try:
            dialog.cica_municipality.addItem('Municipio',code);dialog.cica_municipality.setCurrentIndex(dialog.cica_municipality.count()-1)
            dialog.r1_mode.setCurrentIndex(2)
            with patch('validador_renumeracion.repository.repository_params',return_value={'dbname':'sentencias'}),patch('validador_renumeracion.database.estado_database_records',side_effect=[iter([(1,npn(plot='0001'))]),iter([(1,npn(plot='0002'))]),ValueError('Sin datos')]) as reader,patch('validador_renumeracion.candidate_dialog.QMessageBox.warning'):
                dialog.read_selected_r1();self.assertIn(npn(plot='0001'),owner.result.r1_numbers)
                dialog.read_selected_r1();self.assertIn(npn(plot='0002'),owner.result.r1_numbers)
                self.assertNotIn(npn(plot='0001'),owner.result.r1_numbers)
                self.assertIn('Consultado:',dialog.r1_status.text())
                self.assertEqual(reader.call_args.args,({'dbname':'sentencias'},'estado_predios',code))
                dialog.read_selected_r1();self.assertIsNone(owner.result);self.assertFalse(dialog.maxima_button.isEnabled())
            dialog.estado_table.setText('otra_tabla');self.assertFalse(dialog.propose_button.isEnabled())
        finally:dialog.close();owner.close()
