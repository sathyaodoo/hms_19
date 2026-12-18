# -*- coding: utf-8 -*-
"""Medication Administration Chart (Form No: SAMC/NS/2).

One chart per IP admission. Header = patient details taken from the
admission; lines = every dose given by the nurse (medicine, dose,
frequency, anupana, date, time, sign).
"""
import base64

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import file_open

PRINT_BLOCKS_PER_PAGE = 7
PRINT_SLOTS_PER_BLOCK = 15


class HospitalMedicationChart(models.Model):
    _name = 'hospital.medication.chart'
    _description = 'Medication Administration Chart'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'admission_datetime desc, id desc'

    name = fields.Char(string='Reference', required=True, copy=False,
                       readonly=True, default=lambda self: _('New'))
    form_no = fields.Char(string='Form No', default='SAMC/NS/2',
                          readonly=True)
    inpatient_id = fields.Many2one(
        'hospital.inpatient', string='IP Admission', required=True,
        ondelete='cascade', index=True, tracking=True)
    patient_id = fields.Many2one(
        'res.partner', string="Patient's Name",
        compute='_compute_patient_id', store=True, readonly=False,
        domain=[('patient_seq', 'not in', ['New', 'Employee', 'User'])])
    admission_datetime = fields.Datetime(
        string='Admission Date & Time', tracking=True,
        compute='_compute_admission_datetime', store=True, readonly=False)
    consultant_id = fields.Many2one(
        'hr.employee', string='Name of the Consultant',
        related='inpatient_id.attending_doctor_id', store=True,
        readonly=True)
    uhid_no = fields.Char(string='UHID No.', compute='_compute_uhid_no',
                          store=True, readonly=False)
    age = fields.Integer(string='Age', related='patient_id.age',
                         readonly=True)
    gender = fields.Selection(string='Sex', related='patient_id.gender',
                              readonly=True)
    line_ids = fields.One2many(
        'hospital.medication.chart.line', 'chart_id',
        string='Medication Administration', copy=True)
    notes = fields.Text(string='Notes')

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
    def _compute_admission_datetime(self):
        for rec in self:
            if rec.inpatient_id and not rec.admission_datetime:
                rec.admission_datetime = rec.inpatient_id.create_date
            elif not rec.admission_datetime:
                rec.admission_datetime = fields.Datetime.now()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'hospital.medication.chart') or _('New')
        return super().create(vals_list)

    def action_load_medication_plan(self):
        """Add one line per medicine of the admission's Medication Plan."""
        self.ensure_one()
        plans = self.inpatient_id.medication_plan_ids
        if not plans:
            raise UserError(_('This admission has no Medication Plan yet.'))
        frequency_labels = dict(
            plans._fields['frequency']._description_selection(self.env))
        self.write({'line_ids': [(0, 0, {
            'medicine_id': plan.medicine_id.id,
            'dose': plan.dosage,
            'frequency': frequency_labels.get(plan.frequency, ''),
            'anupana': plan.anupanam,
            'date': False,
            'signed_by_id': False,
        }) for plan in plans]})
        return True

    def init(self):
        # Old records were saved with Form No 'SAMC/NS2'; correct them on upgrade.
        self.env.cr.execute("SELECT to_regclass('hospital_medication_chart')")
        if self.env.cr.fetchone()[0]:
            self.env.cr.execute(
                "UPDATE hospital_medication_chart SET form_no = 'SAMC/NS/2' "
                "WHERE form_no IS NULL OR form_no = 'SAMC/NS2'")

    # ------------------------------------------------------------------
    # Printing (Form No: SAMC/NS/2 layout)
    # ------------------------------------------------------------------
    def _get_print_logo(self):
        try:
            with file_open('santhigiri_hms/static/src/img/mac_logo.png', 'rb') as f:
                return 'data:image/png;base64,' + base64.b64encode(f.read()).decode()
        except (FileNotFoundError, OSError):
            return ''  # print still works, only the logo is missing

    @staticmethod
    def _format_print_time(value):
        if not value:
            return ''
        hours, minutes = int(value), int(round((value % 1) * 60))
        if minutes == 60:
            hours, minutes = hours + 1, 0
        return '%02d:%02d' % (hours % 24, minutes)

    def _get_print_pages(self):
        """Group lines per medicine like the paper form.

        Returns a list of pages; each page has 7 blocks; each block has the
        medicine text and 15 administration slots (date / time / sign).
        Lines without a date are prescriptions not yet given.
        """
        self.ensure_one()
        groups, index = [], {}
        for line in self.line_ids.sorted('id'):
            key = (line.medicine_id.id, (line.dose or '').strip(),
                   (line.frequency or '').strip(), (line.anupana or '').strip())
            if key not in index:
                index[key] = {
                    'medicine': line.medicine_id.name or '',
                    'dose': key[1], 'frequency': key[2], 'anupana': key[3],
                    'given': [],
                }
                groups.append(index[key])
            if line.date:
                index[key]['given'].append(line)

        def empty_block():
            return {'medicine': '', 'dose': '', 'frequency': '', 'anupana': '',
                    'slots': [None] * PRINT_SLOTS_PER_BLOCK}

        blocks = []
        for group in groups:
            given = sorted(group['given'], key=lambda l: (l.date, l.time, l.id))
            slots = [{
                'date': l.date.strftime('%d/%m'),
                'time': self._format_print_time(l.time),
                'sign': (l.signed_by_id.name or '').split(' ')[0][:12],
            } for l in given]
            chunks = [slots[i:i + PRINT_SLOTS_PER_BLOCK]
                      for i in range(0, len(slots), PRINT_SLOTS_PER_BLOCK)] or [[]]
            for n, chunk in enumerate(chunks):
                blocks.append({
                    'medicine': group['medicine'] + (_(' (contd.)') if n else ''),
                    'dose': group['dose'], 'frequency': group['frequency'],
                    'anupana': group['anupana'],
                    'slots': chunk + [None] * (PRINT_SLOTS_PER_BLOCK - len(chunk)),
                })
        pages = [blocks[i:i + PRINT_BLOCKS_PER_PAGE]
                 for i in range(0, len(blocks), PRINT_BLOCKS_PER_PAGE)] or [[]]
        for page in pages:
            page.extend(empty_block() for _i in range(PRINT_BLOCKS_PER_PAGE - len(page)))
        return pages


class HospitalMedicationChartLine(models.Model):
    _name = 'hospital.medication.chart.line'
    _description = 'Medication Administration Chart Line'
    _order = 'date desc, time desc, id desc'

    chart_id = fields.Many2one('hospital.medication.chart', required=True,
                               ondelete='cascade', index=True)
    medicine_id = fields.Many2one(
        'product.template', string='Name of the Medicine', required=True,
        domain=[('medicine_ok', '=', True)])
    dose = fields.Char(string='Dose of the Medicine')
    frequency = fields.Char(string='Frequency of Medication',
                            help='e.g. 1-0-1, Twice Daily')
    anupana = fields.Char(string='Anupana')
    date = fields.Date(string='Date', default=fields.Date.context_today)
    time = fields.Float(string='Time')
    remarks = fields.Char(string='Remarks')
    signed_by_id = fields.Many2one(
        'res.users', string='Sign', default=lambda self: self.env.user)
