# -*- coding: utf-8 -*-
{
    'name': 'Santhigiri Case Records',
    'version': '19.0.1.0.0',
    'summary': 'IP case-sheet forms (nursing) and infection control '
               'registers with printable paper formats',
    'description': """
Case Records menu (OP Case Sheet / IP Case Sheet) with:

 * Nurses Initial Assessment & Care Plan (SAMC/NS/5)
 * Fall Risk Assessment
 * General & Financial Counselling
 * Nurses Daily Notes (SAMC/NS/3)
 * Nurses Daily Record (SAMC/NS/4)
 * Vital Chart (SAMC/CS/19)

Infection Control (under Nursing Station):

 * Daily Observation & CAPA Sheet (SAMC/IC/1)
 * Daily Hospital Infection Checklist - Kitchen (SAMC/IC/5)

Every form has a Print button that follows the hospital paper format.
""",
    'category': 'Industries',
    'author': 'Santhigiri',
    'license': 'LGPL-3',
    'depends': ['santhigiri_hms'],
    'data': [
        'security/ir.model.access.csv',
        'data/sequences.xml',
        'report/report_common.xml',
        'report/case_sheet_reports.xml',
        'report/clinical_reports.xml',
        'report/consent_reports.xml',
        'report/panchakarma_schedule_reports.xml',
        'views/nurse_assessment_views.xml',
        'views/fall_risk_views.xml',
        'views/counselling_views.xml',
        'views/nurse_daily_notes_views.xml',
        'views/nurse_daily_record_views.xml',
        'views/vital_chart_views.xml',
        'views/infection_control_views.xml',
        'views/doctor_observation_views.xml',
        'views/patient_education_views.xml',
        'views/consent_views.xml',
        'views/panchakarma_assessment_views.xml',
        'views/panchakarma_schedule_views.xml',
        'views/treatment_order_views.xml',
        'views/medication_order_views.xml',
        'views/menus.xml',
    ],
    'installable': True,
    'application': False,
}
