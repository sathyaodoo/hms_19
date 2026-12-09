# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class HospitalIPAssessment(models.Model):
    _name = 'hospital.ip.assessment'
    _description = 'Initial Assessment Sheet - IP'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'assessment_datetime desc'
    _rec_name = 'reference'

    reference = fields.Char(
        string='Reference',
        readonly=True,
        copy=False,
        default='New',
        tracking=True,
    )

    inpatient_id = fields.Many2one(
        'hospital.inpatient',
        string='IP Admission',
        required=True,
        ondelete='cascade',
        index=True,
        tracking=True,
    )

    medication_plan_ids = fields.One2many(
        related='inpatient_id.medication_plan_ids',
        string='Medication Order',
        readonly=False,
    )

    treatment_plan_ids = fields.One2many(
        related='inpatient_id.treatment_plan_ids',
        string='Treatment Order',
        readonly=False,
    )

    # ── Linked IP Case Sheet Tabs (Editable & synced with IP Admission) ───────
    ip_complaint_ids = fields.One2many(
        related='inpatient_id.ip_complaint_ids',
        string='Presenting Complaints',
        readonly=False,
    )
    ip_history_ids = fields.One2many(
        related='inpatient_id.ip_history_ids',
        string='Medical History',
        readonly=False,
    )
    ip_treatment_history_ids = fields.One2many(
        related='inpatient_id.ip_treatment_history_ids',
        string='Treatment History',
        readonly=False,
    )
    ip_general_exam_ids = fields.One2many(
        related='inpatient_id.ip_general_exam_ids',
        string='General Examinations',
        readonly=False,
    )
    ip_roga_rogi_ids = fields.One2many(
        related='inpatient_id.ip_roga_rogi_ids',
        string='Roga Rogi Pareeksha',
        readonly=False,
    )
    ip_systemic_exam_ids = fields.One2many(
        related='inpatient_id.ip_systemic_exam_ids',
        string='Systemic Examinations',
        readonly=False,
    )
    ip_investigation_ids = fields.One2many(
        related='inpatient_id.ip_investigation_ids',
        string='Investigation',
        readonly=False,
    )
    ip_diagnosis_ids = fields.One2many(
        related='inpatient_id.ip_diagnosis_ids',
        string='Provisional Diagnosis',
        readonly=False,
    )
    ip_discharge_medicine_ids = fields.One2many(
        related='inpatient_id.ip_discharge_medicine_ids',
        string='Discharge Medicine',
        readonly=False,
    )
    ip_advice_ids = fields.One2many(
        related='inpatient_id.ip_advice_ids',
        string='Advices',
        readonly=False,
    )
    ip_condition_on_discharge = fields.Text(
        related='inpatient_id.ip_condition_on_discharge',
        string='Condition on Discharge',
        readonly=False,
    )

    # ── Quick Procedure Schedule fields (synced with IP Admission) ────────────
    quick_proc_date = fields.Date(related='inpatient_id.quick_proc_date', readonly=False)
    quick_proc_start_time = fields.Selection(related='inpatient_id.quick_proc_start_time', readonly=False)
    quick_proc_end_time = fields.Selection(related='inpatient_id.quick_proc_end_time', readonly=False)
    quick_proc_duration = fields.Char(related='inpatient_id.quick_proc_duration', readonly=False)
    quick_proc_procedure_id = fields.Many2one(related='inpatient_id.quick_proc_procedure_id', readonly=False)
    quick_proc_room_id = fields.Many2one(related='inpatient_id.quick_proc_room_id', readonly=False)
    quick_proc_staff_ids = fields.Many2many(related='inpatient_id.quick_proc_staff_ids', readonly=False)
    quick_proc_location = fields.Char(related='inpatient_id.quick_proc_location', readonly=False)
    quick_proc_notes = fields.Text(related='inpatient_id.quick_proc_notes', readonly=False)
    quick_proc_med_1 = fields.Many2one(related='inpatient_id.quick_proc_med_1', readonly=False)
    quick_proc_dose_1 = fields.Char(related='inpatient_id.quick_proc_dose_1', readonly=False)
    quick_proc_unit_1 = fields.Char(related='inpatient_id.quick_proc_unit_1', readonly=False)
    quick_proc_med_2 = fields.Many2one(related='inpatient_id.quick_proc_med_2', readonly=False)
    quick_proc_dose_2 = fields.Char(related='inpatient_id.quick_proc_dose_2', readonly=False)
    quick_proc_unit_2 = fields.Char(related='inpatient_id.quick_proc_unit_2', readonly=False)
    quick_proc_med_3 = fields.Many2one(related='inpatient_id.quick_proc_med_3', readonly=False)
    quick_proc_dose_3 = fields.Char(related='inpatient_id.quick_proc_dose_3', readonly=False)
    quick_proc_unit_3 = fields.Char(related='inpatient_id.quick_proc_unit_3', readonly=False)

    def action_open_procedure_schedule(self):
        self.ensure_one()
        return self.inpatient_id.action_open_procedure_schedule()

    def action_quick_add_procedure(self):
        self.ensure_one()
        return self.inpatient_id.action_quick_add_procedure()

    patient_id = fields.Many2one(
        related='inpatient_id.patient_id',
        string='Patient',
        store=True,
        readonly=True,
    )

    patient_seq = fields.Char(
        related='patient_id.patient_seq',
        string='Patient No.',
        store=True,
        readonly=True,
    )

    doctor_id = fields.Many2one(
        related='inpatient_id.attending_doctor_id',
        string='Consultant',
        store=True,
        readonly=True,
    )

    department_id = fields.Many2one(
        'hospital.department',
        string='Department',
        ondelete='set null',
    )

    assessment_datetime = fields.Datetime(
        string='Assessment Date & Time',
        default=fields.Datetime.now,
        required=True,
        tracking=True,
    )

    assessment_date_display = fields.Char(
        string='Date',
        compute='_compute_datetime_display',
    )

    assessment_time_display = fields.Char(
        string='Time',
        compute='_compute_datetime_display',
    )

    uhid_no = fields.Char(string='UHID No.')
    cop_no = fields.Char(string='COP No.')
    dop_no = fields.Char(string='DOP No.')

    respiratory_rate = fields.Integer(
        string='Respiratory Rate (breaths/min)',
    )

    heart_rate = fields.Integer(
        string='Heart Rate (bpm)',
    )

    pulse_rate = fields.Integer(
        string='Pulse Rate (bpm)',
    )

    bp = fields.Char(
        string='Blood Pressure',
        help='Example: 120/80 mmHg',
    )

    temperature = fields.Float(
        string='Temperature (°F)',
    )

    height = fields.Float(
        string='Height (cm)',
    )

    weight = fields.Float(
        string='Weight (kg)',
    )

    bmi = fields.Float(
        string='BMI',
        compute='_compute_bmi',
        store=True,
    )

    grbs = fields.Float(
        string='GRBS (mg/dL)',
    )

    naadi = fields.Char(
        string='Naadi',
        help='Ayurvedic pulse examination findings',
    )

    nutritional_screening = fields.Selection([
        ('poor', 'Poor'),
        ('moderate', 'Moderate'),
        ('well_nourished', 'Well Nourished'),
        ('obese', 'Obese'),
    ], string='Nutritional Screening')

    complaint_duration = fields.Char(
        string='Duration of Complaints',
    )

    presenting_complaints = fields.Text(
        string='Presenting Complaints',
    )

    pain_score = fields.Selection([
        ('0', '0 - No Hurt'),
        ('2', '2 - Hurts Little Bit'),
        ('4', '4 - Hurts Little More'),
        ('6', '6 - Hurts Even More'),
        ('8', '8 - Hurts Whole Lot'),
        ('10', '10 - Hurts Worst'),
    ], string='Pain Assessment')

    current_medication = fields.Text(
        string='Current Medication',
    )

    treatment_history = fields.Text(
        string='Treatment History',
    )

    investigations_recommended = fields.Text(
        string='Investigations Recommended',
    )

    care_plan_curative = fields.Text(
        string='Curative Care',
    )

    care_plan_preventive = fields.Text(
        string='Preventive Care',
    )

    care_plan_rehabilitative = fields.Text(
        string='Rehabilitative Care',
    )

    care_plan_outcome = fields.Text(
        string='Care Plan with Desired Outcome',
    )

    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed by Consultant'),
    ], string='Status', default='draft', required=True, tracking=True)

    consultant_signoff_id = fields.Many2one(
        'hr.employee',
        string='Consultant Signature',
        readonly=True,
    )

    signoff_date = fields.Date(
        string='Sign-off Date',
        readonly=True,
    )

    signoff_time = fields.Char(
        string='Sign-off Time',
        readonly=True,
    )

    @api.depends('assessment_datetime')
    def _compute_datetime_display(self):
        for rec in self:
            if rec.assessment_datetime:
                local_dt = fields.Datetime.context_timestamp(
                    rec, rec.assessment_datetime
                )
                rec.assessment_date_display = local_dt.strftime('%d-%m-%Y')
                rec.assessment_time_display = local_dt.strftime('%I:%M %p')
            else:
                rec.assessment_date_display = ''
                rec.assessment_time_display = ''

    @api.depends('height', 'weight')
    def _compute_bmi(self):
        for rec in self:
            if rec.height > 0 and rec.weight > 0:
                height_m = rec.height / 100.0
                rec.bmi = round(rec.weight / (height_m * height_m), 2)
            else:
                rec.bmi = 0.0

    _sql_constraints = [
        (
            'unique_inpatient_initial_assessment',
            'UNIQUE(inpatient_id)',
            'Only one Initial Assessment is allowed per IP Admission.',
        ),
    ]

    @api.onchange('patient_id', 'inpatient_id')
    def _onchange_auto_fetch_vitals(self):
        for rec in self:
            if rec.inpatient_id:
                ip = rec.inpatient_id
                rec.height = rec.height or ip.height
                rec.weight = rec.weight or ip.weight
                rec.bp = rec.bp or ip.bp
                rec.pulse_rate = rec.pulse_rate or ip.pulse
                rec.temperature = rec.temperature or ip.temperature
                rec.respiratory_rate = rec.respiratory_rate or ip.respiratory_rate
                rec.grbs = rec.grbs or ip.grbs
                rec.pain_score = rec.pain_score or ip.pain_score
            if rec.patient_id:
                vitals = self.env['hospital.patient.screening'].get_latest_vitals_for_patient(rec.patient_id.id)
                rec.height = rec.height or vitals.get('height') or 0.0
                rec.weight = rec.weight or vitals.get('weight') or 0.0
                rec.bp = rec.bp or vitals.get('bp') or ''
                rec.pulse_rate = rec.pulse_rate or vitals.get('pulse') or 0
                rec.temperature = rec.temperature or vitals.get('temperature') or 0.0
                rec.respiratory_rate = rec.respiratory_rate or vitals.get('respiratory_rate') or 0
                rec.grbs = rec.grbs or vitals.get('grbs') or 0.0
                rec.pain_score = rec.pain_score or vitals.get('pain_score') or False

    @api.model_create_multi
    def create(self, vals_list):
        Screening = self.env['hospital.patient.screening']
        for vals in vals_list:
            if vals.get('reference', 'New') == 'New':
                vals['reference'] = (
                    self.env['ir.sequence'].next_by_code(
                        'hospital.ip.assessment'
                    ) or 'IPIAS/001'
                )
            if vals.get('patient_id'):
                vitals = Screening.get_latest_vitals_for_patient(vals['patient_id'])
                if vitals.get('height') and not vals.get('height'):
                    vals['height'] = vitals['height']
                if vitals.get('weight') and not vals.get('weight'):
                    vals['weight'] = vitals['weight']
                if vitals.get('bp') and not vals.get('bp'):
                    vals['bp'] = vitals['bp']
                if vitals.get('pulse') and not vals.get('pulse_rate'):
                    vals['pulse_rate'] = vitals['pulse']
                if vitals.get('temperature') and not vals.get('temperature'):
                    vals['temperature'] = vitals['temperature']
                if vitals.get('respiratory_rate') and not vals.get('respiratory_rate'):
                    vals['respiratory_rate'] = vitals['respiratory_rate']
                if vitals.get('grbs') and not vals.get('grbs'):
                    vals['grbs'] = vitals['grbs']
                if vitals.get('pain_score') and not vals.get('pain_score'):
                    vals['pain_score'] = vitals['pain_score']

        return super().create(vals_list)

    def action_print(self):
        self.ensure_one()
        return self.env.ref(
            'santhigiri_hms.action_report_ip_assessment'
        ).report_action(self)

    def action_confirm(self):
        for rec in self:
            if rec.state == 'confirmed':
                continue

            if not rec.care_plan_outcome:
                raise UserError(_(
                    'Please enter the Care Plan with Desired Outcome '
                    'before confirming the assessment.'
                ))

            if not rec.doctor_id:
                raise UserError(_(
                    'Please assign an attending doctor to the IP Admission '
                    'before confirming the assessment.'
                ))

            rec.write({
                'state': 'confirmed',
                'consultant_signoff_id': rec.doctor_id.id,
                'signoff_date': fields.Date.today(),
                'signoff_time': fields.Datetime.context_timestamp(
                    rec, fields.Datetime.now()
                ).strftime('%I:%M %p'),
            })

    def action_reset_to_draft(self):
        for rec in self:
            rec.write({
                'state': 'draft',
                'consultant_signoff_id': False,
                'signoff_date': False,
                'signoff_time': False,
            })


class HospitalInpatientAssessment(models.Model):
    _inherit = 'hospital.inpatient'

    assessment_ids = fields.One2many(
        'hospital.ip.assessment',
        'inpatient_id',
        string='Initial Assessment',
    )

    assessment_count = fields.Integer(
        string='Assessment Count',
        compute='_compute_assessment_count',
    )

    def _compute_assessment_count(self):
        for rec in self:
            rec.assessment_count = len(rec.assessment_ids)

    def action_open_initial_assessment(self):
        self.ensure_one()

        assessment = self.assessment_ids[:1]

        if not assessment:
            assessment = self.env['hospital.ip.assessment'].create({
                'inpatient_id': self.id,
            })

        return {
            'type': 'ir.actions.act_window',
            'name': 'Initial Assessment - IP',
            'res_model': 'hospital.ip.assessment',
            'res_id': assessment.id,
            'view_mode': 'form',
            'target': 'current',
        }
