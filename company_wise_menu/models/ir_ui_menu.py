# -*- coding: utf-8 -*-
from odoo import _, api, fields, models, tools
from odoo.exceptions import AccessError


class IrUiMenu(models.Model):
    _inherit = 'ir.ui.menu'

    company_ids = fields.Many2many(
        'res.company',
        'ir_ui_menu_res_company_rel',
        'menu_id',
        'company_id',
        string='Companies',
        help="Restrict this menu (and its sub-menus) to the selected "
             "companies. It will only be visible when one of these "
             "companies is the currently active company. "
             "Leave empty to show for all companies (default behaviour).",
    )

    @api.model
    def _cwm_get_restrictions(self):
        """ Company restrictions, as used by the web client and by the
        action-load guard:

        - ``menus``: {menu_id: [company_id, ...]} for menus restricted
          explicitly.
        - ``actions``: {key: [company_id, ...]} for every action that is
          ONLY reachable through restricted menus. Keys are the action id,
          its URL path and its xml id (all three can appear in a URL).
        - ``models``: {model: [company_id, ...]} for models whose window
          actions are all restricted (URLs like /odoo/school.admission/5).

        An action reachable through at least one unrestricted menu is not
        listed. Base ir.ui.menu clears the registry cache whenever a menu
        is created, written or deleted, so this cache never goes stale. """
        return self._cwm_compute_restrictions()

    @tools.ormcache()
    def _cwm_compute_restrictions(self):
        menus = self.sudo().with_context(
            **{'ir.ui.menu.full_list': True}).search([])
        restricted = {m.id: set(m.company_ids.ids) for m in menus if m.company_ids}
        parent = {m.id: m.parent_id.id for m in menus}

        def allowed_companies(menu_id):
            """None = unrestricted, else the companies allowed by every
            restricted menu on the path from the root to this menu."""
            allowed, current, seen = None, menu_id, set()
            while current and current not in seen:
                seen.add(current)
                if current in restricted:
                    allowed = (set(restricted[current]) if allowed is None
                               else allowed & restricted[current])
                current = parent.get(current)
            return allowed

        actions = {}  # action record -> None (unrestricted) or set of companies
        for menu in menus:
            action = menu.action
            if not action or not action.exists():
                continue
            allowed = allowed_companies(menu.id)
            if allowed is None:
                actions[action] = None
            elif action not in actions:
                actions[action] = set(allowed)
            elif actions[action] is not None:
                actions[action] |= allowed

        action_map, models_map, unrestricted_models = {}, {}, set()
        for action, allowed in actions.items():
            res_model = action._name == 'ir.actions.act_window' and action.res_model
            if allowed is None:
                if res_model:
                    unrestricted_models.add(res_model)
                continue
            company_list = sorted(allowed)
            keys = [str(action.id)]
            if action.path:
                keys.append(action.path)
            xmlid = action.get_external_id().get(action.id)
            if xmlid:
                keys.append(xmlid)
            for key in keys:
                action_map[key] = company_list
            if res_model:
                models_map.setdefault(res_model, set()).update(allowed)

        return {
            'menus': {str(mid): sorted(cids) for mid, cids in restricted.items()},
            'actions': action_map,
            'models': {
                model: sorted(cids) for model, cids in models_map.items()
                if model not in unrestricted_models
            },
        }

    @api.model
    def _cwm_check_action_allowed(self, action_id):
        """ Refuse to load an action that belongs only to apps restricted
        to other companies than the current (active) company. """
        if self.env.su or not action_id:
            return
        allowed = self._cwm_get_restrictions()['actions'].get(str(action_id))
        if allowed and self.env.company.id not in allowed:
            raise AccessError(_(
                "This menu is not available for the company \"%(company)s\". "
                "Switch to a company it is assigned to.",
                company=self.env.company.name,
            ))
