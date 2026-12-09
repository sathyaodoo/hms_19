# -*- coding: utf-8 -*-
"""Fall Risk Assessment.

The Excel sheet repeats the SAMC/NS/5 header of the Nurses Initial
Assessment, so the form number is left editable until the hospital
confirms the correct one.
"""
from odoo import api, fields, models

FALL_RISK_FACTORS = [
    ('previous_fall', 'Previous fall History'),
    ('visual_impairment', 'Visual impairment'),
    ('physical_disability',
     'Physical disability (especially lower limb) of patient'),
    ('muscle_weakness', 'Muscle weakness'),
    ('gait_instability', 'Gait instability of patient'),
    ('balance_mobility', 'Balance & Mobility issue'),
    ('low_bp', 'Low Blood Pressure'),
    ('altered_mental', 'Altered mental status of patient'),
    ('medication_side_effects', 'Possibility of Medication(s) side effects'),
    ('alcohol_drug_withdrawal', 'Alcohol or Drug abuse withdrawal symptoms'),
]


class FallRiskAssessment(models.Model):
    _name = 'santhigiri.fall.risk'
    _description = 'Fall Risk Assessment'
    _inherit = ['santhigiri.case.sheet.mixin']
    _order = 'assessment_datetime desc, id desc'
    _sequence_code = 'santhigiri.fall.risk'
    _form_no = ''

    form_no = fields.Char(readonly=False)
    assessment_datetime = fields.Datetime(
        string='Date & Time', required=True, default=fields.Datetime.now,
        tracking=True)
    assessed_by_id = fields.Many2one('res.users', string='Assessed by',
                                     default=lambda self: self.env.user,
                                     readonly=True)

    previous_fall = fields.Selection('_selection_yes_no', string=FALL_RISK_FACTORS[0][1])
    visual_impairment = fields.Selection('_selection_yes_no', string=FALL_RISK_FACTORS[1][1])
    physical_disability = fields.Selection('_selection_yes_no', string=FALL_RISK_FACTORS[2][1])
    muscle_weakness = fields.Selection('_selection_yes_no', string=FALL_RISK_FACTORS[3][1])
    gait_instability = fields.Selection('_selection_yes_no', string=FALL_RISK_FACTORS[4][1])
    balance_mobility = fields.Selection('_selection_yes_no', string=FALL_RISK_FACTORS[5][1])
    low_bp = fields.Selection('_selection_yes_no', string=FALL_RISK_FACTORS[6][1])
    altered_mental = fields.Selection('_selection_yes_no', string=FALL_RISK_FACTORS[7][1])
    medication_side_effects = fields.Selection('_selection_yes_no', string=FALL_RISK_FACTORS[8][1])
    alcohol_drug_withdrawal = fields.Selection('_selection_yes_no', string=FALL_RISK_FACTORS[9][1])

    yes_count = fields.Integer(string='Factors marked YES',
                               compute='_compute_yes_count', store=True)
    vulnerability = fields.Char(string='Vulnerability')
    risk_level = fields.Selection([
        ('low', 'Low Risk'),
        ('moderate', 'Moderate Risk'),
        ('high', 'High Risk'),
    ], string='Fall Risk Level', default='low', tracking=True)
    preventive_actions = fields.Text(string='Preventive Actions')
    remarks = fields.Text(string='Remarks')

    @api.depends(*[key for key, _label in FALL_RISK_FACTORS])
    def _compute_yes_count(self):
        for rec in self:
            rec.yes_count = sum(1 for key, _label in FALL_RISK_FACTORS
                                if rec[key] == 'yes')

    def _get_print_factors(self):
        self.ensure_one()
        return [(label, self[key]) for key, label in FALL_RISK_FACTORS]
