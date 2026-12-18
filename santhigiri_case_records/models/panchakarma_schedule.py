from odoo import fields, models


class PanchakarmaSchedule(models.Model):
    _name = 'santhigiri.panchakarma.schedule'
    _description = 'Panchakarma Schedule'
    _inherit = ['santhigiri.case.sheet.mixin']
    _order = 'id desc'
    _sequence_code = 'santhigiri.panchakarma.schedule'

    room_id = fields.Many2one(related='inpatient_id.room_id', string='Room No')
    bed_id = fields.Many2one(related='inpatient_id.bed_id', string='Bed No')
    line_ids = fields.One2many('santhigiri.panchakarma.schedule.line',
                               'schedule_id', string='Procedures')

    def _get_print_lines(self, gender):
        return self.filtered(lambda s: s.gender == gender).line_ids.sorted(
            lambda l: (l.time_from, l.schedule_id.patient_id.name or ''))


class PanchakarmaScheduleLine(models.Model):
    _name = 'santhigiri.panchakarma.schedule.line'
    _description = 'Panchakarma Schedule Procedure'
    _order = 'time_from, id'

    schedule_id = fields.Many2one('santhigiri.panchakarma.schedule',
                                  string='Schedule', required=True,
                                  ondelete='cascade', index=True)
    time_from = fields.Float(string='From')
    time_to = fields.Float(string='To')
    procedure_id = fields.Many2one('product.template', string='Procedure',
                                   required=True,
                                   domain=[('is_procedure', '=', True)])
    medicine_id = fields.Many2one('product.template', string='Medicine',
                                  domain=[('medicine_ok', '=', True)])
    duration = fields.Char(string='Duration')
    location = fields.Char(string='Location')
    notes = fields.Text(string='Notes')
    treatment_room_id = fields.Many2one('patient.room', string='Treatment Room')
    therapist_id = fields.Many2one('hr.employee', string='Therapist',
                                   domain=[('is_therapist', '=', True)])
    therapist_signature = fields.Binary(string='Therapist Signature', attachment=True)
    consultant_signature = fields.Binary(string='Consultant Signature', attachment=True)
