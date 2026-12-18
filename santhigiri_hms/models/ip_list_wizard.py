from odoo import fields, models
from odoo.exceptions import UserError


class HospitalIPListWizard(models.TransientModel):
    _name = 'hospital.ip.list.wizard'
    _description = 'IP List (Date / Month / Year)'

    period = fields.Selection([('day', 'Date-wise'), ('month', 'Month-wise'),
                               ('year', 'Year-wise')],
                              string='Group By', default='day', required=True)
    date_from = fields.Date(string='From Date', required=True,
                            default=lambda self: fields.Date.start_of(fields.Date.context_today(self), 'month'))
    date_to = fields.Date(string='To Date', required=True, default=fields.Date.context_today)

    def action_print(self):
        self.ensure_one()
        if self.date_from > self.date_to:
            raise UserError('From Date cannot be after To Date.')
        patients = self.env['hospital.inpatient'].search(
            [('hosp_date', '>=', self.date_from), ('hosp_date', '<=', self.date_to)],
            order='hosp_date, id')
        if not patients:
            raise UserError('No IP admissions in this period.')
        fmt = {'day': '%d/%m/%Y', 'month': '%B %Y', 'year': '%Y'}[self.period]
        groups = {}
        for patient in patients:
            groups.setdefault(patient.hosp_date.strftime(fmt), []).append(patient.id)
        title = 'IP List - %s to %s' % (self.date_from.strftime('%d/%m/%Y'),
                                        self.date_to.strftime('%d/%m/%Y'))
        return self.env.ref('santhigiri_hms.action_report_ip_list').report_action(
            patients, data={'ids': patients.ids, 'title': title, 'period': True,
                            'groups': list(groups.items())})


class ReportIPList(models.AbstractModel):
    _name = 'report.santhigiri_hms.report_ip_list'
    _description = 'IP List Report'

    def _get_report_values(self, docids, data=None):
        data = data or {}
        docs = self.env['hospital.inpatient'].browse(data.get('ids') or docids)
        return {
            'docs': docs,
            'groups': [(label, docs.browse(ids)) for label, ids in data.get('groups') or [('', docs.ids)]],
            'title': data.get('title', 'IP List'),
            'period': data.get('period', False),
        }
