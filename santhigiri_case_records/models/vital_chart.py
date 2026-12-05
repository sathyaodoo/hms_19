# -*- coding: utf-8 -*-
"""Vital Chart - Form No: SAMC/CS/19."""
from odoo import fields, models


class VitalChart(models.Model):
    _name = 'santhigiri.vital.chart'
    _description = 'Vital Chart'
    _inherit = ['santhigiri.case.sheet.mixin']
    _order = 'id desc'
    _sequence_code = 'santhigiri.vital.chart'
    _form_no = 'SAMC/CS/19'

    line_ids = fields.One2many('santhigiri.vital.chart.line', 'chart_id',
                               string='Vitals', copy=False)


class VitalChartLine(models.Model):
    _name = 'santhigiri.vital.chart.line'
    _description = 'Vital Chart Entry'
    _order = 'recorded_at, id'

    chart_id = fields.Many2one('santhigiri.vital.chart', required=True,
                               ondelete='cascade', index=True)
    recorded_at = fields.Datetime(string='Date & Time', required=True,
                                  default=fields.Datetime.now)
    temperature = fields.Char(string='Temp', help='e.g. 98.6 °F')
    pulse = fields.Char(string='Pulse', help='e.g. 78 /min')
    bp = fields.Char(string='BP', help='e.g. 120/80')
    remarks = fields.Char(string='Remarks')
    signed_by_id = fields.Many2one('res.users', string='Name & Signature',
                                   default=lambda self: self.env.user,
                                   readonly=True)
