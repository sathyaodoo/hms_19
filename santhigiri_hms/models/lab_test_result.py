# -*- coding: utf-8 -*-
"""
lab.test.result + patient.lab.test extensions.
"""
import requests
from odoo import api, fields, models


class LabTestResult(models.Model):
    _inherit = 'lab.test.result'

    is_abnormal = fields.Boolean(
        string='Abnormal',
        compute='_compute_is_abnormal',
        store=True,
    )

    @api.depends('result', 'normal')
    def _compute_is_abnormal(self):
        for rec in self:
            rec.is_abnormal = False
            if not rec.result or not rec.normal:
                continue
            result_val = rec.result.strip().lower()
            normal_val = rec.normal.strip().lower()
            if 'negative' in normal_val and 'positive' in result_val:
                rec.is_abnormal = True
                continue
            if 'positive' in normal_val and 'negative' in result_val:
                rec.is_abnormal = True
                continue
            try:
                r = float(rec.result.replace(',', '.'))
                matched = False
                for sep in ['–', '-', ' to ', ' - ']:
                    if sep in rec.normal:
                        parts = rec.normal.split(sep)
                        lo = float(parts[0].strip())
                        hi = float(parts[1].strip())
                        if not (lo <= r <= hi):
                            rec.is_abnormal = True
                        matched = True
                        break
                if not matched and rec.normal.strip().startswith('<'):
                    threshold = float(rec.normal.replace('<', '').strip())
                    if r >= threshold:
                        rec.is_abnormal = True
                    matched = True
                elif not matched and rec.normal.strip().startswith('>'):
                    threshold = float(rec.normal.replace('>', '').strip())
                    if r <= threshold:
                        rec.is_abnormal = True
                    matched = True
                if not matched:
                    normal_num = float(rec.normal.replace(',', '.').strip())
                    if r != normal_num:
                        rec.is_abnormal = True
            except (ValueError, AttributeError):
                pass

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for rec in records:
            if rec.is_abnormal:
                rec._notify_doctor_abnormal()
        return records

    def write(self, vals):
        """Only notify the doctor when a result NEWLY becomes
        abnormal — i.e. it was normal (or unset) before this write and
        is abnormal after. Without this check, every subsequent edit
        to an already-abnormal result (even a typo fix that doesn't
        change whether it's abnormal) re-posted the same alert to the
        patient's chatter, creating duplicate noise."""
        was_abnormal = {}
        if 'result' in vals or 'normal' in vals:
            was_abnormal = {rec.id: rec.is_abnormal for rec in self}
        res = super().write(vals)
        if 'result' in vals or 'normal' in vals:
            for rec in self:
                if rec.is_abnormal and not was_abnormal.get(rec.id):
                    rec._notify_doctor_abnormal()
        return res

    def _notify_doctor_abnormal(self):
        """Alert doctor via patient record chatter (res.partner has mail.thread)."""
        # lab.test.result links to patient.lab.test via parent_id field
        lab_test = self.parent_id
        if not lab_test:
            return

        # Find doctor — patient.lab.test.test_id → lab.test.LINE → doctor_id
        doctor = None
        if lab_test.test_id and lab_test.test_id.doctor_id:
            doctor = lab_test.test_id.doctor_id
        elif (lab_test.inpatient_id
              and lab_test.inpatient_id.attending_doctor_id):
            doctor = lab_test.inpatient_id.attending_doctor_id

        from markupsafe import Markup
        test_name = self.test_id.name if self.test_id else 'Unknown'
        patient_name = lab_test.patient_id.name if lab_test.patient_id else ''

        body = Markup(
            '<p><b>⚠ ABNORMAL RESULT ALERT</b></p>'
            '<p>Test: <b>{test}</b><br/>'
            'Patient: <b>{patient}</b><br/>'
            'Result: <b>{result}</b> — Normal Range: {normal}</p>'
        ).format(
            test=test_name,
            patient=patient_name,
            result=self.result or '',
            normal=self.normal or '',
        )

        partner_ids = []
        if doctor and doctor.user_id and doctor.user_id.partner_id:
            partner_ids.append(doctor.user_id.partner_id.id)

        # Post on patient record with Markup body (renders HTML properly)
        if lab_test.patient_id:
            lab_test.patient_id.sudo().message_post(
                body=body,
                partner_ids=partner_ids,
                message_type='comment',
                subtype_xmlid='mail.mt_comment',
                subject=f'⚠ Abnormal Lab Result — {patient_name}',
                author_id=self.env.user.partner_id.id,
            )


class PatientLabTest(models.Model):
    _inherit = 'patient.lab.test'

    patient_id = fields.Many2one(
        'res.partner',
        string='Patient',
        required=False,
        domain=[('patient_seq', 'not in', ['New', 'Employee', 'User'])],
    )
    uhid_search = fields.Char(
        string='Search by UHID',
        help='Enter patient UHID to auto-fetch patient details and pending OP/IP lab orders.',
    )
    is_walkin = fields.Boolean(string='Walk-in Lab Patient', default=False)
    walkin_patient_name = fields.Char(string='Walk-in Patient Name')
    walkin_referred_doctor = fields.Char(string='Referred Doctor')
    walkin_phone = fields.Char(string='Walk-in Phone')
    walkin_test_ids = fields.Many2many(
        'lab.test',
        'patient_lab_walkin_test_rel',
        'patient_lab_id', 'test_id',
        string='Lab Tests Preferred',
    )
    is_radiology = fields.Boolean(string='Radiological Investigation', default=False)
    radiology_modality = fields.Selection([
        ('xray', 'X-Ray'),
        ('usg', 'USG'),
        ('ecg', 'ECG'),
        ('mri', 'MRI'),
        ('ct', 'CT'),
        ('other', 'Other'),
    ], string='Modality')
    radiology_test_ids = fields.Many2many(
        'lab.test',
        'patient_lab_radiology_test_rel',
        'patient_lab_id', 'test_id',
        string='Radiological Tests',
        domain=[('is_radiology', '=', True)],
    )
    radiology_findings = fields.Text(string='Radiology Findings / Impression')
    radiology_report_file = fields.Binary(string='Upload Scan / Report', attachment=True)
    radiology_report_filename = fields.Char(string='Report Filename')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('test_id'):
                line = self.env['lab.test.line'].browse(vals['test_id'])
                if line.exists():
                    rad_tests = line.test_ids.filtered('is_radiology')
                    if (line.is_radiology or rad_tests) and not vals.get('is_radiology'):
                        vals['is_radiology'] = True
                    if not vals.get('radiology_modality'):
                        vals['radiology_modality'] = line.radiology_modality or (rad_tests[:1].radiology_modality if rad_tests else False)
                    if rad_tests and not vals.get('radiology_test_ids'):
                        vals['radiology_test_ids'] = [(6, 0, rad_tests.ids)]
                    if line.clinical_notes and not vals.get('clinical_notes'):
                        vals['clinical_notes'] = line.clinical_notes
                    if line.priority and not vals.get('priority'):
                        vals['priority'] = line.priority
            elif not vals.get('test_id'):
                selected_tests = vals.get('radiology_test_ids') or vals.get('walkin_test_ids')
                if selected_tests:
                    line_vals = {
                        'patient_id': vals.get('patient_id') or False,
                        'patient_type': 'walkin' if vals.get('is_walkin') else 'outpatient',
                        'date': vals.get('date') or fields.Date.today(),
                        'test_ids': selected_tests,
                        'is_radiology': bool(vals.get('is_radiology')),
                        'radiology_modality': vals.get('radiology_modality') or False,
                        'clinical_notes': vals.get('clinical_notes') or '',
                        'state': 'created',
                    }
                    line = self.env['lab.test.line'].create(line_vals)
                    vals['test_id'] = line.id
        return super().create(vals_list)

    @api.constrains('patient_id', 'is_walkin', 'walkin_patient_name')
    def _check_patient_or_walkin(self):
        from odoo.exceptions import ValidationError
        for rec in self:
            if not rec.is_walkin and not rec.patient_id:
                raise ValidationError('Please select a Patient or enable Walk-in Lab Patient.')
            if rec.is_walkin and not rec.walkin_patient_name and not rec.patient_id:
                raise ValidationError('Please enter Walk-in Patient Name.')

    @api.onchange('uhid_search')
    def _onchange_uhid_search(self):
        for rec in self:
            if rec.uhid_search:
                uhid = rec.uhid_search.strip()
                partner = self.env['res.partner'].search([
                    '|', ('uhid_no', '=ilike', uhid), ('patient_seq', '=ilike', uhid),
                ], limit=1)
                if partner:
                    rec.patient_id = partner.id
                    rec.is_walkin = False

    @api.onchange('patient_id')
    def _onchange_patient_auto_fetch_order(self):
        for rec in self:
            if rec.patient_id and not rec.test_id:
                pending_line = self.env['lab.test.line'].search([
                    ('patient_id', '=', rec.patient_id.id),
                    ('state', '!=', 'created'),
                ], order='date desc, id desc', limit=1)
                if not pending_line:
                    pending_line = self.env['lab.test.line'].search([
                        ('patient_id', '=', rec.patient_id.id),
                    ], order='date desc, id desc', limit=1)
                if pending_line:
                    rec.test_id = pending_line.id
                    if pending_line.clinical_notes and not rec.clinical_notes:
                        rec.clinical_notes = pending_line.clinical_notes
                    if pending_line.is_radiology:
                        rec.is_radiology = True
                        rec.radiology_modality = pending_line.radiology_modality

    priority = fields.Selection([
        ('routine', 'Routine'),
        ('urgent', 'Urgent'),
        ('stat', 'STAT (Immediate)'),
    ], string='Priority', default='routine')

    clinical_notes = fields.Text(string='Clinical Notes')

    is_external = fields.Boolean(string='External Lab', default=False)
    external_lab_name = fields.Char(string='External Lab Name')
    external_ref_no = fields.Char(string='External Reference No.')
    external_charge = fields.Monetary(
        string='External Lab Charge',
        currency_field='currency_id')
    currency_id = fields.Many2one(
        'res.currency',
        default=lambda s: s.env.company.currency_id)

    abnormal_count = fields.Integer(
        string='Abnormal Results',
        compute='_compute_abnormal_count',
        store=True)

    @api.depends('result_ids', 'result_ids.is_abnormal')
    def _compute_abnormal_count(self):
        for rec in self:
            rec.abnormal_count = len(rec.result_ids.filtered('is_abnormal'))

    def action_import_from_equipment(self):
        """Import results from lab equipment via HTTP API."""
        self.ensure_one()
        params = self.env['ir.config_parameter'].sudo()
        equipment_url = params.get_param(
            'santhigiri_hms.lab_equipment_url', '')
        api_key = params.get_param(
            'santhigiri_hms.lab_equipment_api_key', '')
        if not equipment_url:
            from odoo.exceptions import UserError
            raise UserError(
                'Lab equipment URL not configured. '
                'Go to Settings → Technical → System Parameters.')
        try:
            headers = {
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json',
            }
            response = requests.get(
                f'{equipment_url}/results/{self.id}',
                headers=headers,
                timeout=15,
            )
            response.raise_for_status()
            data = response.json()
            for item in data.get('results', []):
                result_line = self.result_ids.filtered(
                    lambda r: r.test_id.name == item.get('test_name'))
                if result_line:
                    result_line.write({
                        'result': str(item.get('value', '')),
                        'state': 'completed',
                    })
        except Exception as e:
            from odoo.exceptions import UserError
            raise UserError(
                f'Equipment import failed: {e}. Use manual entry as fallback.')

class LabTestLine(models.Model):
    """Extend lab.test.line to add priority and clinical notes (FRD §17.1)."""
    _inherit = 'lab.test.line'

    patient_type = fields.Selection(
        selection_add=[('walkin', 'Walk-in')],
        ondelete={'walkin': 'set default'},
        default='outpatient',
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('patient_type'):
                vals['patient_type'] = 'inpatient' if vals.get('ip_id') else 'outpatient'
            if not vals.get('patient_id'):
                if vals.get('op_id'):
                    op = self.env['hospital.outpatient'].browse(vals['op_id'])
                    if op.patient_id:
                        vals['patient_id'] = op.patient_id.id
                elif vals.get('ip_id'):
                    ip = self.env['hospital.inpatient'].browse(vals['ip_id'])
                    if ip.patient_id:
                        vals['patient_id'] = ip.patient_id.id
        return super().create(vals_list)

    is_radiology = fields.Boolean(string='Radiological Investigation', default=False)
    radiology_modality = fields.Selection([
        ('xray', 'X-Ray'),
        ('usg', 'USG'),
        ('ecg', 'ECG'),
        ('mri', 'MRI'),
        ('ct', 'CT'),
        ('other', 'Other'),
    ], string='Modality')

    priority = fields.Selection([
        ('routine', 'Routine'),
        ('urgent', 'Urgent'),
        ('stat', 'STAT (Immediate)'),
    ], string='Priority', default='routine',
       help='Routine: normal queue | Urgent: fast-track | STAT: immediate')

    clinical_notes = fields.Text(
        string='Clinical Notes',
        help="Doctor's notes for the lab technician",
    )
    impressions = fields.Char(
        string='Impressions',
        help='Lab impression or preliminary findings',
    )

class PatientLabTestInvoiceOverride(models.Model):
    """Override create_invoice to include external lab charges and fix empty-test counts."""
    _inherit = 'patient.lab.test'

    def _compute_invoice_count(self):
        for record in self:
            if not record.test_id or not record.test_id.name:
                record.invoice_count = 0
            else:
                record.invoice_count = self.env['account.move'].sudo().search_count([
                    '|',
                    ('ref', '=', record.test_id.name),
                    ('payment_reference', '=', record.test_id.name),
                ])

    def _compute_sale_count(self):
        for record in self:
            if not record.test_id or not record.test_id.name:
                record.sale_count = 0
            else:
                record.sale_count = self.env['sale.order'].sudo().search_count([
                    ('reference', '=', record.test_id.name),
                ])

    def action_create_invoice(self):
        """Override to add external lab charge to invoice."""
        # Call base invoice creation
        super().action_create_invoice()
        # Add external charge if present
        if self.external_charge and self.invoice_id:
            self.invoice_id.sudo().write({
                'invoice_line_ids': [(0, 0, {
                    'name': f'External Lab: {self.external_lab_name or "External"}'
                            f' (Ref: {self.external_ref_no or "-"})',
                    'quantity': 1,
                    'price_unit': self.external_charge,
                })]
            })