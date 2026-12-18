# -*- coding: utf-8 -*-
"""Common patient header used by every IP case-sheet form.

Every paper form starts with the same block: Patient's Name, Age, Sex,
UHID No., OP No. / IP No., Consultant. All of it is read from the IP
admission, so nurses only pick the admission.
"""
import base64

from odoo import _, api, fields, models
from odoo.tools import file_open, format_datetime


class PrintMixin(models.AbstractModel):
    """Helpers used by the printed (QWeb) forms."""
    _name = 'santhigiri.print.logo.mixin'
    _description = 'Case Records print helpers'

    def _selection_yes_no(self):
        """Yes / No choices, used as fields.Selection('_selection_yes_no')."""
        return [('yes', 'Yes'), ('no', 'No')]

    def _get_print_logo(self, variant=''):
        """Logo for the printed forms.

        1. static/src/img/logo_<variant>.png / logo.png of this module
        2. the Medication Chart logo of santhigiri_hms (if installed)
        3. the company logo (Settings > Companies)
        """
        paths = ['santhigiri_case_records/static/src/img/logo.png',
                 'santhigiri_hms/static/src/img/mac_logo.png']
        if variant:
            paths.insert(0, 'santhigiri_case_records/static/src/img/logo_%s.png'
                         % variant)
        for path in paths:
            try:
                with file_open(path, 'rb') as f:
                    return 'data:image/png;base64,' + base64.b64encode(
                        f.read()).decode()
            except (FileNotFoundError, OSError, ValueError):
                continue
        # No company-logo fallback: Odoo's default "Your logo" image would print.
        return False

    def _fmt_dt(self, value, fmt='dd/MM/yy hh:mm a'):
        """Datetime in the user's timezone, e.g. 03/12/26 10:00 AM."""
        if not value:
            return ''
        return format_datetime(self.env, value, dt_format=fmt)

    def _sel_label(self, fname):
        """Label of a selection field value, e.g. 'self' -> 'Self'."""
        self.ensure_one()
        return dict(self._fields[fname]._description_selection(self.env)).get(
            self[fname]) or ''

    @staticmethod
    def _fmt_float_time(value):
        if not value:
            return ''
        hours, minutes = int(value), int(round((value % 1) * 60))
        if minutes == 60:
            hours, minutes = hours + 1, 0
        return '%02d:%02d' % (hours % 24, minutes)


class CaseSheetMixin(models.AbstractModel):
    _name = 'santhigiri.case.sheet.mixin'
    _description = 'Case Sheet Common Header'
    _inherit = ['mail.thread', 'mail.activity.mixin',
                'santhigiri.print.logo.mixin']

    # Override in each model
    _sequence_code = False
    _form_no = ''

    name = fields.Char(string='Reference', required=True, copy=False,
                       readonly=True, default=lambda self: _('New'))
    form_no = fields.Char(string='Form No', readonly=True,
                          default=lambda self: self._form_no)
    company_id = fields.Many2one('res.company', string='Company',
                                 default=lambda self: self.env.company,
                                 readonly=True)
    inpatient_id = fields.Many2one(
        'hospital.inpatient', string='IP Admission', required=True,
        ondelete='restrict', index=True, tracking=True)
    patient_id = fields.Many2one(
        'res.partner', string="Patient's Name",
        compute='_compute_patient_id', store=True, readonly=False,
        domain=[('patient_seq', 'not in', ['New', 'Employee', 'User'])])
    uhid_no = fields.Char(string='UHID No.', compute='_compute_uhid_no',
                          store=True, readonly=False)
    age = fields.Integer(string='Age', related='patient_id.age',
                         readonly=True)
    gender = fields.Selection(string='Sex', related='patient_id.gender',
                              readonly=True)
    consultant_id = fields.Many2one(
        'hr.employee', string='Consultant',
        related='inpatient_id.attending_doctor_id', store=True,
        readonly=True)
    ip_no = fields.Char(string='IP No.', related='inpatient_id.name',
                        readonly=True)
    op_no = fields.Char(string='OP No.', compute='_compute_op_no')
    admission_date = fields.Date(string='Date of Admission',
                                 related='inpatient_id.hosp_date',
                                 readonly=True)

    @api.depends('inpatient_id')
    def _compute_patient_id(self):
        for rec in self:
            rec.patient_id = rec.inpatient_id.patient_id

    @api.depends('patient_id.uhid_no')
    def _compute_uhid_no(self):
        for rec in self:
            rec.uhid_no = rec.patient_id.uhid_no

    @api.onchange('uhid_no')
    def _onchange_uhid_no(self):
        if self.uhid_no and self.uhid_no != self.patient_id.uhid_no:
            patient = self.env['res.partner'].search(
                [('uhid_no', '=ilike', self.uhid_no.strip())], limit=1)
            if not patient:
                return {'warning': {
                    'title': _('UHID Not Found'),
                    'message': _('No patient has UHID %s.', self.uhid_no)}}
            self.patient_id = patient
            return self._onchange_patient_id()

    @api.onchange('patient_id')
    def _onchange_patient_id(self):
        if self.patient_id and self.inpatient_id.patient_id != self.patient_id:
            inpatient = self.env['hospital.inpatient'].search(
                [('patient_id', '=', self.patient_id.id)],
                order='id desc', limit=1)
            if not inpatient:
                return {'warning': {
                    'title': _('No IP Admission'),
                    'message': _('%s has no IP admission.',
                                 self.patient_id.display_name)}}
            self.inpatient_id = inpatient

    @api.depends('inpatient_id')
    def _compute_op_no(self):
        for rec in self:
            op = rec.inpatient_id.source_op_id if rec.inpatient_id else False
            rec.op_no = op.display_name if op else ''

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if self._sequence_code and vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    self._sequence_code) or _('New')
        return super().create(vals_list)
