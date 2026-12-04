# -*- coding: utf-8 -*-
"""Nurses Initial Assessment & Care Plan - Form No: SAMC/NS/5."""
from odoo import api, fields, models

from .case_sheet_mixin import YES_NO


class NurseAssessment(models.Model):
    _name = 'santhigiri.nurse.assessment'
    _description = 'Nurses Initial Assessment & Care Plan'
    _inherit = ['santhigiri.case.sheet.mixin']
    _order = 'assessment_datetime desc, id desc'
    _sequence_code = 'santhigiri.nurse.assessment'
    _form_no = 'SAMC/NS/5'

    assessment_datetime = fields.Datetime(
        string='Date & Time', required=True, default=fields.Datetime.now,
        tracking=True)
    admission_datetime = fields.Datetime(
        string='Time of Admission', compute='_compute_admission_datetime',
        store=True, readonly=False)

    # Details on admission
    bp = fields.Char(string='B.P.', help='e.g. 120/80 mmHg')
    pulse = fields.Char(string='Pulse', help='e.g. 78 /min')
    height = fields.Char(string='Height', help='e.g. 165 cm')
    weight = fields.Char(string='Weight', help='e.g. 60 kg')
    temperature = fields.Char(string='Temp', help='e.g. 98.6 °F')
    mobility = fields.Selection([('self', 'Self'), ('assisted', 'Assisted')],
                                string='Mobility')
    feed = fields.Selection([('self', 'Self'), ('assisted', 'Assisted')],
                            string='Feed')
    vulnerable = fields.Selection(YES_NO, string='Vulnerability')
    vulnerability_type = fields.Selection([
        ('geriatric', 'Geriatric'),
        ('paediatric', 'Paediatric'),
        ('pregnant', 'Pregnant'),
        ('physically_challenged', 'Physically Challenged'),
        ('mentally_challenged', 'Mentally Challenged'),
    ], string='Vulnerability Type')
    vulnerability_note = fields.Char(string='Specify')
    fall_risk_done = fields.Selection(
        YES_NO, string='Whether Fall Risk Assessment Done',
        compute='_compute_fall_risk_done')
    med_dm = fields.Boolean(string='DM')
    med_htn = fields.Boolean(string='HTN')
    med_dyslipidemia = fields.Boolean(string='Dyslipidemia')
    med_thyroid = fields.Boolean(string='Thyroid Dysfunction')
    med_others = fields.Char(string='Others')
    drug_allergies = fields.Char(
        string='Drug Allergies if any', compute='_compute_drug_allergies',
        store=True, readonly=False)

    # Checked by
    checked_datetime = fields.Datetime(string='Checked Date & Time',
                                       default=fields.Datetime.now)
    checked_by_id = fields.Many2one('res.users', string='Checked by',
                                    default=lambda self: self.env.user,
                                    readonly=True)

    care_plan_line_ids = fields.One2many(
        'santhigiri.nurse.care.plan.line', 'assessment_id',
        string='Nursing Care Plan', copy=False)

    @api.depends('inpatient_id')
    def _compute_admission_datetime(self):
        for rec in self:
            if not rec.admission_datetime and rec.inpatient_id:
                rec.admission_datetime = rec.inpatient_id.create_date

    @api.depends('patient_id')
    def _compute_drug_allergies(self):
        for rec in self:
            if not rec.drug_allergies and rec.patient_id:
                rec.drug_allergies = rec.patient_id.allergy_summary or False

    @api.depends('inpatient_id')
    def _compute_fall_risk_done(self):
        FallRisk = self.env['santhigiri.fall.risk']
        for rec in self:
            done = bool(rec.inpatient_id) and bool(FallRisk.search_count(
                [('inpatient_id', '=', rec.inpatient_id.id)], limit=1))
            rec.fall_risk_done = 'yes' if done else 'no'

    def _get_checked_by_designation(self):
        self.ensure_one()
        emp = self.checked_by_id.employee_ids[:1]
        return emp.job_title or emp.job_id.name or '' if emp else ''

    def _get_care_plan_text(self, field):
        """All care-plan lines of one column, numbered when more than one."""
        self.ensure_one()
        values = [l[field] for l in self.care_plan_line_ids if l[field]]
        if len(values) > 1:
            return '\n'.join('%d. %s' % (i, v) for i, v in enumerate(values, 1))
        return values[0] if values else ''

    def _get_medication_for(self):
        self.ensure_one()
        items = [label for flag, label in (
            (self.med_dm, 'DM'), (self.med_htn, 'HTN'),
            (self.med_dyslipidemia, 'Dyslipidemia'),
            (self.med_thyroid, 'Thyroid dysfunction')) if flag]
        if self.med_others:
            items.append(self.med_others)
        return ', '.join(items)


class NurseCarePlanLine(models.Model):
    _name = 'santhigiri.nurse.care.plan.line'
    _description = 'Nursing Care Plan Line'
    _order = 'signed_datetime, id'

    assessment_id = fields.Many2one('santhigiri.nurse.assessment',
                                    required=True, ondelete='cascade',
                                    index=True)
    plan = fields.Text(string='Nursing Care Plan')
    problem = fields.Text(string='Problems identified, if any')
    suggestion = fields.Text(string='Suggestions')
    suggestion_2 = fields.Text(string='Evaluation')
    signed_datetime = fields.Datetime(string='Date & Time',
                                      default=fields.Datetime.now)
    signed_by_id = fields.Many2one('res.users', string='Sign',
                                   default=lambda self: self.env.user,
                                   readonly=True)
