# -*- coding: utf-8 -*-
"""Nurses Daily Record - Form No: SAMC/NS/4.

One record per IP admission per day. Rows are the activities from the
sheet (drop down), columns are Morning and Evening.
"""
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

ACTIVITIES = [
    ('handover', 'Handover'),
    ('condition_change',
     'Change of condition / Financial counseling (if any)'),
    ('bed_making', 'Bed making & Unit cleaning'),
    ('medication', 'Medication'),
    ('diet', 'Diet'),
    ('vital_signs', 'Vital Signs'),
    ('pain', 'Pain Assessment / Reassessment'),
    ('bath', 'Bath'),
    ('catheter', 'Catheter care'),
    ('mouth', 'Mouth care'),
    ('other_care', 'Any other care'),
    ('doctor_rounds', 'Rounds with Doctor'),
    ('procedure', 'Nurses Procedures'),
    ('lab_sent', 'Lab Investigations - Sent'),
    ('lab_received', 'Lab Investigations - Received'),
    ('radio_sent',
     'Radiological investigations (X-ray / USG / CT / MRI) - Sent'),
    ('radio_received',
     'Radiological investigations (X-ray / USG / CT / MRI) - Received'),
]
# The paper keeps two rows for doctor rounds.
DEFAULT_ROWS = [key for key, _label in ACTIVITIES[:12]] + ['doctor_rounds'] \
    + [key for key, _label in ACTIVITIES[12:]]


class NurseDailyRecord(models.Model):
    _name = 'santhigiri.nurse.daily.record'
    _description = 'Nurses Daily Record'
    _inherit = ['santhigiri.case.sheet.mixin']
    _order = 'date desc, id desc'
    _sequence_code = 'santhigiri.nurse.daily.record'
    _form_no = 'SAMC/NS/4'

    date = fields.Date(string='Date', required=True,
                       default=fields.Date.context_today, tracking=True)
    morning_datetime = fields.Datetime(string='Morning - Date & Time')
    morning_signed_by_id = fields.Many2one(
        'res.users', string='Morning - Nurse')
    evening_datetime = fields.Datetime(string='Evening - Date & Time')
    evening_signed_by_id = fields.Many2one(
        'res.users', string='Evening - Nurse')
    line_ids = fields.One2many(
        'santhigiri.nurse.daily.record.line', 'record_id',
        string='Daily Activities', copy=False,
        default=lambda self: [(0, 0, {'activity': key, 'sequence': i})
                              for i, key in enumerate(DEFAULT_ROWS, start=1)])

    @api.constrains('inpatient_id', 'date')
    def _check_one_per_day(self):
        for rec in self:
            if self.search_count([('id', '!=', rec.id),
                                  ('inpatient_id', '=', rec.inpatient_id.id),
                                  ('date', '=', rec.date)], limit=1):
                raise ValidationError(_(
                    'A Nurses Daily Record already exists for %(ip)s on '
                    '%(date)s.', ip=rec.inpatient_id.display_name,
                    date=rec.date))

    @api.onchange('morning_datetime')
    def _onchange_morning_datetime(self):
        if self.morning_datetime and not self.morning_signed_by_id:
            self.morning_signed_by_id = self.env.user

    @api.onchange('evening_datetime')
    def _onchange_evening_datetime(self):
        if self.evening_datetime and not self.evening_signed_by_id:
            self.evening_signed_by_id = self.env.user

    def _get_print_grid(self):
        """Rows exactly as on the paper (Form SAMC/NS/4).

        Called on an empty recordset it returns the blank grid (used for
        the right-hand day when only one day is printed).
        """
        if self:
            self.ensure_one()
        by_act = {}
        for line in self.line_ids:
            by_act.setdefault(line.activity, []).append(line)

        def cell(lines, shift):
            return '\n'.join(l[shift] for l in lines if l[shift])

        def simple(key, label):
            lines = by_act.get(key, [])
            return {'kind': 'simple', 'label': label,
                    'morning': cell(lines, 'morning'),
                    'evening': cell(lines, 'evening')}

        rows = [simple(k, label) for k, label in ACTIVITIES[:11]]
        rows.append({'kind': 'head', 'label': 'Rounds with Doctor'})
        rounds = by_act.get('doctor_rounds', [])
        for i in range(max(2, len(rounds))):
            line = rounds[i] if i < len(rounds) else False
            rows.append({'kind': 'numbered', 'label': '%d.' % (i + 1),
                         'doctor': line.doctor_id.name if line and line.doctor_id else '',
                         'morning': line.morning or '' if line else '',
                         'evening': line.evening or '' if line else ''})
        procs = by_act.get('procedure', [])
        rows.append({'kind': 'procedure', 'label': 'Nurses Procedures',
                     'items': [(l.description or '') for l in procs],
                     'count': max(2, len(procs)),
                     'morning': cell(procs, 'morning'),
                     'evening': cell(procs, 'evening')})
        rows += [simple('lab_sent', 'Lab Investigations - Sent'),
                 simple('lab_received', 'Lab Investigations - Received')]
        for key, word in (('radio_sent', 'sent'), ('radio_received', 'Received')):
            lines = by_act.get(key, [])
            row = simple(key, 'Radiological investigations')
            row.update(kind='radio', word=word, boxes=[
                (name, any(l[name] for l in lines))
                for name in ('xray', 'usg', 'ct', 'mri')])
            rows.append(row)
        return rows

    def _get_print_pages(self):
        """Two days side by side per landscape page, per IP admission."""
        pages = []
        for ip in self.mapped('inpatient_id'):
            recs = self.filtered(lambda r: r.inpatient_id == ip).sorted(
                lambda r: (r.date, r.id))
            for i in range(0, len(recs), 2):
                pages.append(recs[i:i + 2])
        return pages

    def action_sign_morning(self):
        self.write({'morning_datetime': fields.Datetime.now(),
                    'morning_signed_by_id': self.env.user.id})

    def action_sign_evening(self):
        self.write({'evening_datetime': fields.Datetime.now(),
                    'evening_signed_by_id': self.env.user.id})


class NurseDailyRecordLine(models.Model):
    _name = 'santhigiri.nurse.daily.record.line'
    _description = 'Nurses Daily Record Activity'
    _order = 'sequence, id'

    record_id = fields.Many2one('santhigiri.nurse.daily.record',
                                required=True, ondelete='cascade',
                                index=True)
    sequence = fields.Integer(default=100)
    activity = fields.Selection(ACTIVITIES, string='Activity', required=True)
    doctor_id = fields.Many2one(
        'hr.employee', string='Doctor',
        help='For "Rounds with Doctor": the doctor who took the round.')
    description = fields.Char(
        string='Details', help='For "Nurses Procedures": the procedure done.')
    morning_done = fields.Boolean(string='Morning (✓)')
    morning = fields.Text(string='Morning Notes')
    evening_done = fields.Boolean(string='Evening (✓)')
    evening = fields.Text(string='Evening Notes')
    xray = fields.Boolean(string='X-ray')
    usg = fields.Boolean(string='USG')
    ct = fields.Boolean(string='CT')
    mri = fields.Boolean(string='MRI')
