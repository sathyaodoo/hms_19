from odoo import fields, models


class DoctorObservation(models.Model):
    _name = 'santhigiri.doctor.observation'
    _description = "Doctor's Observation Sheet"
    _inherit = ['santhigiri.case.sheet.mixin']
    _order = 'id desc'
    _sequence_code = 'santhigiri.doctor.observation'
    _form_no = 'SAMC/CS/6'

    line_ids = fields.One2many('santhigiri.doctor.observation.line',
                               'observation_id', string='Observations')


class DoctorObservationLine(models.Model):
    _name = 'santhigiri.doctor.observation.line'
    _description = "Doctor's Observation"
    _order = 'observed_at, id'

    observation_id = fields.Many2one('santhigiri.doctor.observation',
                                     string='Observation Sheet', required=True,
                                     ondelete='cascade', index=True)
    observed_at = fields.Datetime(string='Date & Time', required=True,
                                  default=fields.Datetime.now)
    observation = fields.Text(string='Observation')
    medicine_change = fields.Text(string='Change in Medicine')
    procedure_change = fields.Text(string='Change in Procedure')
    consultant_id = fields.Many2one(
        'hr.employee', string='Consultant', domain=[('doctor', '=', True)],
        default=lambda self: self.env.user.employee_id)
