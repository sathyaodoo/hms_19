# -*- coding: utf-8 -*-
"""Menu wiring that must not break if optional records are missing.

Runs on every install/upgrade of this module (data/menu_setup.xml):
  * adds "Medication Administration Chart" under IP Case Sheet, only if
    that chart exists in santhigiri_hms;
  * hides the older "Initial Assessments" / "Case Record" menus of
    santhigiri_hms, whose items now live under Case Records.
Nothing is deleted, so uninstalling this module only needs those two
menus switched back on (done in uninstall_hook).
"""
from odoo import api, models

OLD_MENUS = ('santhigiri_hms.menu_initial_assessment_root',
             'santhigiri_hms.menu_case_record_root')


class CaseRecordsMenuSetup(models.AbstractModel):
    _name = 'santhigiri.case.records.menu.setup'
    _description = 'Case Records menu setup'

    @api.model
    def _sync_menus(self):
        Menu = self.env['ir.ui.menu'].sudo()
        ip_root = self.env.ref(
            'santhigiri_case_records.menu_ip_case_sheet',
            raise_if_not_found=False)
        action = self.env.ref('santhigiri_hms.action_medication_chart',
                              raise_if_not_found=False)
        imd = self.env['ir.model.data'].sudo()
        xmlid = 'menu_ip_medication_chart'
        existing = self.env.ref('santhigiri_case_records.' + xmlid,
                                raise_if_not_found=False)
        if ip_root and action and not existing:
            menu = Menu.create({
                'name': 'Medication Administration Chart',
                'parent_id': ip_root.id,
                'action': 'ir.actions.act_window,%d' % action.id,
                'sequence': 7,
            })
            imd.create({'module': 'santhigiri_case_records', 'name': xmlid,
                        'model': 'ir.ui.menu', 'res_id': menu.id,
                        'noupdate': True})
        for ref in OLD_MENUS:
            menu = self.env.ref(ref, raise_if_not_found=False)
            if menu and menu.active:
                menu.active = False
        # Form numbers corrected from the hospital paper formats
        for model, old, new in (('santhigiri.infection.capa', 'SAMC/NS/10', 'SAMC/IC/1'),
                                ('santhigiri.kitchen.checklist', 'SAMC/NS/9', 'SAMC/IC/5')):
            self.env[model].sudo().search([('form_no', '=', old)]).write(
                {'form_no': new})
        return True


def uninstall_hook(env):
    for ref in OLD_MENUS:
        menu = env.ref(ref, raise_if_not_found=False)
        if menu:
            menu.with_context(active_test=False).active = True
