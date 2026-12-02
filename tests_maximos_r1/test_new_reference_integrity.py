import hashlib
import tempfile
import unittest
from pathlib import Path
from openpyxl import Workbook
from test_maximos import npn
from validador_renumeracion.core import build_maxima
from validador_renumeracion.candidates import identify_candidates
from validador_renumeracion.renumbering import check_non_provisional_unchanged, generate_proposal
from validador_renumeracion.estado_predios import inspect_estado_predios, estado_records

class IntegrityReferenceTests(unittest.TestCase):
    def test_non_provisional_must_remain_equal_for_both_sources(self):
        original=npn(block='0010',plot='0020')
        changed=npn(block='0010',plot='0021')
        rows=[dict(old=original,new=original,line=2),dict(old=original,new=changed,line=3)]
        for model in ('CICA','Modelo Interno'):
            errors,stats=check_non_provisional_unchanged(rows,model,states={original:'ACTIVO'})
            self.assertEqual(stats,dict(checked=2,unchanged=1,changed=1))
            self.assertEqual(errors[0]['expected'],original)
            self.assertEqual(errors[0]['predio_state'],'ACTIVO')

    def test_provisional_policy_depends_on_source_and_confirmed_series(self):
        numbers=[npn(block=b) for b in ('7001','8001','9001','A001')]
        rows=[dict(old=n,new=n,line=i) for i,n in enumerate(numbers)]
        self.assertEqual(check_non_provisional_unchanged(rows,'CICA','9')[1]['checked'],3)
        self.assertEqual(check_non_provisional_unchanged(rows,'CICA','789')[1]['checked'],1)
        self.assertEqual(check_non_provisional_unchanged(rows,'Modelo Interno')[1]['checked'],3)

    def test_cancelled_cica_uses_explicit_assigned_number_even_if_in_reference(self):
        original=npn(block='9001',plot='9001',condition='5')
        assigned=npn(block='0010',plot='0020',condition='5')
        metadata=dict(tipo_mutacion='MODIFICACION_INSCRIPCION_CATASTRAL',numero_predial_renumerado=assigned)
        candidates=identify_candidates([(1,original,'CANCELADO',metadata)],'CICA')
        result=generate_proposal(candidates['rows'],build_maxima([(1,assigned)]),'CICA')
        self.assertEqual(result[0]['new'],assigned)
        self.assertEqual(result[0]['status'],'Asignado en CICA')
        metadata['numero_predial_renumerado']=original
        candidates=identify_candidates([(1,original,'CANCELADO',metadata)],'CICA')
        result=generate_proposal(candidates['rows'],build_maxima([(1,assigned)]),'CICA')
        self.assertFalse(result[0]['new'])

    def test_uploaded_estado_reference_filters_municipality_and_deduplicates_both_states(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'estado.xlsx';book=Workbook();sheet=book.active;sheet.title='EstadoPredio'
            sheet.append(['MUNICIPIO_CODIGO','NUMERO_PREDIAL','ESTADO'])
            first=npn(block='0010',plot='0001');second=npn(block='0010',plot='0009')
            municipality=first[:5]
            for row in [(municipality,first,'ACTIVO'),(municipality,first,'ACTIVO'),(municipality,second,'CANCELADO'),('99999',second,'ACTIVO'),(municipality,first,'OTRO')]:sheet.append(row)
            book.save(path);before=hashlib.sha256(path.read_bytes()).digest()
            _,name,header,_,col,mun,state=inspect_estado_predios(path);stats={}
            result=build_maxima(estado_records(path,name,header,col,mun,state,municipality,stats))
            self.assertEqual(result.unique_npns,2)
            self.assertEqual(stats['active_rows'],2);self.assertEqual(stats['cancelled_rows'],1)
            self.assertEqual(stats['other_municipalities'],1);self.assertEqual(stats['unknown_state'],1)
            self.assertEqual(hashlib.sha256(path.read_bytes()).digest(),before)

    def test_integrity_tab_and_export_keep_changed_non_provisionals_visible(self):
        from test_ui import app
        from unittest.mock import patch
        from openpyxl import load_workbook
        from validador_renumeracion.dialog import MaximaDialog
        from validador_renumeracion.candidate_dialog import CandidateDialog
        from validador_renumeracion.proposal_dialog import ProposalDialog
        owner=MaximaDialog();parent=CandidateDialog(owner)
        dialog=ProposalDialog([],'Prueba de integridad',parent)
        original=npn(block='0010',plot='0020');changed=npn(block='0010',plot='0021')
        try:
            self.assertEqual(parent.r1_mode.count(),3)
            dialog.file_rows=[dict(old=original,new=changed,line=2)]
            dialog.compared=True;dialog.update_comparison_status();dialog.render()
            self.assertEqual(dialog.integrity.topLevelItemCount(),1)
            self.assertEqual(dialog.integrity_stats['changed'],1)
            with tempfile.TemporaryDirectory() as folder:
                filename=str(Path(folder)/'salida.xlsx')
                with patch('validador_renumeracion.proposal_dialog.QFileDialog.getSaveFileName',return_value=(filename,'')):dialog.export()
                book=load_workbook(filename,read_only=True)
                self.assertEqual(book['Integridad no provisionales']['A2'].value,original)
                self.assertEqual(book['Integridad no provisionales']['D2'].value,changed)
                book.close()
            dialog.file_rows=[dict(old=original,new=original,line=2)]
            dialog.update_comparison_status();dialog.render()
            self.assertEqual(dialog.integrity.topLevelItemCount(),0)
            self.assertEqual(dialog.integrity_stats['unchanged'],1)
        finally:dialog.close();parent.close();owner.close()
