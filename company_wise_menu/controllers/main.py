# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request

from odoo.addons.web.controllers.action import Action


class CompanyWiseMenuController(http.Controller):

    @http.route('/company_wise_menu/get_restrictions', type='jsonrpc', auth='user', readonly=True)
    def get_restrictions(self):
        """ Returns {'menus': {...}, 'actions': {...}, 'models': {...}}:
        see ir.ui.menu._cwm_get_restrictions(). """
        return request.env['ir.ui.menu']._cwm_get_restrictions()


class CompanyWiseMenuAction(Action):

    @http.route()
    def load(self, action_id, context=None):
        """ Server-side guard: after a company switch the browser reloads
        the same URL (e.g. the Admission form). Refuse to load an action
        whose app is restricted to other companies than the active one, so
        it cannot be opened or worked on from the wrong company. """
        result = super().load(action_id, context=context)
        if isinstance(result, dict) and result.get('id'):
            request.env['ir.ui.menu']._cwm_check_action_allowed(result['id'])
        return result
