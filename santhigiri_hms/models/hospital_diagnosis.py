from odoo import fields, models


class HospitalDiagnosis(models.Model):
    _name = 'hospital.diagnosis'
    _description = 'Diagnosis'
    _order = 'sequence, id'

    sequence = fields.Integer(string='S.No')
    name = fields.Char(string='Disease Name', required=True)
