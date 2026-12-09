# -*- coding: utf-8 -*-
from odoo import api, fields, models


class HospitalMrdFileIssue(models.Model):
    _name = 'hospital.mrd.file.issue'
    _description = 'MRD File Issue Register'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'issue_date desc, id desc'

    name = fields.Char(string='Issue Ref', required=True, copy=False, default='New', readonly=True)
    patient_id = fields.Many2one(
        'res.partner',
        string='Patient',
        required=True,
        domain=[('patient_seq', 'not in', ['New', 'Employee', 'User'])],
    )
    uhid_no = fields.Char(related='patient_id.uhid_no', store=True, readonly=True, string='UHID')
    file_no = fields.Char(string='File / IP / OP No.')
    issued_to_id = fields.Many2one('hr.employee', string='Issued To (Doctor / Staff)', required=True)
    department_id = fields.Many2one('hospital.department', string='Department')
    purpose = fields.Char(string='Purpose')
    issue_date = fields.Datetime(string='Issue Date & Time', default=fields.Datetime.now, required=True)
    expected_return_date = fields.Date(string='Expected Return Date')
    return_date = fields.Datetime(string='Returned Date & Time')
    state = fields.Selection([
        ('issued', 'Issued'),
        ('returned', 'Returned'),
    ], string='Status', default='issued', tracking=True)
    remarks = fields.Text(string='Remarks')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('hospital.mrd.file.issue') or 'MRD/001'
        return super().create(vals_list)

    def action_mark_returned(self):
        self.write({'state': 'returned', 'return_date': fields.Datetime.now()})


class HospitalMaintenanceBreakdown(models.Model):
    _name = 'hospital.maintenance.breakdown'
    _description = 'Hospital Maintenance Breakdown Register'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'reported_date desc, id desc'

    name = fields.Char(string='Breakdown Ref', required=True, copy=False, default='New', readonly=True)
    equipment_name = fields.Char(string='Equipment / Item / Facility', required=True)
    location = fields.Char(string='Location / Room / Ward')
    department_id = fields.Many2one('hospital.department', string='Department')
    reported_by_id = fields.Many2one('hr.employee', string='Reported By', default=lambda s: s.env.user.employee_id)
    reported_date = fields.Datetime(string='Reported Date & Time', default=fields.Datetime.now, required=True)
    priority = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High / Urgent'),
    ], string='Priority', default='medium', tracking=True)
    issue_description = fields.Text(string='Breakdown / Issue Description', required=True)
    assigned_to_id = fields.Many2one('hr.employee', string='Assigned Maintenance Staff')
    action_taken = fields.Text(string='Action Taken / Resolution')
    resolved_date = fields.Datetime(string='Resolved Date & Time')
    state = fields.Selection([
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
    ], string='Status', default='open', tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('hospital.maintenance.breakdown') or 'BRK/001'
        return super().create(vals_list)

    def action_start_work(self):
        self.write({'state': 'in_progress'})

    def action_resolve(self):
        self.write({'state': 'resolved', 'resolved_date': fields.Datetime.now()})


class HospitalMaintenanceStock(models.Model):
    _name = 'hospital.maintenance.stock'
    _description = 'Maintenance Stock Register'
    _order = 'name asc'

    name = fields.Char(string='Item / Spare Name', required=True)
    category = fields.Char(string='Category', help='e.g. Electrical, Plumbing, Biomedical, Carpentry')
    uom = fields.Char(string='Unit', default='Nos')
    opening_qty = fields.Float(string='Opening Qty', default=0.0)
    received_qty = fields.Float(string='Received Qty', default=0.0)
    issued_qty = fields.Float(string='Issued Qty', default=0.0)
    balance_qty = fields.Float(string='Balance Qty', compute='_compute_balance_qty', store=True)
    last_updated = fields.Date(string='Last Updated', default=fields.Date.context_today)
    remarks = fields.Text(string='Remarks')

    @api.depends('opening_qty', 'received_qty', 'issued_qty')
    def _compute_balance_qty(self):
        for rec in self:
            rec.balance_qty = (rec.opening_qty or 0.0) + (rec.received_qty or 0.0) - (rec.issued_qty or 0.0)


class HospitalPreventiveMaintenance(models.Model):
    _name = 'hospital.preventive.maintenance'
    _description = 'Preventive Maintenance Schedule (NABH)'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'next_due_date asc, id desc'

    name = fields.Char(string='Equipment / System', required=True)
    location = fields.Char(string='Location / Department')
    frequency = fields.Selection([
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('half_yearly', 'Half-Yearly'),
        ('yearly', 'Yearly'),
    ], string='Frequency', default='quarterly', required=True)
    last_service_date = fields.Date(string='Last Service Date')
    next_due_date = fields.Date(string='Next Due Date', required=True)
    responsible_id = fields.Many2one('hr.employee', string='Responsible Staff / Vendor')
    state = fields.Selection([
        ('scheduled', 'Scheduled'),
        ('done', 'Completed'),
        ('overdue', 'Overdue'),
    ], string='Status', default='scheduled', tracking=True)
    notes = fields.Text(string='Checklist / Notes')

    def action_mark_done(self):
        self.write({'state': 'done', 'last_service_date': fields.Date.context_today(self)})
