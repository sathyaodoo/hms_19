from odoo import _, api, fields, models


class AdmissionConsent(models.Model):
    _name = 'santhigiri.admission.consent'
    _description = 'Consent for Admission'
    _inherit = ['santhigiri.case.sheet.mixin']
    _order = 'id desc'
    _sequence_code = 'santhigiri.admission.consent'

    consenting_person = fields.Char(
        string='Consenting Person', help='Fill only if the patient is a minor '
        'or cannot sign; otherwise the patient consents.')
    relationship = fields.Char(string='Relationship with Patient')
    consent_general_care_investigations = fields.Boolean(
        string='1. Care, investigations & medicines', default=True)
    consent_assistants_staff = fields.Boolean(
        string='2. Assistance of other doctors & staff', default=True)
    consent_tissue_disposal = fields.Boolean(
        string='3. Disposal of tissues / body parts', default=True)
    consent_publication_education = fields.Boolean(
        string='4. Publication for education (identity hidden)', default=True)
    consent_hospital_transfer = fields.Boolean(
        string='5. Transfer to another hospital if essential', default=True)
    consent_disclosure_history = fields.Boolean(
        string='6. Informed Doctor of previous illnesses, allergies & history', default=True)
    consent_hospital_rules = fields.Boolean(
        string='7. Understood & agree to abide by Hospital rules & regulations', default=True)
    consent_explained_understood = fields.Boolean(
        string='8. Explained in known language & signing by free will', default=True)
    signer_1_name = fields.Char(string='Patient / Representative Name')
    signer_1_signature = fields.Binary(string='Patient / Representative Signature', attachment=True)
    signer_1_at = fields.Datetime(string='Patient Signed Date & Time',
                                  default=fields.Datetime.now)
    signer_2_id = fields.Many2one('res.users', string='Admission Staff',
                                  default=lambda self: self.env.user)
    signer_2_signature = fields.Binary(string='Admission Staff Signature', attachment=True)
    signer_2_at = fields.Datetime(string='Staff Signed Date & Time',
                                  default=fields.Datetime.now)


class PanchakarmaConsent(models.Model):
    _name = 'santhigiri.panchakarma.consent'
    _description = 'Informed Consent for Panchakarma / Parasurgical Procedures'
    _inherit = ['santhigiri.case.sheet.mixin']
    _order = 'id desc'
    _sequence_code = 'santhigiri.panchakarma.consent'
    _form_no = 'SAMC/CS/9'

    consent_at = fields.Datetime(string='Date & Time', required=True,
                                 default=fields.Datetime.now)
    physician_id = fields.Many2one('hr.employee', string='Treating Physician',
                                   domain=[('doctor', '=', True)])
    point_1 = fields.Boolean(string='Condition & procedures explained')
    point_2 = fields.Boolean(string='Risks, benefits & extension explained')
    point_3 = fields.Boolean(string='Alternatives explained')
    point_4 = fields.Boolean(string='Risks of treatment / no treatment')
    point_5 = fields.Boolean(string='No guarantee of results')
    point_6 = fields.Boolean(string='Disposal / use of body parts')
    point_7 = fields.Boolean(string='Presence of students')
    point_8 = fields.Boolean(string='Photo / video for education')
    point_9 = fields.Boolean(string='Blood test incl. HIV')
    attachment_sheets = fields.Char(string='Attachment Sheets', default='N.A')
    guardian_name = fields.Char(
        string='Signed by (Patient / Guardian)',
        help='Leave empty when the patient signs.')
    line_ids = fields.One2many('santhigiri.panchakarma.consent.line',
                               'consent_id', string='Procedures')


class PanchakarmaConsentLine(models.Model):
    _name = 'santhigiri.panchakarma.consent.line'
    _description = 'Consented Procedure'
    _order = 'id'

    consent_id = fields.Many2one('santhigiri.panchakarma.consent',
                                 required=True, ondelete='cascade', index=True)
    procedure_id = fields.Many2one('product.template', string='Procedure',
                                   required=True,
                                   domain=[('is_procedure', '=', True)])
    duration = fields.Char(string='Duration', help='e.g. 7 days')


class GeneralConsent(models.Model):
    _name = 'santhigiri.general.consent'
    _description = 'General Consent'
    _inherit = ['mail.thread', 'santhigiri.print.logo.mixin']
    _order = 'id desc'

    name = fields.Char(string='Reference', required=True, copy=False,
                       readonly=True, default=lambda self: _('New'))
    form_no = fields.Char(string='Form No', default='SAMC/CS/8', readonly=True)
    patient_id = fields.Many2one(
        'res.partner', string="Patient's Name", required=True, tracking=True,
        domain=[('patient_seq', 'not in', ['New', 'Employee', 'User'])])
    age = fields.Integer(related='patient_id.age', string='Age')
    gender = fields.Selection(related='patient_id.gender', string='Sex')
    address = fields.Char(string='Address', compute='_compute_address')
    zip = fields.Char(related='patient_id.zip', string='Pin code')
    consent_at = fields.Datetime(string='Date & Time', required=True,
                                 default=fields.Datetime.now)
    doctor_id = fields.Many2one('hr.employee', string="Doctor's Name",
                                domain=[('doctor', '=', True)])
    consent_treatment = fields.Boolean(
        string='1. Consultation, examination & treatment', default=True)
    consent_rules = fields.Boolean(
        string='2. Follow hospital rules & regulations', default=True)
    consent_no_damage = fields.Boolean(
        string='3. No damage to resources, pay compensation', default=True)
    consent_no_narcotics = fields.Boolean(
        string='4. No narcotics, alcohol, tobacco or misbehaviour', default=True)
    consent_pay_bill = fields.Boolean(string='5. Agree to pay the bill', default=True)
    patient_signature = fields.Binary(string='Signature of the Patient')
    witness_name = fields.Char(string='Witness / Relative')
    witness_signature = fields.Binary(string='Signature of the Witness')
    translator_name = fields.Char(string='Translator')
    translator_signature = fields.Binary(string='Signature of the Translator')
    translator_at = fields.Datetime(string='Translated on')

    @api.depends('patient_id')
    def _compute_address(self):
        for rec in self:
            p = rec.patient_id
            rec.address = ', '.join(
                x for x in (p.street, p.street2, p.city, p.state_id.name) if x)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'santhigiri.general.consent') or _('New')
        return super().create(vals_list)
