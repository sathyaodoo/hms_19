# -*- coding: utf-8 -*-
"""Hospital infection control registers (not patient forms).

* Infection Control - Daily Observation & CAPA Sheet  (SAMC/IC/1)
* Daily Hospital Infection Checklist - Kitchen        (SAMC/IC/5)
"""
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

KITCHEN_CHECKS = [
    ('general_cleanliness', 'General Cleanliness'),
    ('caps_gloves', 'Use of Caps, Gloves..etc'),
    ('handwash', 'Proper Handwash'),
    ('utensils_cleaning', 'Cleaning of Utensils'),
    ('serving_hygiene', 'Hygiene of serving personnel'),
    ('fridge', 'Fridge inspection'),
    ('cooking_area', 'Hygiene of cooking area'),
    ('floors', 'Hygiene of Floors'),
    ('raw_storage', 'Storage of Raw materials'),
    ('expiry_check', 'Expiry check of Packed food'),
    ('veg_storage', 'Storage of Vegetables'),
    ('veg_washing', 'Washing of vegetables'),
    ('bmw_segregation', 'Proper segregation of BMW'),
]


class InfectionCapa(models.Model):
    _name = 'santhigiri.infection.capa'
    _description = 'Infection Control - Daily Observation & CAPA'
    _inherit = ['mail.thread', 'mail.activity.mixin',
                'santhigiri.print.logo.mixin']
    _order = 'date desc, id desc'

    name = fields.Char(string='Reference', required=True, copy=False,
                       readonly=True, default=lambda self: _('New'))
    form_no = fields.Char(string='Form No', default='SAMC/IC/1',
                          readonly=True)
    date = fields.Date(string='Date', required=True,
                       default=fields.Date.context_today, tracking=True)
    company_id = fields.Many2one('res.company', default=lambda self:
                                 self.env.company, readonly=True)
    line_ids = fields.One2many('santhigiri.infection.capa.line', 'capa_id',
                               string='Observations', copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'santhigiri.infection.capa') or _('New')
        return super().create(vals_list)

    def _get_print_pages(self):
        """All observations of the selected days as one register."""
        lines = self.mapped('line_ids').sorted(
            lambda l: (l.capa_id.date, l.capa_id.id, l.id))
        rows = list(lines)
        pages = [rows[i:i + 12] for i in range(0, len(rows), 12)] or [[]]
        return [page + [False] * (12 - len(page)) for page in pages]


class InfectionCapaLine(models.Model):
    _name = 'santhigiri.infection.capa.line'
    _description = 'Infection Control Observation'
    _order = 'id'

    capa_id = fields.Many2one('santhigiri.infection.capa', required=True,
                              ondelete='cascade', index=True)
    area = fields.Char(string='Area')
    observation = fields.Text(string='Observation / Incident Details',
                              required=True)
    suggestion = fields.Text(string='Suggestions from HIC Team')
    responsible_id = fields.Many2one('hr.employee',
                                     string='Responsible Person')
    implemented_by_id = fields.Many2one(
        'res.users', string='CAPA implemented by', readonly=True)
    implemented_at = fields.Datetime(string='Implemented on', readonly=True)
    verified_by_id = fields.Many2one(
        'res.users', string='CAPA verified by (ICN)', readonly=True)
    verified_at = fields.Datetime(string='Verified on', readonly=True)

    def action_mark_implemented(self):
        self.write({'implemented_by_id': self.env.user.id,
                    'implemented_at': fields.Datetime.now()})

    def action_mark_verified(self):
        for line in self:
            if not line.implemented_by_id:
                raise ValidationError(_(
                    'Mark the CAPA as implemented before verifying it.'))
        self.write({'verified_by_id': self.env.user.id,
                    'verified_at': fields.Datetime.now()})


class KitchenChecklist(models.Model):
    _name = 'santhigiri.kitchen.checklist'
    _description = 'Daily Hospital Infection Checklist - Kitchen'
    _inherit = ['mail.thread', 'mail.activity.mixin',
                'santhigiri.print.logo.mixin']
    _order = 'date desc, id desc'
    _rec_name = 'date'

    form_no = fields.Char(string='Form No', default='SAMC/IC/5',
                          readonly=True)
    date = fields.Date(string='Date', required=True,
                       default=fields.Date.context_today, tracking=True)
    company_id = fields.Many2one('res.company', default=lambda self:
                                 self.env.company, readonly=True)

    general_cleanliness = fields.Selection('_selection_yes_no', string=KITCHEN_CHECKS[0][1])
    caps_gloves = fields.Selection('_selection_yes_no', string=KITCHEN_CHECKS[1][1])
    handwash = fields.Selection('_selection_yes_no', string=KITCHEN_CHECKS[2][1])
    utensils_cleaning = fields.Selection('_selection_yes_no', string=KITCHEN_CHECKS[3][1])
    serving_hygiene = fields.Selection('_selection_yes_no', string=KITCHEN_CHECKS[4][1])
    fridge = fields.Selection('_selection_yes_no', string=KITCHEN_CHECKS[5][1])
    cooking_area = fields.Selection('_selection_yes_no', string=KITCHEN_CHECKS[6][1])
    floors = fields.Selection('_selection_yes_no', string=KITCHEN_CHECKS[7][1])
    raw_storage = fields.Selection('_selection_yes_no', string=KITCHEN_CHECKS[8][1])
    expiry_check = fields.Selection('_selection_yes_no', string=KITCHEN_CHECKS[9][1])
    veg_storage = fields.Selection('_selection_yes_no', string=KITCHEN_CHECKS[10][1])
    veg_washing = fields.Selection('_selection_yes_no', string=KITCHEN_CHECKS[11][1])
    bmw_segregation = fields.Selection('_selection_yes_no', string=KITCHEN_CHECKS[12][1])
    remarks = fields.Text(string='Remarks')

    checked_by_id = fields.Many2one('res.users', string='Checked by',
                                    default=lambda self: self.env.user,
                                    readonly=True)
    verified_by_id = fields.Many2one('res.users', string='Verified by',
                                     readonly=True)
    verified_at = fields.Datetime(string='Verified on', readonly=True)

    @api.constrains('date', 'company_id')
    def _check_one_per_day(self):
        for rec in self:
            if self.search_count([('id', '!=', rec.id),
                                  ('date', '=', rec.date),
                                  ('company_id', '=', rec.company_id.id)],
                                 limit=1):
                raise ValidationError(_(
                    'A kitchen checklist already exists for %s.', rec.date))

    def action_verify(self):
        self.write({'verified_by_id': self.env.user.id,
                    'verified_at': fields.Datetime.now()})

    @api.model
    def _get_print_columns(self):
        return KITCHEN_CHECKS

    def _get_print_pages(self):
        """15 days (columns) per page, like the paper register."""
        days = list(self.sorted('date'))
        pages = [days[i:i + 15] for i in range(0, len(days), 15)] or [[]]
        return [page + [False] * (15 - len(page)) for page in pages]
