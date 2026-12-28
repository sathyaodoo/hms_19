from odoo import fields, models


class MedicationOrder(models.Model):
    _name = 'santhigiri.medication.order'
    _description = 'Medication Order'
    _inherit = ['santhigiri.case.sheet.mixin']
    _order = 'id desc'
    _sequence_code = 'santhigiri.medication.order'
    _form_no = 'SAMC/CS/12'

    line_ids = fields.One2many('santhigiri.medication.order.line', 'order_id',
                               string='Medication Orders')


class MedicationOrderLine(models.Model):
    _name = 'santhigiri.medication.order.line'
    _description = 'Medication Order Line'
    _order = 'order_datetime, id'

    order_id = fields.Many2one('santhigiri.medication.order', string='Medication Order',
                               required=True, ondelete='cascade', index=True)
    order_datetime = fields.Datetime(string='Date & Time', default=fields.Datetime.now)
    medicine_id = fields.Many2one('product.template', string='Name of the Medication',
                                  domain=[('medicine_ok', '=', True)])
    route = fields.Char(string='Route')
    site = fields.Char(string='Site')
    dose = fields.Char(string='Dose')
    time = fields.Char(string='Time')
    anupana = fields.Char(string='Anupana')
    remarks = fields.Text(string='Remarks')
    doctor_id = fields.Many2one('hr.employee', string='Name of the Doctor',
                                domain=[('doctor', '=', True)])
    doctor_signature = fields.Binary(string='Doctor Signature', attachment=True)
