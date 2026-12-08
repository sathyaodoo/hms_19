from odoo import Command, fields, models

TOPICS = [
    ('diagnosis', 'Diagnosis & Condition of the patient'),
    ('care_plan', 'Care Plan'),
    ('outcome', 'Desired outcome'),
    ('medicine', 'Medicine Details & Precautions (if any)'),
    ('procedure', 'Procedure Details & Precautions (if any)'),
    ('activities', 'Precautions in activities'),
    ('modifications', 'Modifications in any/All of the above'),
    ('diet_advice', 'Diet advice'),
    ('diet_precautions', 'Diet Precautions'),
    ('fall_prevention', 'Fall Prevention precautions'),
    ('physio', 'Physio / Yoga education'),
    ('others', 'Others'),
]
SECTIONS = [
    ('Doctor (Name & Sign)', ['diagnosis', 'care_plan', 'outcome', 'medicine',
                              'procedure', 'activities', 'modifications'], 4),
    ('Doctor/ Dietition (Name & Sign)', ['diet_advice', 'diet_precautions'], 0),
    ('Nurses (Name & Sign)', ['fall_prevention'], 3),
    ('Physio/Yoga therapist (Name & Sign)', ['physio'], 4),
    ('Others if any', ['others'], 2),
]


class PatientEducation(models.Model):
    _name = 'santhigiri.patient.education'
    _description = 'Patient & Family Education Record'
    _inherit = ['santhigiri.case.sheet.mixin']
    _order = 'id desc'
    _sequence_code = 'santhigiri.patient.education'

    department_id = fields.Many2one(related='inpatient_id.department_id',
                                    string='Dept./Unit')
    date = fields.Date(string='Date', default=fields.Date.context_today)
    line_ids = fields.One2many(
        'santhigiri.patient.education.line', 'education_id',
        string='Education Given',
        default=lambda self: [Command.create({'topic': key})
                              for key, _label in TOPICS])

    def _get_print_sections(self):
        self.ensure_one()
        sections = []
        for title, topics, extra in SECTIONS:
            lines = self.line_ids.filtered(lambda l: l.topic in topics)
            fixed = [(label, lines.filtered(lambda l: l.topic == key)[:1])
                     for key, label in TOPICS
                     if key in topics and key not in ('physio', 'others')]
            used = sum((rec for _label, rec in fixed), lines.browse())
            rows = fixed + [('', l) for l in lines - used]
            rows += [('', False)] * max(0, extra - len(lines - used))
            staff = ', '.join(lines.filtered('information').staff_id.mapped('name'))
            sections.append({'title': title, 'staff': staff, 'rows': rows})
        return sections


class PatientEducationLine(models.Model):
    _name = 'santhigiri.patient.education.line'
    _description = 'Patient & Family Education'
    _order = 'id'

    education_id = fields.Many2one('santhigiri.patient.education',
                                   required=True, ondelete='cascade',
                                   index=True)
    topic = fields.Selection(TOPICS, string='Education Need', required=True)
    date = fields.Date(string='Date')
    information = fields.Text(string='Information Given')
    response = fields.Selection([
        ('agreed', 'Understand & Agreed'),
        ('unable', 'Unable to learn'),
        ('not_agreed', 'Understand & Not agreed'),
    ], string='Response')
    signed_by = fields.Char(string='Patient / Bystander (Relation)',
                            help='e.g. Mary (Wife)')
    staff_id = fields.Many2one('res.users', string='Given by',
                               default=lambda self: self.env.user)
