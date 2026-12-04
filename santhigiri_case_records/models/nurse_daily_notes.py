# -*- coding: utf-8 -*-
"""Nurses Daily Notes - Form No: SAMC/NS/3.

One sheet per IP admission; nurses add a note per shift
(Date, Time, Morning / Evening, Nurses notes, Name & Signature).
"""
from odoo import fields, models

SHIFTS = [('morning', 'Morning'), ('evening', 'Evening'), ('night', 'Night')]
BLOCKS_PER_PAGE = 6  # paper: 2 columns x 3 days


class NurseDailyNotes(models.Model):
    _name = 'santhigiri.nurse.notes'
    _description = 'Nurses Daily Notes'
    _inherit = ['santhigiri.case.sheet.mixin']
    _order = 'id desc'
    _sequence_code = 'santhigiri.nurse.notes'
    _form_no = 'SAMC/NS/3'

    line_ids = fields.One2many('santhigiri.nurse.notes.line', 'notes_id',
                               string='Nurses Notes', copy=False)

    def _get_print_pages(self):
        """Pages of 6 day-blocks; each block = date + Morning/Evening/Night."""
        self.ensure_one()
        days = {}
        for line in self.line_ids.sorted(lambda l: (l.date, l.time, l.id)):
            day = days.setdefault(line.date, {key: [] for key, _l in SHIFTS})
            day[line.shift].append(line)
        blocks = []
        for date in sorted(days):
            rows = []
            for key, label in SHIFTS:
                lines = days[date][key]
                rows.append({
                    'label': label,
                    'notes': [(self._fmt_float_time(l.time), l.note or '')
                              for l in lines],
                    'sign': ', '.join(dict.fromkeys(
                        l.signed_by_id.name for l in lines if l.signed_by_id)),
                })
            blocks.append({'date': date.strftime('%d/%m/%Y'), 'rows': rows})
        empty = {'date': '', 'rows': [{'label': label, 'notes': [], 'sign': ''}
                                      for _k, label in SHIFTS]}
        pages = [blocks[i:i + BLOCKS_PER_PAGE]
                 for i in range(0, len(blocks), BLOCKS_PER_PAGE)] or [[]]
        for page in pages:
            page.extend([empty] * (BLOCKS_PER_PAGE - len(page)))
        # paper order: left column top-to-bottom, then right column
        return [{'left': page[:3], 'right': page[3:]} for page in pages]


class NurseDailyNotesLine(models.Model):
    _name = 'santhigiri.nurse.notes.line'
    _description = 'Nurses Daily Notes Line'
    _order = 'date, time, id'

    notes_id = fields.Many2one('santhigiri.nurse.notes', required=True,
                               ondelete='cascade', index=True)
    date = fields.Date(string='Date', required=True,
                       default=fields.Date.context_today)
    time = fields.Float(string='Time',
                        default=lambda self: self._default_time())
    shift = fields.Selection(SHIFTS, string='Shift', required=True,
                             default=lambda self: self._default_shift())
    note = fields.Text(string='Nurses notes', required=True)
    signed_by_id = fields.Many2one('res.users', string='Name & Signature',
                                   default=lambda self: self.env.user,
                                   readonly=True)

    def _local_now(self):
        return fields.Datetime.context_timestamp(self, fields.Datetime.now())

    def _default_time(self):
        now = self._local_now()
        return now.hour + now.minute / 60.0

    def _default_shift(self):
        hour = self._local_now().hour
        if 6 <= hour < 14:
            return 'morning'
        return 'evening' if 14 <= hour < 20 else 'night'
