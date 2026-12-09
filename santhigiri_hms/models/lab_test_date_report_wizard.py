# -*- coding: utf-8 -*-

import logging

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class LabTestDateReportWizard(models.TransientModel):
    _name = 'lab.test.date.report.wizard'
    _description = 'Lab Test Datewise Report Wizard'

    report_type = fields.Selection([
        ('datewise_lab', 'Lab Test Datewise Results'),
        ('consolidated_lab', 'Consolidated Lab Report (Test-wise / Lab-wise)'),
        ('consolidated_op_ip', 'Consolidated OP & IP Count Report'),
        ('active_ip_list', 'Date-wise Active IP List'),
    ], string='Report Type', default='datewise_lab', required=True)
    period_grouping = fields.Selection([
        ('daily', 'Daily'),
        ('monthly', 'Monthly'),
        ('yearly', 'Yearly'),
    ], string='Period Grouping', default='daily')
    patient_type_filter = fields.Selection([
        ('all', 'All (OP + IP)'),
        ('outpatient', 'OP Only'),
        ('inpatient', 'IP Only'),
    ], string='Patient Type', default='all')
    start_date = fields.Date(string='Start Date', required=True, default=fields.Date.context_today)
    end_date = fields.Date(string='End Date', required=True, default=fields.Date.context_today)

    def action_print_pdf(self):
        self.ensure_one()
        if self.start_date > self.end_date:
            raise ValidationError(_('Start Date cannot be later than End Date.'))
        return self.env.ref(
            'santhigiri_hms.action_report_lab_test_datewise'
        ).report_action(self)


class ReportLabTestDatewise(models.AbstractModel):
    _name = 'report.santhigiri_hms.report_lab_test_datewise'
    _description = 'Lab Test Datewise & Consolidated PDF Report'

    @staticmethod
    def _period_key(dt_val, grouping):
        if not dt_val:
            return '-'
        d = dt_val.date() if hasattr(dt_val, 'date') else dt_val
        if grouping == 'monthly':
            return d.strftime('%Y-%m')
        if grouping == 'yearly':
            return d.strftime('%Y')
        return d.strftime('%d-%m-%Y')

    @api.model
    def _get_report_values(self, docids, data=None):
        docs = self.env['lab.test.date.report.wizard'].browse(docids)
        wizard = docs[:1]
        lines = []
        test_wise = []
        lab_wise = []
        op_ip_summary = []
        active_ip_rows = []
        total_lab_tests = 0

        if wizard:
            rtype = wizard.report_type or 'datewise_lab'
            if rtype == 'datewise_lab':
                results = self.env['lab.test.result'].search([
                    ('parent_id.state', '=', 'completed'),
                    ('parent_id.date', '>=', wizard.start_date),
                    ('parent_id.date', '<=', wizard.end_date),
                ], order='parent_id asc, id asc')
                for res in results:
                    pt = res.parent_id
                    lines.append({
                        'date': pt.date,
                        'patient': pt.patient_id.name or pt.walkin_patient_name or '',
                        'test': res.test_id.name or '',
                        'result': res.result or '',
                        'normal': res.normal or res.test_id.default_normal_range_male or '',
                        'unit': res.uom_id.name or res.test_id.default_uom_id.name or '',
                    })

            elif rtype == 'consolidated_lab':
                domain = [
                    ('date', '>=', wizard.start_date),
                    ('date', '<=', wizard.end_date),
                ]
                if wizard.patient_type_filter != 'all':
                    domain.append(('patient_type', '=', wizard.patient_type_filter))
                tests = self.env['patient.lab.test'].search(domain, order='date asc, id asc')
                test_counts = {}
                lab_counts = {}
                for pt in tests:
                    lab_name = pt.lab_id.name or 'Main Lab'
                    lab_counts[lab_name] = lab_counts.get(lab_name, 0) + 1
                    assigned = pt.test_ids or pt.walkin_test_ids
                    for t in assigned:
                        total_lab_tests += 1
                        test_counts[t.name] = test_counts.get(t.name, 0) + 1
                test_wise = [{'name': k, 'count': v} for k, v in sorted(test_counts.items())]
                lab_wise = [{'name': k, 'count': v} for k, v in sorted(lab_counts.items())]

            elif rtype == 'consolidated_op_ip':
                grouping = wizard.period_grouping or 'daily'
                buckets = {}
                ops = self.env['hospital.outpatient'].search([
                    ('op_date', '>=', wizard.start_date),
                    ('op_date', '<=', wizard.end_date),
                ])
                for op in ops:
                    k = self._period_key(op.op_date, grouping)
                    buckets.setdefault(k, {'period': k, 'op_count': 0, 'ip_count': 0})
                    buckets[k]['op_count'] += 1
                ips = self.env['hospital.inpatient'].search([
                    ('hosp_date', '>=', wizard.start_date),
                    ('hosp_date', '<=', wizard.end_date),
                ])
                for ip in ips:
                    k = self._period_key(ip.hosp_date, grouping)
                    buckets.setdefault(k, {'period': k, 'op_count': 0, 'ip_count': 0})
                    buckets[k]['ip_count'] += 1
                op_ip_summary = [buckets[k] for k in sorted(buckets.keys())]

            elif rtype == 'active_ip_list':
                ips = self.env['hospital.inpatient'].search([
                    ('state', '=', 'admit'),
                    ('hosp_date', '<=', wizard.end_date),
                    '|', ('discharge_date', '=', False), ('discharge_date', '>=', wizard.start_date),
                ], order='hosp_date asc, id asc')
                for ip in ips:
                    active_ip_rows.append({
                        'ip_no': ip.name or '',
                        'patient': ip.patient_id.name or '',
                        'uhid': ip.uhid_no or ip.patient_id.patient_seq or '',
                        'room': ip.room_id.name if getattr(ip, 'room_id', False) else '',
                        'bed': ip.bed_id.name if getattr(ip, 'bed_id', False) else '',
                        'hosp_date': ip.hosp_date or '',
                    })

        return {
            'doc_ids': docids,
            'doc_model': 'lab.test.date.report.wizard',
            'docs': docs,
            'lines': lines,
            'test_wise': test_wise,
            'lab_wise': lab_wise,
            'total_lab_tests': total_lab_tests,
            'op_ip_summary': op_ip_summary,
            'active_ip_rows': active_ip_rows,
        }