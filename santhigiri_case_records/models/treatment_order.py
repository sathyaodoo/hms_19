from odoo import fields, models


class TreatmentOrder(models.Model):
    _name = 'santhigiri.treatment.order'
    _description = 'Treatment Procedure Order'
    _inherit = ['santhigiri.case.sheet.mixin']
    _order = 'id desc'
    _sequence_code = 'santhigiri.treatment.order'
    _form_no = 'SAMC/CS/18'

    line_ids = fields.One2many('santhigiri.treatment.order.line', 'order_id',
                               string='Treatment Orders')


class TreatmentOrderLine(models.Model):
    _name = 'santhigiri.treatment.order.line'
    _description = 'Treatment Procedure Order Line'
    _order = 'order_datetime, id'

    order_id = fields.Many2one('santhigiri.treatment.order', string='Treatment Order',
                               required=True, ondelete='cascade', index=True)
    order_datetime = fields.Datetime(string='Date & Time', default=fields.Datetime.now)
    procedure_id = fields.Many2one('product.template', string='Procedure',
                                   domain=[('is_procedure', '=', True)])
    medicine_ids = fields.Many2many('product.template', string='Medicine(s)',
                                    domain=[('medicine_ok', '=', True)])
    site = fields.Char(string='Site / Location')
    time_from = fields.Float(string='Duration From')
    time_to = fields.Float(string='Duration To')
    precautions = fields.Text(string='Precautions')
    doctor_id = fields.Many2one('hr.employee', string='Doctor Name',
                                domain=[('doctor', '=', True)])
    doctor_signature = fields.Binary(string='Doctor Signature', attachment=True)
    doctor_signed_at = fields.Datetime(string='Doctor Signed Time')
