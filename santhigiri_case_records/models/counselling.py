# -*- coding: utf-8 -*-
"""General Counselling & Financial Counselling.

Three parts, as in the sheet:
  * General counselling   - 7 activities (drop down)
  * Financial counselling - 7 cost items
  * Modifications in the financial part during treatment (1st..5th time)
Each row: counselling done by (staff), date & time, received & agreed by
(name & relationship with patient), date & time.
"""
from odoo import api, fields, models

GENERAL_TOPICS = [
    ('rights', 'Patient Rights & Responsibilities'),
    ('rules', 'Hospital Rules & Regulations'),
    ('insurance', 'Procedures to be followed for insurance or any other '
                  'claims for those who are eligible'),
    ('canteen', 'Canteen Services with timing'),
    ('laboratory', 'Laboratory Services with timing'),
    ('laundry', 'Laundry Services'),
    ('waste', 'Waste Disposal'),
]
FINANCIAL_TOPICS = [
    ('room_rent', 'Room Rent'),
    ('medicine_cost', 'Medicine cost'),
    ('procedure_cost', 'Procedure cost'),
    ('food_expense', 'Medicated food expense of patient'),
    ('diagnostic_payment',
     'Payment method for Diagnostic & Laboratory services'),
    ('package_rate', 'Or Package rate of all the above'),
    ('financial_others', 'Others if any'),
]
MODIFICATION_TOPICS = [
    ('mod_1', '1st Time'), ('mod_2', '2nd Time'), ('mod_3', '3rd Time'),
    ('mod_4', '4th Time'), ('mod_5', '5th Time'),
]
SECTIONS = [
    ('general', 'General Counselling'),
    ('financial', 'Financial Counselling'),
    ('modification', 'Modifications in Financial Part'),
]


class Counselling(models.Model):
    _name = 'santhigiri.counselling'
    _description = 'General & Financial Counselling'
    _inherit = ['santhigiri.case.sheet.mixin']
    _order = 'id desc'
    _sequence_code = 'santhigiri.counselling'
    _form_no = ''

    form_no = fields.Char(readonly=False)
    general_line_ids = fields.One2many(
        'santhigiri.counselling.line', 'counselling_id',
        string='General Counselling', domain=[('section', '=', 'general')],
        default=lambda self: self._default_lines('general', GENERAL_TOPICS))
    financial_line_ids = fields.One2many(
        'santhigiri.counselling.line', 'counselling_id',
        string='Financial Counselling',
        domain=[('section', '=', 'financial')],
        default=lambda self: self._default_lines('financial',
                                                 FINANCIAL_TOPICS))
    modification_line_ids = fields.One2many(
        'santhigiri.counselling.line', 'counselling_id',
        string='Modifications (with reason)',
        domain=[('section', '=', 'modification')])

    @api.model
    def _default_lines(self, section, topics):
        return [(0, 0, {'section': section, 'topic': key, 'sequence': i})
                for i, (key, _label) in enumerate(topics, start=1)]


class CounsellingLine(models.Model):
    _name = 'santhigiri.counselling.line'
    _description = 'Counselling Line'
    _order = 'section, sequence, id'

    counselling_id = fields.Many2one('santhigiri.counselling', required=True,
                                     ondelete='cascade', index=True)
    section = fields.Selection(SECTIONS, required=True, default='general')
    sequence = fields.Integer(default=10)
    topic = fields.Selection(
        GENERAL_TOPICS + FINANCIAL_TOPICS + MODIFICATION_TOPICS,
        string='Activity / Item')
    details = fields.Char(string='Details / Reason')
    done_by_id = fields.Many2one('hr.employee', string='Counselling done by')
    done_datetime = fields.Datetime(string='Done - Date & Time')
    received_by = fields.Char(
        string='Received & agreed by',
        help='Name & Relationship with patient')
    received_datetime = fields.Datetime(string='Received - Date & Time')

    @api.onchange('done_by_id')
    def _onchange_done_by_id(self):
        if self.done_by_id and not self.done_datetime:
            self.done_datetime = fields.Datetime.now()

    @api.onchange('received_by')
    def _onchange_received_by(self):
        if self.received_by and not self.received_datetime:
            self.received_datetime = fields.Datetime.now()
