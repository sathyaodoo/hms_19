from odoo import fields, models


class PanchakarmaAssessment(models.Model):
    _name = 'santhigiri.panchakarma.assessment'
    _description = 'Panchakarma Pre-Assessment Chart'
    _inherit = ['santhigiri.case.sheet.mixin']
    _order = 'id desc'
    _sequence_code = 'santhigiri.panchakarma.assessment'
    _form_no = 'SAMC/CS/21'

    assessed_at = fields.Datetime(string='Date & Time', required=True,
                                  default=fields.Datetime.now)
    diagnosis_id = fields.Many2one(
        'hospital.ip.diagnosis', string='Ayurvedic Diagnosis',
        domain="[('inpatient_id', '=', inpatient_id)]")
    procedure_id = fields.Many2one('product.template',
                                   string='Planned Panchakarma',
                                   domain=[('is_procedure', '=', True)])
    duration = fields.Char(string='Duration of Treatment')
    pulse = fields.Char(string='Pulse (bpm)')
    bp = fields.Char(string='Blood Pressure (mmHg)')
    temperature = fields.Char(string='Temperature (°F)')
    respiration = fields.Char(string='Respiration Rate (per min)')
    fitness = fields.Selection([('fit', 'Fit'), ('unfit', 'Unfit')],
                               string='Fitness Status')
    remarks = fields.Text(string='Remarks')
    physician_id = fields.Many2one(
        'hr.employee', string='Physician', domain=[('doctor', '=', True)],
        default=lambda self: self.env.user.employee_id)
